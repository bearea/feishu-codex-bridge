"""Drive the Feishu event entry point and observe its outbound CLI calls."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.bridge_fixture import bridge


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

    def test_pasted_credential_is_not_forwarded_to_codex_or_saved_in_the_outbox(self):
        self.handle('登录故障，password=FICTIONAL_DEMO_VALUE 是什么情况？')
        self.assertEqual(len(self.messages), 1)
        self.assertNotIn('FICTIONAL', self.messages[0])
        self.assertIn('凭证', self.messages[0])
        self.assertEqual(self.threads['oc_demo'], 'prior')
        self.assertFalse(self.outbox)

    def test_reset_cannot_be_undone_by_a_delayed_retry(self):
        pending = {'message_id':'om_previous', 'chat_type':'p2p', 'chat_id':'oc_demo',
                   'sender_id':'ou_owner', 'question':'订单怎么验收？', 'sent':False,
                   'codex_thread_id':'prior'}
        self.outbox['om_previous'] = pending
        self.handle('/new')
        self.threads['oc_demo'] = 'new'
        def retry(*args, remember, **kw):
            remember('prior')
            pending.update(unsupported_tool=False, source_excerpt_detected=False)
            return '请检查订单状态'
        with patch.object(bridge, 'answer_question', side_effect=retry):
            bridge.flush_outbox(self.outbox, self.done, self.threads)
        self.assertEqual(self.threads['oc_demo'], 'new')

    def test_a_failed_model_turn_does_not_starve_another_chat(self):
        self.outbox['om_broken'] = {'chat_type':'p2p', 'chat_id':'oc_broken', 'sender_id':'ou_owner',
                                    'message_id':'om_broken', 'question':'如何验收？', 'sent':False}
        self.outbox['om_ready'] = {'chat_type':'p2p', 'chat_id':'oc_demo', 'sender_id':'ou_owner',
                                   'message_id':'om_ready', 'answer':'正常回信', 'control_ack':True, 'sent':False}
        with patch.object(bridge, 'answer_question', side_effect=RuntimeError('no answer')):
            with self.assertRaisesRegex(RuntimeError, 'no answer'):
                bridge.flush_outbox(self.outbox, self.done, self.threads)
        self.assertEqual(self.messages, ['正常回信'])
        self.assertEqual(list(self.outbox), ['om_broken'])

    def test_a_terminal_failure_returns_a_safe_notice_once(self):
        from text_session import TurnFailed
        with patch.object(bridge, 'answer_question', side_effect=TurnFailed('sensitive diagnostics')):
            self.handle('怎么验收？')
            self.handle('怎么验收？', message_id='om_0')
        self.assertEqual(len(self.messages), 1)
        self.assertIn('未能完成', self.messages[0])
        self.assertNotIn('diagnostics', self.messages[0])
        self.assertFalse(self.outbox)
