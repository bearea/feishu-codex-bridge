"""Load the legacy baseline without inheriting a running installation."""
import atexit
import os
from pathlib import Path
import tempfile
from unittest.mock import patch


_scratch = tempfile.TemporaryDirectory()
atexit.register(_scratch.cleanup)
_root = Path(_scratch.name).resolve()
with patch.dict(os.environ, {
    "HOME": str(_root),
    "FEISHU_CODEX_CONFIG": str(_root / "missing.json"),
    "FEISHU_CODEX_PROJECT_DIR": str(_root / "project"),
}, clear=True):
    import attachment_store
    import bridge

# Even an unmocked write must stay away from the checkout's live state.
bridge.DATA_DIR = _root
for _attribute in ("STATE", "OUTBOX", "THREADS", "MANUAL_SEEN", "BOT_STATE"):
    setattr(bridge, _attribute, _root / getattr(bridge, _attribute).name)
attachment_store.MANIFEST = _root / attachment_store.MANIFEST.name
