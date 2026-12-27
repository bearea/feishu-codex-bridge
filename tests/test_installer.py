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
        for name in ('README.md', 'README.zh-CN.md'):
            readme = (ROOT / name).read_text()
            self.assertIn(f'git clone {url}.git\ncd feishu-codex-bridge\n', readme)
        self.assertIn(url + '.git', (ROOT / 'skills/setup/SKILL.md').read_text())

    def test_english_homepage_and_chinese_guide_link_to_each_other(self):
        english = (ROOT / "README.md").read_text()
        chinese = (ROOT / "README.zh-CN.md").read_text()
        self.assertIn("[简体中文](README.zh-CN.md)", english.splitlines()[0])
        self.assertIn("[English](README.md)", chinese.splitlines()[0])
        for readme, setup in ((english, "docs/setup.en.md"), (chinese, "docs/setup.md")):
            self.assertIn(f"({setup})", readme)
            self.assertTrue((ROOT / setup).is_file())
        self.assertIn("(README.md)", (ROOT / "README_EN.md").read_text())

    def test_both_quick_starts_use_the_same_install_steps(self):
        def commands(name):
            # English readers get machine-readable status codes for the Chinese diagnostics.
            return [line.removesuffix(" --json") if line.endswith("--doctor --json") else line
                    for line in (ROOT / name).read_text().splitlines()
                    if line.startswith(("npm ", "lark-cli ", "git ", "cd ", "python3 "))]

        english = commands("README.md")
        self.assertIn("python3 scripts/setup.py --install", english)
        self.assertEqual(english, commands("README.zh-CN.md"))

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
