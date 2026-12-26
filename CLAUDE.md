# Version
3

# Coding Rules (Pointer)

This project's rules live in two files in the project root:

- `CODING_RULES.md` — code quality and conventions. BINDING for all code work in
  this repository, always.
- `IMPLEMENTATION_FLOW.md` — the end-to-end flow to follow when planning and
  implementing a change (checks, gates, Definition of Done).

MANDATORY: Before writing or editing ANY code, you MUST Read BOTH files in full
**in the current session**. Do not rely on memory of a previous session, a
summary, or partial reads.

If you are about to make a code change and have not read both files in this
session: STOP, read them, then continue.

An external tool may orchestrate the implementation itself. When a skill or run
states that the implementation is orchestrated, ignore `IMPLEMENTATION_FLOW.md`
entirely — the orchestrator runs those steps as its own phases. `CODING_RULES.md`
stays binding either way.

Next to `CODING_RULES.md`, apply also writes `CODING_RULES_PLAN.md`,
`CODING_RULES_REVIEW.md` and `CODING_RULES_CODE.md`. When an orchestrator's run
instructions name one of these step files, that file replaces `CODING_RULES.md`
for that run; without such an instruction, `CODING_RULES.md` stays binding in full.

Do not inline rules back into this file and do not use `@import` for either file —
they are intentionally referenced, not imported.


This project's code directory is `src/` (the scan root of the graphify graph).

# PhotoCraft AI Connector

Packaged Python code that drives `photocraft-cli`. Two commands, `photocraft-connector headlines` and
`photocraft-connector story`; `README.md` describes them and the JSON files they read.

- `client.py` runs `photocraft-cli` (`Doc`, `TemplateDoc`); `headlines.py`, `banner.py` and `story.py` build on it.
- video-helper imports `headlines.render_all`, `.render_beat`, `.layers`, `banner.panel` and `errors.ConnectorError`.
  Keep these names and signatures, or change video-helper with them.
- Command ids, parameters and known limits of PhotoCraft:
  `D:\GIT\BenjaminKobjolke\graphics-helper\docs\PHOTOCRAFT.md`. Read it before adding a PhotoCraft command.
- The layout numbers are measured and finished videos depend on them. After changing `headlines.py` or `banner.py`,
  compare the PNGs' pixels with the old ones. File hashes always differ: PhotoCraft writes new metadata each time.
- The GoRabbits layout is `D:\Sync\MediaAssetLibrary\brands\gorabbits\story\layout.json`; `tests/fixtures/layout.json`
  is a copy of it.

Checks: `tools\run_tests.bat`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy src`. No Python import
may have side effects, and the package must import under `python -I`.
