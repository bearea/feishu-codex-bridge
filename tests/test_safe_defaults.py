"""Checks for real-world error and configuration shapes."""
from contextlib import nullcontext
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.bridge_fixture import bridge
from comment_channel import cli_json
from scripts import setup


class SafetyTests(unittest.TestCase):
    def test_explicit_attachment_opt_in_can_initialize_an_empty_codex_home(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            with patch.object(Path, 'home', return_value=home):
                setup.ensure_global_attachment_mcp(home / 'project', 'bot')
            config = home / '.codex/config.toml'
            self.assertEqual(config.stat().st_mode & 0o777, 0o600)
            self.assertIn('fetch_feishu_attachment', config.read_text())

    def test_unnamed_read_only_turn_has_no_active_profile(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'turn.jsonl'
            payload = {'turn_id': 'turn', 'approval_policy': 'never',
                       'active_permission_profile': None, 'sandbox_policy': {'type': 'read-only'}}
            def verify():
                path.write_text(json.dumps({'type': 'turn_context', 'payload': payload}))
                bridge.assert_turn_security('local', 'turn')
            with patch.object(bridge, 'app_server', return_value=nullcontext(None)), \
                    patch.object(bridge, 'send_rpc'), \
                    patch.object(bridge, 'rpc_result', return_value={'thread': {'path': str(path)}}), \
                    patch.object(bridge, 'PERMISSION_PROFILE', ''), patch.object(Path, 'home', return_value=Path(temp)):
                verify()
                payload['sandbox_policy']['network_access'] = True
                with self.assertRaises(RuntimeError):
                    verify()

    def test_lark_error_shows_only_safe_reason_and_code(self):
        body = {'ok': False, 'error': {'subtype': 'unknown', 'code': 1069301, 'message': 'sensitive'}}
        with patch('subprocess.run', return_value=subprocess.CompletedProcess([], 1, '', json.dumps(body))):
            with self.assertRaisesRegex(RuntimeError, '1069301') as error:
                cli_json('bot', 'drive', '+batch-query-comments')
        self.assertNotIn('sensitive', str(error.exception))
