"""Multiple messages may arrive in one OS read while Codex is answering."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest


class EventStreamTests(unittest.TestCase):
    def test_burst_is_processed_without_an_additional_event(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            code = """
import os,sys,subprocess
from bridge import event_lines
with subprocess.Popen([sys.executable, '-uc', "import sys;print('one\\\\ntwo');sys.stdin.read()"],
                      stdin=-1,stdout=-1,text=True) as process:
    try:
        events = event_lines(process)
        print(next(events), next(events), flush=True)
    finally:
        process.terminate()
"""
            env = {**os.environ, 'FEISHU_CODEX_CONFIG': str(root / 'missing.json')}
            result = subprocess.run([sys.executable, '-c', code],
                                    cwd=Path(__file__).resolve().parents[1], env=env,
                                    capture_output=True, text=True, timeout=6)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'one two')
