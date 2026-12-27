"""Vercel function for /api/demo."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from taskdsl.web import HostedHandler


class handler(HostedHandler):
    pass
