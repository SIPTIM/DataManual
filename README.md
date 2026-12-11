# DataManual

Shared rules and tooling for all SIPTIM repositories.

- [**PROVENANCE.md**](PROVENANCE.md): the data provenance rule (mandatory). It applies
  to all data produced from scans, images or PDFs in any SIPTIM repository, by people
  or AI agents.
- [`scripts/sync_provenance.py`](scripts/sync_provenance.py): copies the rule into a
  repository's `CLAUDE.md` and checks that the copy is up to date.

Development: `uv sync`, then `uv run pytest`.
