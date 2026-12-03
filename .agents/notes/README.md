# Timeline

One shared, append-only history for every role: `YYYY-MM-DD-HHMM-<role>-<slug>.md`, named from the host clock. Format: [docs/schemas.md](../../docs/schemas.md#note). Template: [docs/templates/note.md](../../docs/templates/note.md).

- Write a note when something worth keeping happened: a decision and why, an outcome, a failure, a correction. Not for every run.
- Name the to-do the note works under in its `links`.
- Never edit a note. Correct it with a new note that links back.
- Read notes on demand (`grep -rl <word> .agents/notes`), not through.
- Fourteen days after a month ends, `python3 .agents/tools/archive.py` moves its notes to `archive/YYYY-MM/` and writes a digest stub in `digests/`; the Linter writes the digest's summary.
