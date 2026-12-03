"""Deterministic repository context selection; never executes repository content."""
from __future__ import annotations

import fnmatch
import os
import re
from pathlib import Path
from typing import Iterable

DEFAULT_IGNORES = {".git", ".hg", ".svn", "node_modules", "vendor", ".venv", "venv", "dist", "build", "__pycache__", ".next", "target"}
SENSITIVE_NAME = re.compile(r"(^|[._-])(secret|secrets|credential|credentials|token|password|passwd|private|id_rsa|id_ed25519)([._-]|$)", re.I)
BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".pdf", ".zip", ".gz", ".parquet", ".sqlite", ".db", ".exe", ".dll", ".so", ".dylib", ".woff", ".woff2", ".mp4", ".mp3", ".pem", ".key", ".p12", ".pfx", ".crt", ".cer"}


def _keywords(query: str) -> set[str]:
    return {word.lower() for word in re.findall(r"[A-Za-z0-9_+-]{2,}", query)}


def select_context(root: str | Path, query: str, budget_bytes: int, *, max_file_bytes: int = 200_000,
                   ignore_patterns: Iterable[str] = ()) -> dict:
    """Select text files by deterministic lexical relevance under a byte cap.

    Security defaults exclude common generated directories, likely credential files,
    symlinks and binary-looking files. This is a risk-reduction filter, not secret scanning.
    """
    base = Path(root).resolve()
    if not base.is_dir():
        raise ValueError("root must be an existing directory")
    if not isinstance(budget_bytes, int) or isinstance(budget_bytes, bool) or budget_bytes < 1:
        raise ValueError("budget_bytes must be a positive integer")
    if not isinstance(max_file_bytes, int) or isinstance(max_file_bytes, bool) or max_file_bytes < 1:
        raise ValueError("max_file_bytes must be a positive integer")
    terms = _keywords(query)
    if not terms:
        raise ValueError("query must contain at least one searchable term")
    ignored = DEFAULT_IGNORES
    patterns = tuple(ignore_patterns)
    candidates, skipped = [], []
    for parent, dirs, files in os.walk(base, followlinks=False):
        current = Path(parent)
        dirs[:] = sorted(d for d in dirs if d not in ignored and not (current / d).is_symlink())
        for name in sorted(files):
            path = current / name
            rel = path.relative_to(base).as_posix()
            if path.is_symlink():
                skipped.append({"path": rel, "reason": "symlink"}); continue
            if any(fnmatch.fnmatch(rel, pattern) for pattern in patterns):
                skipped.append({"path": rel, "reason": "user_ignore"}); continue
            if path.name.lower().startswith(".env") or SENSITIVE_NAME.search(path.name):
                skipped.append({"path": rel, "reason": "sensitive_name"}); continue
            if path.suffix.lower() in BINARY_SUFFIXES:
                skipped.append({"path": rel, "reason": "binary_extension"}); continue
            try:
                size = path.stat().st_size
                if size > max_file_bytes:
                    skipped.append({"path": rel, "reason": "file_too_large"}); continue
                raw = path.read_bytes()
                text = raw.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                skipped.append({"path": rel, "reason": "unreadable_or_non_utf8"}); continue
            lowered = rel.lower() + "\n" + text.lower()
            score = sum(lowered.count(term) for term in terms)
            # Relevant paths win ties; then lexical path order keeps results reproducible.
            path_score = sum(2 for term in terms if term in rel.lower())
            if score or path_score:
                candidates.append((-(score + path_score), rel, raw, text, score + path_score))
    candidates.sort(key=lambda row: (row[0], row[1]))
    selected, used = [], 0
    for _, rel, raw, text, score in candidates:
        if used + len(raw) > budget_bytes:
            skipped.append({"path": rel, "reason": "byte_budget"}); continue
        selected.append({"path": rel, "content": text, "bytes": len(raw), "relevance_score": score})
        used += len(raw)
    return {"root": str(base), "query": query, "budget_bytes": budget_bytes, "used_bytes": used,
            "files": selected, "skipped": sorted(skipped, key=lambda row: (row["path"], row["reason"])),
            "selection_note": "Lexical relevance only; byte size is exact UTF-8 bytes. No token count is claimed."}
