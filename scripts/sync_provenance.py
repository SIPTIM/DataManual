"""Copy the SIPTIM data provenance rule into a repository's CLAUDE.md.

The canonical rule lives in PROVENANCE.md at the root of SIPTIM/DataManual. This
script reads the rule section from that file (from the "## Data provenance" heading
up to the next "## " heading) and writes it into <repo>/CLAUDE.md between two marker
comments. Everything outside the markers is left untouched.

Usage:
    python scripts/sync_provenance.py REPO [--source PROVENANCE.md] [--check]

Exit codes: 0 = in sync (or written), 1 = out of sync (--check only), 2 = error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BEGIN = (
    "<!-- BEGIN SIPTIM PROVENANCE RULE "
    "(synced from SIPTIM/DataManual/PROVENANCE.md; edit there) -->"
)
END = "<!-- END SIPTIM PROVENANCE RULE -->"
RULE_HEADING = re.compile(r"^## Data provenance\b", re.MULTILINE)
DEFAULT_SOURCE = Path(__file__).resolve().parent.parent / "PROVENANCE.md"


class SyncError(Exception):
    """The target file is in a state the script refuses to edit."""


def extract_section(text: str) -> str | None:
    """Return the "## Data provenance" section of `text`, or None if absent.

    The section runs from the heading up to (not including) the next "## "
    heading or the end of the text. Trailing blank lines are dropped and the
    result ends with exactly one newline.
    """
    m = RULE_HEADING.search(text)
    if m is None:
        return None
    rest = text[m.start():]
    nxt = re.search(r"^## ", rest[1:], re.MULTILINE)
    body = rest if nxt is None else rest[: nxt.start() + 1]
    return body.rstrip() + "\n"


def extract_rule(source_text: str) -> str:
    rule = extract_section(source_text)
    if rule is None:
        raise SyncError("source has no '## Data provenance' section")
    return rule


def render_section(rule: str) -> str:
    """The marked block, ending with a single newline."""
    return f"{BEGIN}\n{rule}{END}\n"


def has_markers(text: str) -> bool:
    return BEGIN in text and END in text


def apply(target: str | None, rule: str, title: str) -> str:
    """Return the new CLAUDE.md text with the rule section written in.

    `target` is the current file content, or None if the file does not exist.
    """
    section = render_section(rule)
    if target is None:
        return f"# {title}\n\n{section}"

    n_begin, n_end = target.count(BEGIN), target.count(END)
    if (n_begin, n_end) == (1, 1):
        start = target.index(BEGIN)
        stop = target.index(END, start) + len(END)
        if stop <= start:
            raise SyncError("END marker comes before BEGIN marker")
        return target[:start] + section.rstrip("\n") + target[stop:]
    if n_begin or n_end:
        raise SyncError(
            f"found {n_begin} BEGIN and {n_end} END markers; expected one of each"
        )

    if RULE_HEADING.search(target):
        raise SyncError(
            "file already has a '## Data provenance' section without markers; "
            "replace it with the marked block by hand to avoid a duplicate"
        )

    # Insert right after a leading H1 title, otherwise at the top.
    lines = target.splitlines(keepends=True)
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].startswith("# "):
        head = "".join(lines[: i + 1]).rstrip("\n")
        rest = "".join(lines[i + 1 :]).lstrip("\n")
        out = f"{head}\n\n{section}"
    else:
        rest = target.lstrip("\n")
        out = section
    if rest:
        out += "\n" + rest
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("repo", type=Path, help="path to a local clone of the repository")
    p.add_argument("--source", type=Path, default=DEFAULT_SOURCE,
                   help="canonical PROVENANCE.md (default: the one in this repo)")
    p.add_argument("--check", action="store_true",
                   help="do not write; exit 1 if CLAUDE.md is out of sync")
    args = p.parse_args(argv)

    try:
        rule = extract_rule(args.source.read_text(encoding="utf-8"))
    except (OSError, SyncError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    repo = args.repo.resolve()
    if not repo.is_dir():
        print(f"error: {args.repo} is not a directory", file=sys.stderr)
        return 2
    path = repo / "CLAUDE.md"
    current = path.read_text(encoding="utf-8") if path.exists() else None

    if args.check:
        if current is None:
            print(f"out of sync: {path} does not exist")
            return 1
        if not has_markers(current):
            existing = extract_section(current)
            if existing is None:
                print(f"out of sync: markers absent and no rule section in {path}")
            elif existing == rule:
                print(f"out of sync: markers absent in {path}; "
                      "the unmarked rule section matches the canonical text")
            else:
                print(f"out of sync: markers absent in {path}; "
                      "the unmarked rule section differs from the canonical text")
            return 1
        try:
            new = apply(current, rule, repo.name)
        except SyncError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        if new != current:
            print(f"out of sync: content between the markers differs in {path}")
            return 1
        print(f"in sync: {path}")
        return 0

    try:
        new = apply(current, rule,
                    f"{repo.name}: rules for Claude Code sessions and agents")
    except SyncError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if new == current:
        print(f"unchanged: {path}")
    else:
        path.write_text(new, encoding="utf-8")
        print(f"{'created' if current is None else 'updated'}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
