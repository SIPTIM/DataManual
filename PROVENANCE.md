# SIPTIM data provenance rule

This is the canonical text of the SIPTIM data provenance rule. It applies to all
data produced from scans, images or PDFs in any SIPTIM repository, whether the work
is done by a person or by an AI agent (Claude Code sessions, subagents, other
tools). The goal is that every number or name in our datasets can be traced back to
a specific scan, a specific method and a specific command, and that the steps that
can be re-run are re-run by a test. Edit the rule here and nowhere else; the copies
in other repositories are generated from this file.

## Data provenance (MANDATORY, PI rule of 2026-12-11)

Applies to every session or agent that turns scans, images or PDFs into data
(transcription, OCR, parsing, model-vision reads). A deliverable that does not meet
all four points is not done.

1. **No inline code for data-producing steps.** Every crop, render, OCR or parse step
   whose output lands in `data/` is a committed script under
   `scripts/transcription/<campaign>/` and is run from there. Record the exact command
   lines in `scripts/transcription/<campaign>/RUNLOG.md`. Inline exploration is fine;
   inline production is not.
2. **Provenance record for every transcribed cell or name**, stored beside the data:
   scan file name and sha256, printed page, crop box, dpi, method
   (`model-vision` | `tesseract <version> <args>` | `pdf-text-layer`), model id and
   date, and every re-read with its reason (e.g. failed arithmetic check).
   Model-vision reads are documented, not reproducible: say so in the record.
3. **Archive the agent transcript.** At the end of the work, copy the agent's own
   `.jsonl` (under `~/.claude/projects/<project>/<session>/subagents/`) gzipped into
   `provenance/agent-logs/`, add a row to `provenance/agent-logs/INDEX.md`, and scan it
   for credentials before committing.
4. **Rebuild test.** A pytest re-runs the committed scripts on one or two fixture pages
   and matches the committed output; for model-vision cells it asserts that the
   provenance record exists.

Transcription discipline still applies: names and free text come from OCR or a text
layer, verbatim, never typed by eye; numbers read off an image must pass the table's
own arithmetic checks; source misprints are logged, never corrected.

## How this is propagated

The section above, from its heading down to the transcription-discipline paragraph,
is copied into other places:

- **Each SIPTIM repository's `CLAUDE.md`**, between the markers
  `<!-- BEGIN SIPTIM PROVENANCE RULE (synced from SIPTIM/DataManual/PROVENANCE.md; edit there) -->`
  and `<!-- END SIPTIM PROVENANCE RULE -->`. The copy is written by
  [`scripts/sync_provenance.py`](scripts/sync_provenance.py):

  ```bash
  uv run python scripts/sync_provenance.py path/to/repo           # write or update
  uv run python scripts/sync_provenance.py path/to/repo --check   # exit 1 if out of sync
  ```

  Everything outside the markers is left untouched. Rolled out to: DataManual,
  TelegrafiTelefoni, stable-geography, SIPr, phone-network, pystractors,
  docstrange. `networkexplorer` carries the rule on `main` without markers (it was
  the original), and `outcomes` received it in its own pull request.
- **The members-only organisation profile** (`SIPTIM/.github-private`,
  `profile/README.md`), as a short summary that links here.
- **The organisation-wide pull request template** (`SIPTIM/.github`,
  `PULL_REQUEST_TEMPLATE.md`), as a checklist for pull requests that add or change
  data produced from scans, images or PDFs.

After editing this file, re-run the sync script on every repository and open a pull
request in each one whose copy changed.
