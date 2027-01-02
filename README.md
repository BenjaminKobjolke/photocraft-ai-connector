# PhotoCraft AI Connector

Builds layered PSDs and their PNGs with `photocraft-cli`: the headline panel of a video, the brand banner of a vertical
short, and the frames of a story. Texts stay editable Type layers; every PNG is exported from its PSD.

## Requirements

- Windows with [PhotoCraft](https://github.com/storytold/photocraft) and [uv](https://docs.astral.sh/uv/)
- `ffmpeg` on the `PATH` for the `story` command
- the fonts that the style, layout or template names

## Setup

```bat
install.bat
```

| Environment variable | Meaning | Default |
|---|---|---|
| `PHOTOCRAFT_CLI` | path of `photocraft-cli.exe` | `C:\Program Files\PhotoCraft\photocraft-cli.exe` |
| `PHOTOCRAFT_CONNECTOR_LOG` | log level: `DEBUG`, `INFO`, `WARNING`, `ERROR` | `INFO` |

## Commands

```bash
uv run photocraft-connector headlines <headlines.json> --style <style.json> --out <folder> [--only 1,3]
uv run photocraft-connector story <story folder> --layout <layout.json> [--posts-folder <name>] [id ...]
```

From another folder: `uv run --project "D:/GIT/BenjaminKobjolke/photocraft-ai-connector" photocraft-connector ...`, or
`start.bat ...`. Exit codes: 0 done, 1 a failure with its message on stderr, 2 wrong arguments. A run overwrites its
PSDs and PNGs, so a change made by hand in a PSD is lost.

### headlines

Writes `base.png` (the empty card) and `beat_NN.png` for each entry of `beats`, each with its PSD, and prints
`{"base": ..., "beats": [{"number": ..., "png": ...}]}` to stdout. A beat may have `headline`, `fact`, `step` with
`steps`, and `image` (relative to the folder of `headlines.json`).

### story

Reads `<folder>/story.json` and, for every frame without a `background`, the picture `<folder>/art/<id>-<slug>.png`.
Writes `<folder>/<id>-<slug>.psd`, `.png` and `<folder>/<posts folder>/<id>-<slug>.jpg`, four frames at a time.

The posts folder is `--posts-folder`, else `posts_folder` of the layout, else `whatsapp`. It must be one plain folder
name, not a path.

`story.json` is a list of frames; each text is `[template layer, text, options]`:

```json
[
  {
    "id": "06",
    "slug": "beispiel",
    "top": [
      ["Body", "So könnte das klingen …"],
      ["Accent", "„War bei mir auch so!“", { "indent": 80 }]
    ],
    "bottom": [],
    "art": [540, 985, 103],
    "fade": 50
  }
]
```

| Text option | Effect |
|---|---|
| `indent` | moves the text right, in px |
| `color` | colour of the whole text |
| `mark` | sets this phrase bold and in the mark colour; it must match the text exactly |

| Optional frame key | Meaning |
|---|---|
| `art` | picture as `[centre x, centre y, scale in percent]` |
| `gap` | px between text layers |
| `fade` | length of the shade's fade, in px |
| `shade` | opacity of the text shade, in percent |
| `logo` | shows logo and web address, moved by `[dx, dy]` px |
| `background` | colour `"#rrggbb"` instead of a picture, without shades; not together with `art`, `fade` or `shade` |

Each layer may be used once per frame, in `top` or `bottom`; unused layers are hidden. An unknown key is an error.

`layout.json` holds the brand's values and lies beside its template PSD. All keys except `posts_folder` are required:

| Key | Meaning |
|---|---|
| `template` | the PSD, relative to `layout.json` |
| `mark_color` | colour of a marked phrase |
| `top`, `bottom`, `left`, `right` | the text zone, in px: `top` texts flow down from `top`, `bottom` texts end at `bottom` |
| `height` | height of the template |
| `gap`, `fade`, `shade`, `art` | defaults of the frame keys above |
| `layers` | per text layer: `leading`, font `axes`, and `mark_axes` for a marked phrase |
| `posts_folder` | optional: folder for the JPEGs inside the story folder, default `whatsapp` |

Besides its text layers the template needs the layers `Background`, `Shade Top`, `Shade Bottom` (gradient fills), `Logo`,
`Web Icon` and `Web`. Example: `tests/fixtures/layout.json`.

## Use from another Python project

```toml
[tool.uv.sources]
photocraft-ai-connector = { path = "../photocraft-ai-connector", editable = true }
```

| Name | What it does |
|---|---|
| `headlines.render_all(style, beats, out_dir, base_dir=".", only=None)` | all states; returns the dict the command prints |
| `headlines.render_beat(style, beat, out, base_dir=".")` | one state; returns the PNG's path |
| `headlines.layers(style, beat=None, lines=1, picture=None, size=None)` | the `Doc` of one state, nothing rendered |
| `banner.panel(look, kicker, title, output, art)` | banner PNG and PSD; `output` and `art` are `Path`s |
| `story.build_story(folder, layout_path, ids=(), *, posts_folder=None)` | the `story` command |
| `client.Doc` | a new document: `cmd()`, `place()`, `args()`, `.commands`, `measure()`, `save(png)` |
| `errors.ConnectorError` | every expected failure |

## Development

```bat
tools\run_tests.bat
tools\run_integration_tests.bat
uv run ruff check
uv run ruff format --check
uv run mypy src
```

Tests that need PhotoCraft are in `tests/integration` and are skipped when it is not installed.
