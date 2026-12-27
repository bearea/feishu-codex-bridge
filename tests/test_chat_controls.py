"""Drive the Feishu event entry point and observe its outbound CLI calls."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import bridge


class ChatControlTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.threads = {'oc_demo': 'prior'}
        self.outbox, self.done, self.messages = {}, set(), []
        self.options = {'backend': 'app-server', 'allowed_sender_ids': ['ou_owner']}
        for name in ('STATE', 'OUTBOX', 'THREADS', 'BOT_STATE'):
            self.enterContext(patch.object(bridge, name, root / name))
        self.enterContext(patch.object(bridge, 'CONFIG', self.options))
        self.enterContext(patch.object(bridge.subprocess, 'run', side_effect=self.run_cli))
        self.enterContext(patch.object(bridge.subprocess, 'Popen',
                                       side_effect=AssertionError('must not start Codex')))

    def run_cli(self, args, **kwargs):
        self.assertEqual(args[3:7], ['im', '+messages-send', '--as', 'bot'])
        self.assertEqual(args[7:9], ['--chat-id', 'oc_demo'])
        self.messages.append(args[args.index('--text') + 1])
        result = {'ok': True, 'data': {'message_id': 'om_delivered'}}
        return subprocess.CompletedProcess(args, 0, json.dumps(result), '')

    def handle(self, text, **fields):
        event = {'type': 'im.message.receive_v1', 'sender_type': 'user',
                 'chat_type': 'p2p', 'message_type': 'text', 'sender_id': 'ou_owner',
                 'content': text, 'chat_id': 'oc_demo', 'message_id': 'om_' + str(len(self.messages))}
        bridge.handle({**event, **fields}, self.done, self.outbox, self.threads)

    def test_local_commands_preserve_or_reset_context_without_model_calls(self):
        self.handle('/ping')
        self.handle('/ping', message_id='om_0')
        self.handle('/help')
        self.assertEqual(len(self.messages), 2)
        self.assertIn('在线', self.messages[0])
        self.assertIn('/new', self.messages[1])
        self.assertEqual(self.threads['oc_demo'], 'prior')
        self.handle('/new')
        self.assertEqual(self.threads, {})
        self.assertIn('新会话', self.messages[2])
        self.assertFalse(self.outbox)

    def test_scope_applies_before_controls_and_pending_deliveries(self):
        self.handle('/new', sender_id='ou_stranger')
        self.handle('/ping', chat_type='group')
        self.handle('/ping', sender_id='')
        self.assertEqual(self.threads['oc_demo'], 'prior')
        self.assertEqual(self.messages, [])
        self.outbox['om_old'] = {'chat_type': 'p2p', 'sender_id': 'ou_stranger', 'chat_id': 'oc_demo',
                                 'answer': 'old content', 'control_ack': True, 'sent': False}
        bridge.flush_outbox(self.outbox, self.done, self.threads)
        self.assertFalse(self.messages)
        self.assertIn('om_old', self.outbox)

    def test_risky_questions_and_attachments_stop_before_model_or_file_access(self):
        self.handle('请重启服务')
        self.handle('file', message_type='file')
        self.assertIn('只读', self.messages[0])
        self.assertIn('附件', self.messages[1])
        self.assertNotIn('file', self.messages[1])
        self.assertEqual(self.threads['oc_demo'], 'prior')

    def test_sensitive_model_answer_is_withheld_without_desktop_review(self):
        self.outbox['om_risk'] = {'chat_type': 'p2p', 'sender_id': 'ou_owner', 'chat_id': 'oc_demo',
                                  'question': '请说明产品功能', 'answer': '用户邮箱 example@example.com',
                                  'sent': False, 'unsupported_tool': False, 'source_excerpt_detected': False}
        bridge.flush_outbox(self.outbox, self.done, self.threads)
        self.assertEqual(len(self.messages), 1)
        self.assertIn('未发送', self.messages[0])
        self.assertNotIn('example', self.messages[0])
