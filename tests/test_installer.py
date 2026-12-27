"""Preview installs must not accidentally fetch main or replace a configured source."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which('zsh'), 'macOS installer requires zsh')
class InstallerTests(unittest.TestCase):
    def test_preview_ref_is_used_for_a_fresh_marketplace(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            for name, command in [('uname', 'echo Darwin'), ('open', 'exit 0'),
                                  ('codex', 'echo "$*" >> "$HOME/commands"')]:
                exe = folder / name
                exe.write_text('#!/bin/sh\n' + command + '\n')
                exe.chmod(0o700)
            result = subprocess.run(['zsh', 'install.command', '--ref', 'codex/demo'],
                                    cwd=Path(__file__).resolve().parents[1],
                                    env={'HOME':temp, 'PATH':temp + os.pathsep + '/usr/bin:/bin'},
                                    capture_output=True, text=True, timeout=8)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('plugin marketplace add bearea/feishu-codex-desktop-bridge --ref codex/demo',
                          (folder / 'commands').read_text())
