# Configurable folder for the JPEGs of the `story` command

Written 2027-01-02 from graphics-helper. Change request for the `story` command.

- Where the need came up: `D:\GIT\BenjaminKobjolke\graphics-helper\docs\CAROUSEL.md`, section "Build and post"
- Layout that will use it: `D:\Sync\MediaAssetLibrary\brands\gorabbits\carousel\layout.json`

## Why

`build()` in `src/photocraft_connector/story.py` always writes the JPEGs to `<folder>/whatsapp/`. The command now also
builds Instagram carousels, so their Instagram files lie in a folder called `whatsapp`, next to a folder
`whatsapp-status` with the real WhatsApp version. That confused the user.

## What to implement

1. An optional key `posts_folder` in `layout.json`, default `"whatsapp"`:

   ```json
   { "template": "slide.psd", "posts_folder": "instagram" }
   ```

   (shortened, the other keys stay required)

2. An optional argument `--posts-folder <name>` of `story`, which wins over the layout:

   ```bash
   uv run photocraft-connector story "<carousel>/whatsapp-status" --layout "<carousel layout.json>" --posts-folder whatsapp
   ```

   It is needed because the WhatsApp version of a carousel is built with the same layout. Without it, its JPEGs would
   land in `whatsapp-status/instagram/`.

| Case | Behaviour |
|---|---|
| neither is set | `<folder>/whatsapp/`, as today |
| `posts_folder` in the layout | `<folder>/<posts_folder>/` |
| `--posts-folder` given | `<folder>/<name>/`, whatever the layout says |
| value is not one plain folder name (empty, `.`, `..`, a path, not a string) | `ConnectorError` that names the value, before a frame is built |

No breaking change: existing `layout.json` files and calls work as before. File names and the JPEG settings stay the same.

Please also update the `story` section of `README.md` (the output path, the "All keys are required" sentence and the key
table), the docstring of `build()`, and the tests.

## When it is done

Write a feedback file into `D:\GIT\BenjaminKobjolke\graphics-helper\feedback\`. graphics-helper then adds
`"posts_folder": "instagram"` to the carousel `layout.json` and removes the manual move from `docs/CAROUSEL.md`. The key
must not be added earlier: today an unknown key in `layout.json` is an error and would stop every carousel build.
