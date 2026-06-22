"""Git URL helpers.

We no longer clone repositories ourselves: remote URLs are handed to
``trivy repo``, which clones internally. These helpers just classify a target
(URL vs local path) and derive a friendly repo name for reports and the
(later) GitHub popularity lookup.
"""

from __future__ import annotations

import re

_REMOTE_PREFIXES = ("http://", "https://", "git://", "ssh://", "git@")


def is_remote_url(target: str) -> bool:
    """Heuristically decide whether a target is a remote git URL vs local path."""
    t = target.strip()
    if t.startswith(_REMOTE_PREFIXES):
        return True
    # scp-like syntax (git@host:org/repo) or an explicit .git suffix.
    return t.endswith(".git") and "://" not in t and "/" in t


def repo_name_from_url(url: str) -> str:
    """Derive a human/file-friendly repo name from a clone URL.

    e.g. ``https://github.com/OWASP/NodeGoat.git`` -> ``NodeGoat``.
    """
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[: -len(".git")]
    last = re.split(r"[/:]", cleaned)[-1]
    return last or cleaned
