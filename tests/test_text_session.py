"""Protocol tests use a private app-server subprocess, no Desktop or API key."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from text_session import answer_question


SERVER = """
import json, os, sys, tomllib
from pathlib import Path
saved = Path('turns.json')
turns = json.loads(saved.read_text()) if saved.exists() else []
project = {'id': 'project-1', 'roots': [{'path': str(Path.cwd())}]}
def send(frame):
    print(json.dumps(frame), flush=True)
def thread():
    return {'projectId': 'project-1', 'id': 'session-1', 'turns': turns, 'cwd': str(Path.cwd())}
for line in sys.stdin:
    r = json.loads(line)
    if 'id' not in r:
        continue
    method, p = r['method'], r['params']
    result = {}
    if method == 'config/read':
        assert p['cwd'] == str(Path.cwd())
        overrides = [arg for arg in sys.argv if arg.startswith('mcp_servers=')]
        servers = {}
        if os.getenv("INHERIT_MCP"):
            servers = {"demo-service": {"enabled": True}, "example.test": {}, "off": {"enabled": False}}
            if overrides and os.getenv("INHERIT_MCP") != "enforced":
                servers.update(tomllib.loads(overrides[-1])['mcp_servers'])
                Path("override-applied").touch()
        result = {"config":{"mcp_servers":servers}}
    if method == 'project/list':
        result = {'data': [project]}
    if method in ('thread/start', 'thread/resume'):
        assert p['approvalPolicy'] == 'never' and p['sandbox'] == 'read-only'
        if method == 'thread/start':
            assert p['environments'] == [] and p['projectId'] == 'project-1'
            assert not turns
        else:
            assert p['threadId'] == 'session-1'
        result = {'thread': thread(), 'approvalPolicy': 'never',
                  'sandbox': {'type': os.getenv('SANDBOX', 'readOnly'), 'networkAccess': False}}
    if method == 'turn/start':
        assert p['environments'] == [] and p['approvalPolicy'] == 'never'
        assert p['sandboxPolicy'] == {'type':'readOnly','networkAccess':False}
        assert 'om_confidential' not in str(p) and 'ou_confidential' not in str(p)
        items = [{'type':'userMessage','content':p['input']},
                 {'type':'agentMessage','phase':'commentary','text':'not final'},
                 {'type':'agentMessage','phase':'final_answer','text':'答复' + str(len(turns)+1)}]
        if os.getenv('UNEXPECTED_TOOL'):
            items.insert(1, {'type':'commandExecution'})
        turn = {'id':str(len(turns)+1), 'items':items, 'status':'completed'}
        turns.append(turn)
        saved.write_text(json.dumps(turns))
        result = {'turn': {'id':turn['id'], 'status':'inProgress'}}
    if method == 'thread/read':
        result = {'thread': thread()}
    send({'id': r['id'], 'result': result})
    if method == 'turn/start':
        send({'method':'turn/completed','params':{'turn': {'id':turn['id'],'status':'completed'},
                                                 'threadId':'session-1'}})
"""


class TextSessionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        codex = self.root / 'codex'
        codex.write_text(f'#!{sys.executable}\n' + SERVER)
        codex.chmod(0o700)
        env = patch.dict(os.environ, PATH=str(self.root), HOME=str(self.root))
        env.start()
        self.addCleanup(env.stop)
        self.saved = {}

    def ask(self, message, question):
        record = self.saved.setdefault(message, {'message_id':message, 'question':question,
                                                 'sender_id':'ou_confidential'})
        return answer_question(self.root, record, self.saved.get('session'), title='Test',
                               model='', effort='low',
                               remember=lambda tid: self.saved.update(session=tid))

    def test_persists_and_recovers_each_turn_without_duplicate_generation(self):
        self.assertEqual(self.ask('om_confidential1', '订单列表怎么测试？'), '答复1')
        self.assertEqual(self.saved['session'], 'session-1')
        self.assertEqual(self.ask('om_confidential1', '订单列表怎么测试？'), '答复1')
        self.assertEqual(self.ask('om_confidential2', '给一句验收标准'), '答复2')

    def test_rejects_relaxed_permissions_before_sending_the_question(self):
        with patch.dict(os.environ, SANDBOX='workspaceWrite'):
            with self.assertRaisesRegex(RuntimeError, 'read-only'):
                self.ask('om_confidential', '如何验收？')
        self.assertFalse((self.root / 'turns.json').exists())

    def test_tool_output_is_not_eligible_for_delivery(self):
        with patch.dict(os.environ, UNEXPECTED_TOOL='1'):
            self.ask('om_confidential', '如何验收？')
        self.assertTrue(self.saved['om_confidential']['unsupported_tool'])

    def test_disables_user_and_project_mcp_only_for_the_bridge_process(self):
        with patch.dict(os.environ, INHERIT_MCP='yes'):
            self.assertEqual(self.ask('om_question', '如何验收？'), '答复1')
        self.assertTrue((self.root / 'override-applied').exists())
        self.assertFalse((self.root / '.codex').exists())

    def test_refuses_to_send_when_a_local_server_cannot_be_disabled(self):
        with patch.dict(os.environ, INHERIT_MCP='enforced'):
            with self.assertRaisesRegex(RuntimeError, 'MCP'):
                self.ask('om_question', '如何验收？')
        self.assertFalse((self.root / 'turns.json').exists())
