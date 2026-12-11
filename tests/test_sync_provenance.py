"""Tests for scripts/sync_provenance.py, run as a subprocess like a user would."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "sync_provenance.py"
BEGIN = (
    "<!-- BEGIN SIPTIM PROVENANCE RULE "
    "(synced from SIPTIM/DataManual/PROVENANCE.md; edit there) -->"
)
END = "<!-- END SIPTIM PROVENANCE RULE -->"

SOURCE_V1 = """# Title

Purpose paragraph.

## Data provenance (MANDATORY, test)

1. Point one.
2. Point two.

Discipline paragraph.

## How this is propagated

Not part of the rule.
"""

SOURCE_V2 = SOURCE_V1.replace("Point two.", "Point two, revised.")


def run(repo, source, *extra):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(repo), "--source", str(source), *extra],
        capture_output=True, text=True,
    )


@pytest.fixture
def source(tmp_path):
    p = tmp_path / "PROVENANCE.md"
    p.write_text(SOURCE_V1)
    return p


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "myrepo"
    r.mkdir()
    return r


def section_of(text):
    return text[text.index(BEGIN): text.index(END) + len(END)]


def test_insert_into_missing_file(repo, source):
    res = run(repo, source)
    assert res.returncode == 0, res.stderr
    text = (repo / "CLAUDE.md").read_text()
    assert text.startswith("# myrepo: rules for Claude Code sessions and agents\n\n")
    assert BEGIN in text and END in text
    assert "## Data provenance (MANDATORY, test)" in text
    assert "Discipline paragraph." in text
    assert "How this is propagated" not in text
    assert "Purpose paragraph." not in text


def test_insert_into_existing_file_without_markers(repo, source):
    original = "# Existing\n\nSome intro.\n\n## Workflow\n\n- keep this\n"
    (repo / "CLAUDE.md").write_text(original)
    assert run(repo, source).returncode == 0
    text = (repo / "CLAUDE.md").read_text()
    # Title stays first, rule follows it, old content is preserved after it.
    assert text.startswith("# Existing\n\n" + BEGIN)
    assert text.endswith("\n\nSome intro.\n\n## Workflow\n\n- keep this\n")
    assert text.replace(section_of(text) + "\n\n", "") == original


def test_insert_into_file_without_title(repo, source):
    (repo / "CLAUDE.md").write_text("plain notes\n")
    assert run(repo, source).returncode == 0
    text = (repo / "CLAUDE.md").read_text()
    assert text.startswith(BEGIN)
    assert text.endswith(END + "\n\nplain notes\n")


def test_replace_existing_section(repo, source):
    assert run(repo, source).returncode == 0
    path = repo / "CLAUDE.md"
    path.write_text(path.read_text() + "\n## Local\n\nlocal rule\n")
    before = path.read_text()
    source.write_text(SOURCE_V2)
    assert run(repo, source).returncode == 0
    after = path.read_text()
    assert "Point two, revised." in after
    assert "Point two.\n" not in after
    assert after.count(BEGIN) == 1 and after.count(END) == 1
    # Text outside the markers is byte-identical.
    assert before.split(BEGIN)[0] == after.split(BEGIN)[0]
    assert before.split(END)[1] == after.split(END)[1]


def test_idempotent(repo, source):
    (repo / "CLAUDE.md").write_text("# Existing\n\nbody\n")
    assert run(repo, source).returncode == 0
    first = (repo / "CLAUDE.md").read_bytes()
    res = run(repo, source)
    assert res.returncode == 0
    assert "unchanged" in res.stdout
    assert (repo / "CLAUDE.md").read_bytes() == first


def test_check_in_sync_and_out_of_sync(repo, source):
    assert run(repo, source, "--check").returncode == 1  # file missing
    assert run(repo, source).returncode == 0
    before = (repo / "CLAUDE.md").read_bytes()
    res = run(repo, source, "--check")
    assert res.returncode == 0 and "in sync" in res.stdout
    source.write_text(SOURCE_V2)
    res = run(repo, source, "--check")
    assert res.returncode == 1 and "differs" in res.stdout
    # --check never writes.
    assert (repo / "CLAUDE.md").read_bytes() == before


def test_check_reports_absent_markers(repo, source):
    (repo / "CLAUDE.md").write_text("# X\n\nno rule here\n")
    res = run(repo, source, "--check")
    assert res.returncode == 1 and "markers absent" in res.stdout


def test_unmarked_rule_is_not_duplicated(repo, source):
    rule = SOURCE_V1.split("## How")[0].split("Purpose paragraph.\n\n")[1]
    original = "# X\n\n" + rule + "\n## General\n\nstuff\n"
    (repo / "CLAUDE.md").write_text(original)
    res = run(repo, source, "--check")
    assert res.returncode == 1 and "matches the canonical text" in res.stdout
    res = run(repo, source)
    assert res.returncode == 2 and "without markers" in res.stderr
    assert (repo / "CLAUDE.md").read_text() == original


def test_real_provenance_md_has_rule():
    text = (ROOT / "PROVENANCE.md").read_text()
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import sync_provenance as sp
    finally:
        sys.path.pop(0)
    rule = sp.extract_rule(text)
    assert rule.startswith("## Data provenance (MANDATORY")
    for n in ("1. **No inline code", "2. **Provenance record", "3. **Archive the agent",
              "4. **Rebuild test"):
        assert n in rule
    assert rule.rstrip().endswith("source misprints are logged, never corrected.")
    assert "How this is propagated" not in rule
