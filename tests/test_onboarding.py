"""Black-box tests in a clean checkout with no user credentials."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class NewCheckout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.repo = self.home / 'Test Bridge'
        source = Path(__file__).resolve().parents[1]
        self.repo.mkdir()
        for filename in [*source.glob('*.py'), source / 'config.example.json']:
            shutil.copy2(filename, self.repo)
        for folder in ['project', 'scripts']:
            shutil.copytree(source / folder, self.repo / folder,
                            ignore=shutil.ignore_patterns('__pycache__'))
        self.config = self.repo / 'config.json'
        self.env = {'HOME': str(self.home), 'PATH': str(self.home / 'empty-bin')}

    def setup_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, 'scripts/setup.py', *args], cwd=self.repo,
                                env=self.env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result

    def test_new_install_needs_no_global_config_or_attachment_service(self):
        self.setup_cli('--prepare', '--profile', 'demo_bot')
        data = json.loads(self.config.read_text())
        self.assertEqual(data['lark_profile'], 'demo_bot')
        self.assertEqual(data['backend'], 'app-server')
        self.assertFalse(data['attachments_enabled'])
        self.assertFalse(data['group_messages_enabled'])
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.home / '.codex').exists())
        project = self.repo / 'feishu-message'
        self.assertFalse((project / '.codex').exists())
        instructions = project / 'AGENTS.md'
        instructions.write_text('My own instructions')
        self.setup_cli('--prepare', '--profile', 'demo_bot')
        self.assertEqual(instructions.read_text(), 'My own instructions')
        self.setup_cli('--prepare', '--profile', 'another_bot', code=1)
        self.assertEqual(json.loads(self.config.read_text()), data)

    def test_diagnosis_lists_independent_failures_without_disclosing_data(self):
        self.setup_cli('--prepare', '--profile', 'secret_profile')
        result = self.setup_cli('--doctor', '--json', code=1)
        report = json.loads(result.stdout)
        self.assertFalse(report['ok'])
        failures = {r['id'] for r in report['checks'] if r['status'] == 'fail'}
        self.assertTrue({'codex', 'lark-cli', 'node'} <= failures)
        self.assertNotIn('secret_profile', result.stdout + result.stderr)
        self.assertNotIn(str(self.home), result.stdout + result.stderr)
        self.assertFalse((self.repo / '.state').exists())
        self.assertFalse((self.home / 'Library').exists())

    def fake_program(self, name, source):
        executable = self.home / name
        executable.write_text(f'#!{sys.executable}\n' + source)
        executable.chmod(0o700)
        self.env['PATH'] = str(self.home) + os.pathsep + self.env['PATH']

    def test_registration_is_idempotent_and_never_selects_ambiguous_roots(self):
        self.setup_cli('--prepare')
        self.fake_program('codex', """
import sys, json, pathlib
file = pathlib.Path.home() / 'projects'
for line in sys.stdin:
    r = json.loads(line)
    if 'id' not in r:
        continue
    data = json.loads(file.read_text()) if file.exists() else []
    result = {}
    if r['method'] == 'project/list':
        result = {'data': data}
    if r['method'] == 'project/create':
        created = {'id': 'test', 'roots': r['params']['roots']}
        file.write_text(json.dumps([*data, created]))
        result = {'project': created}
    print(json.dumps({'method':'unrelated'}) + '\\n' + json.dumps({'id':r['id'],'result':result}), flush=True)
""")
        self.setup_cli('--register-project')
        self.setup_cli('--register-project')
        projects = self.home / 'projects'
        saved = json.loads(projects.read_text())
        self.assertEqual(saved, [{'id': 'test', 'roots': [{'path': str(self.repo / 'feishu-message')}]}])
        projects.write_text(json.dumps(saved * 2))
        self.setup_cli('--register-project', code=1)
        self.assertEqual(json.loads(projects.read_text()), saved * 2)

    def test_doctor_detects_missing_login_and_incomplete_subscriptions(self):
        self.setup_cli('--prepare')
        data = json.loads(self.config.read_text())
        data.update(comment_events_enabled=True)
        self.config.write_text(json.dumps(data))
        self.fake_program('node', '')
        self.fake_program('codex', """
import sys, json, pathlib
for line in sys.stdin:
    req = json.loads(line)
    if 'id' not in req:
        continue
    result = {}
    if req['method'] == 'config/read':
        result = {'config': {}}
    if req['method'] == 'account/read':
        result = {'account': None, 'requiresOpenaiAuth':True}
    if req['method'] == 'project/list':
        result = {'data': [{'id':'project','roots':[{'path':str(pathlib.Path.cwd())}]}]}
    print(json.dumps({'id': req['id'], 'result': result}), flush=True)
""")
        self.fake_program('lark-cli', """
import sys,json
if 'auth' in sys.argv:
    data = {'identities':{'bot':{'openId':'ou_private_bot','verified':True,'status':'ready'}}}
elif 'schema' in sys.argv:
    data = {'key':sys.argv[sys.argv.index('schema')+1], 'auth_types':['bot']}
else:
    data = {'apps':[{'running':True, 'consumers':[{'event_key':'im.message.receive_v1'}]}]}
print(json.dumps(data))
""")
        raw = self.setup_cli('--doctor', '--json', code=1).stdout
        self.assertNotIn('ou_private_bot', raw)
        result = {row['id']:row['status'] for row in json.loads(raw)['checks']}
        self.assertEqual(result['text-mode'], 'ok')
        self.assertEqual(result['codex-account'], 'fail')
        self.assertEqual(result['project'], 'ok')
        self.assertEqual(result['im-listener'], 'ok')
        self.assertEqual(result['comment-listener'], 'warn')
