# Create the project and port the PhotoCraft scripts

Written 2026-12-26 from video-helper. This is file 1 of 3 and has to be done first.

- Plan behind it: `D:\GIT\BenjaminKobjolke\video-helper\claude-plans\this-project-and-this-declarative-lake-of-74ea8ee2-b54b-45dc-91d3-ce38f36abded.md`
- File 2 (after this one): `D:\GIT\BenjaminKobjolke\video-helper\feedback\2026_12_26_USE_PHOTOCRAFT_CONNECTOR.md`
- File 3 (after this one): `D:\GIT\BenjaminKobjolke\graphics-helper\feedback\2026_12_26_STORY_BUILD_MOVED_TO_CONNECTOR.md`

## Why

Code that drives `photocraft-cli` is spread over loose scripts: a wrapper and two layout
scripts in video-helper, and a story builder that is copied into every story folder (two
copies exist and have already diverged). This folder becomes the one packaged, tested Python
project for all of it, under the coding rules. video-helper will use it as a uv dependency;
graphics-helper will call its command.

This folder is empty apart from `feedback/` and is not a git repository yet.

## What to port

Copy from these files. They stay where they are until file 2 is done: do not change
video-helper or the story folder from this repo.

| Source | Becomes | What it is |
|---|---|---|
| `D:\GIT\BenjaminKobjolke\video-helper\tools\photocraft.py` | `client.py` | `CLI`, `call`, `run`, `kinds`, `Doc` (`cmd`, `args`, `measure`, `save`): collects commands, saves the PSD, exports the PNG from it |
| `D:\GIT\BenjaminKobjolke\video-helper\headline-style\render.py` | `headlines.py` | the headline panel as layers: `content`, `headline`, `picture_of`, `measure`, `layers`, `png_size`, `render_base`, `render_beat`, `render_all`, and its command line |
| `D:\GIT\BenjaminKobjolke\video-helper\tools\short_specs.py`: only `subject()`, `panel()` and the constants `WIDTH`, `HEIGHT`, `SAFE_BOTTOM`, `MARGIN`, `PANEL`, `ASCENT` | `banner.py` | the brand banner of a vertical short; `subject()` cuts the picture's subject out with Pillow |
| `D:\Sync\Concat\20261225 - GoRabbits - Neujahrsseminar\build_story.py` (the newer of the two copies) | `story.py` | story frames from a brand's template PSD and a `story.json` |

Not ported:

- `headline-style\style.json` stays in video-helper: it is data that other video-helper
  tools read too. Every function in `render.py` already takes `style` as a parameter; the
  command line gets a required `--style` instead of the default beside the script.
- The caption code in `short_specs.py` (`glued`, `join`, `wrap`, `captions`, `zoom_cuts`,
  `main`) stays in video-helper: it has nothing to do with PhotoCraft.
- `D:\Sync\MediaAssetLibrary\brands\*\story\build_templates.sh` and the Nutriniche
  `build_story.sh`: one-off shell scripts beside their assets.

What PhotoCraft's commands take and where they fall short is written down in
`D:\GIT\BenjaminKobjolke\graphics-helper\docs\PHOTOCRAFT.md`. The current story format is in
`D:\GIT\BenjaminKobjolke\graphics-helper\docs\STORY_BUILD.md`.

## 1. Create the project

1. Run `/coding-rules:new-project` (type `python-cli`; it asks for the template, the
   remembered one is `D:\GIT\BenjaminKobjolke\google-play-app-updater`). Take only the
   scaffolding from the template (`pyproject.toml`, `.gitignore`, `.gitattributes`,
   `.python-version`, `install.bat`, `update.bat`, `start.bat`, `tools/`), not its app code.
   Keep this `feedback/` folder.
2. `git init`.
3. Layout. The template's package is literally named `src`. Another project cannot import
   that, so use a real package name:

   ```
   pyproject.toml            name "photocraft-ai-connector", hatchling,
                             packages = ["src/photocraft_connector"], dependencies = ["pillow"],
                             dev group: ruff, mypy, pytest; [tool.ruff] extend-exclude = ["*.md"];
                             [project.scripts] photocraft-connector = "photocraft_connector.cli:main"
   src/photocraft_connector/
     settings.py             path of photocraft-cli.exe, default
                             C:\Program Files\PhotoCraft\photocraft-cli.exe, env override PHOTOCRAFT_CLI
     app_logger.py           AppLogger
     errors.py               ConnectorError
     client.py
     headlines.py
     banner.py
     story.py
     cli.py                  argparse with the two commands below
   tests/                    pytest, with fixtures/style.json, fixtures/story.json, fixtures/layout.json
   ```
4. Run `/coding-rules:apply` with `COMMON_RULES.md`, `IMPLEMENTATION_FLOW.md`,
   `PYTHON_RULES.md` and `project_type/PYTHON_CLI.md`. The skill asks about delegation and the
   graphify addon. Add `coding-rules.json` to `.gitignore`.
5. Write `CLAUDE.md` and `README.md`: what the package is, the two commands, the modules
   other projects import, and the pointer to `graphics-helper\docs\PHOTOCRAFT.md`.

## 2. Port the code

Read `CODING_RULES.md` and `IMPLEMENTATION_FLOW.md` first.

Move the code, do not redesign it. Keep the layout numbers and the comments that explain them
(`ASCENT`, `CONTENT`, `BOX_BASELINE`, `FACT_LINE`, the `shortcut:` notes, "a box that is too low
cuts the last lines without an error"). Keep every check the code makes today. What the rules
change:

- type hints on public functions;
- `ConnectorError` instead of `sys.exit`, `FileNotFoundError` and `RuntimeError` below the
  command line: PhotoCraft not installed, a failed `photocraft-cli` call (keep the last 800
  characters of its output in the message), a title that reaches into the bottom 340 px, a
  PNG of the wrong size, a story layer used twice. `cli.py` turns it into a message and a
  non-zero exit code;
- `AppLogger` instead of `print`. The JSON result of the `headlines` command stays on stdout:
  it is that command's result.

The `--selftest` switches are not ported: their asserts become pytest tests.

### What video-helper will import

File 2 is written against these names. Keep them, or change file 2 with them.

| Name | Used by |
|---|---|
| `photocraft_connector.headlines.render_all(style, beats, out_dir, base_dir=".", only=None)` returning `{"base": str, "beats": [{"number": int, "png": str}]}` | `make_headlines.py` |
| `photocraft_connector.headlines.render_beat(style, beat, out, base_dir=".")` returning the PNG's path | `make_short.py` |
| `photocraft_connector.headlines.layers(style, beat=None, lines=1, picture=None, size=None)` returning a `Doc` whose `.commands` is a list of `(command, params)` | the self-check of `make_headlines.py` |
| `photocraft_connector.banner.panel(look, kicker, title, output, art)` | `short_specs.py` |
| `photocraft_connector.errors.ConnectorError` | `short_specs.py`, to end with its message |

video-helper runs its self-checks with `python -I`. The package has to import in isolated
mode from an editable install, so no `sys.path` tricks.

### Commands

```
photocraft-connector headlines <headlines.json> --style <style.json> --out <folder> [--only 1,3]
photocraft-connector story <story folder> --layout <layout.json> [id ...]
```

`headlines` is the command line `render.py` has today, with `--style` required.

### The story builder

This is the only part that changes. Today the script is copied into each story folder and
edited there (`FRAMES`), and the brand's values are constants in it. Make it one shared
command that is never edited per story:

- The brand's values go into a layout file beside the brand's template:
  `D:\Sync\MediaAssetLibrary\brands\gorabbits\story\layout.json`. It holds everything that is
  a module constant today: the template path, the mark colour, the text zone (`TOP`, `BOTTOM`,
  `LEFT`, `RIGHT`), `GAP`, `FADE`, `HEIGHT`, the default shade, and per text layer its leading
  and font axes. That folder is outside this repo: create the file there and keep a copy as a
  test fixture.
- The per-frame exceptions that are in `FRAMES` today (`art`, `gap`, `fade`, `shade`, `logo`)
  become optional keys of that frame in `story.json`.
- `story <folder>` reads `<folder>\story.json` and `<folder>\art\<id>-<slug>.png`, and writes
  `<folder>\<id>-<slug>.psd`, `.png` and `<folder>\whatsapp\<id>-<slug>.jpg` (ffmpeg, as
  today). Four frames at a time, as today.

No backward compatibility is needed: old stories will not be built again. The `story.json`
format may change freely, and the `build_story.py` copies in the old story folders do not
have to keep working. Do not write a migration.

## 3. Tests

- Without PhotoCraft: `Doc.args()` (umlauts and `„“` survive), the layer names and the Fact
  offset of `headlines.layers` (the asserts in `render.py`'s `selftest`), the command list of
  one story frame, the "layer used twice" error, and the command line: arguments, invalid
  input, exit codes, no side effect on import.
- With PhotoCraft, skipped when the exe is missing (the scripts print "PhotoCraft not
  installed; ... skipped" today): `measure`, the PNG's size, and `kinds(...)` reporting `Type`
  for the texts of a headline, a banner and a story frame.

## 4. Check before calling it done

1. `tools\run_tests.bat`, `uv run ruff check`, `uv run ruff format --check` and
   `uv run mypy src` are clean, and the PhotoCraft tests ran on this PC.
2. The headline panel and the banner are in use for current videos, so their look must not
   change. Render both ways into scratch folders and compare the PNGs by file hash, then by
   eye where a hash differs:
   - `python D:\GIT\BenjaminKobjolke\video-helper\headline-style\render.py <headlines.json> --out <old>`
     against
     `photocraft-connector headlines <headlines.json> --style D:\GIT\BenjaminKobjolke\video-helper\headline-style\style.json --out <new>`,
     for one Concat project that has a `headlines.json` in its folder
     (`D:\Sync\Concat\<project>\headlines.json`);
   - `panel()` from `video-helper\tools\short_specs.py` against `banner.panel` with the same
     arguments.
3. Story: copy `D:\Sync\Concat\20261225 - GoRabbits - Neujahrsseminar` (`story.json` and
   `art\`) into a scratch folder, move its `FRAMES` values into the `story.json`, build it
   with `photocraft-connector story` and Read the PNGs. They have to look right; they do not
   have to match the old files.
4. `/coding-rules:enforce` reports no violations.
