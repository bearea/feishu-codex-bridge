"""Public install URLs follow the repository, while installed plugin IDs stay stable."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = 'bearea/feishu-codex-bridge'
PLUGIN = 'feishu-codex-desktop-bridge@feishu-codex-bridge'


class DistributionTests(unittest.TestCase):
    def test_homepage_and_default_install_use_the_same_public_repository(self):
        url = f'https://github.com/{REPOSITORY}'
        meta = json.loads((ROOT / 'plugin.json').read_text())
        market = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
        self.assertEqual(meta['repository'], url)
        self.assertEqual(meta['extensions']['com.openai']['interface']['websiteURL'], url)
        self.assertEqual(meta['name'], market['plugins'][0]['name'])
        self.assertEqual(meta['name'] + '@' + market['name'], PLUGIN)
        self.assertIn(PLUGIN, (ROOT / 'uninstall.command').read_text())
        for name in ('README.md', 'README_EN.md'):
            readme = (ROOT / name).read_text()
            self.assertIn(f'git clone {url}.git\ncd feishu-codex-bridge\n', readme)
        self.assertIn(url + '.git', (ROOT / 'skills/setup/SKILL.md').read_text())

    @unittest.skipUnless(shutil.which('zsh'), 'macOS installer requires zsh')
    def test_installer_defaults_to_main_and_respects_an_explicit_ref(self):
        for args in ([], ['--ref', 'codex/demo']):
            with self.subTest(args=args), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp)
                for name, command in [('uname', 'echo Darwin'), ('open', 'exit 0'),
                                      ('codex', 'echo "$*" >> "$HOME/commands"')]:
                    exe = folder / name
                    exe.write_text('#!/bin/sh\n' + command + '\n')
                    exe.chmod(0o700)
                result = subprocess.run(['zsh', 'install.command', *args], cwd=ROOT,
                                        env={'HOME': temp, 'PATH': temp + os.pathsep + '/usr/bin:/bin'},
                                        capture_output=True, text=True, timeout=8)
                self.assertEqual(result.returncode, 0, result.stderr)
                calls = (folder / 'commands').read_text().splitlines()
                self.assertIn(' '.join(['plugin marketplace add', REPOSITORY, *args]), calls)
                self.assertIn(f'plugin add {PLUGIN}', calls)
