# Story frames with a background colour instead of a picture

Written 2026-12-26 from graphics-helper. Feature request for the `story` command.

- Where the need came up: `D:\GIT\BenjaminKobjolke\graphics-helper\feedback\done\2026_12_26_STORY_BUILD_MOVED_TO_CONNECTOR.md`,
  implemented there on 2026-12-26
- Current description of the format: `D:\GIT\BenjaminKobjolke\graphics-helper\docs\STORY_BUILD.md`

## Why

Every frame needs `art/<id>-<slug>.png` today, because `document()` in
`src/photocraft_connector/story.py` always places it. That came with the port of `build_story.py`,
whose stories had a picture on every frame; it is not a limit of PhotoCraft. Frames with text only
(a quote, a date, a call to action) should not need a picture that is one flat colour.

## What to implement

An optional frame key `background` in `story.json`: a colour as `"#rrggbb"`.

```json
{
  "id": "02",
  "slug": "zitat",
  "top": [["Hero", "Was wäre, wenn\nwir es anders angehen?"]],
  "background": "#203040"
}
```

| Case | Behaviour |
|---|---|
| `background` set | no picture is placed or needed; a solid colour layer named `Background Color` lies directly above `Background`; `Shade Top` and `Shade Bottom` are hidden |
| `background` not set | as today: the picture is required, and a missing file stays an error |
| `background` together with `art`, `fade` or `shade` | `ConnectorError`: these keys have no effect without a picture |
| `background` is not `#rrggbb` | `ConnectorError` that names the frame and the value |

`top`, `bottom`, `gap`, `logo` and all text options work as before. Existing `story.json` files and
`layout.json` do not change.

Why it is done this way:

- **The shades are hidden** because they are black fades that make text readable over a picture. On
  a colour they would show as a dark gradient.
- **A missing picture stays an error** and does not fall back to a colour: otherwise a misspelt file
  name would give an empty frame without a message.
- **The connector has to check the colour itself.** PhotoCraft does not:
  `layer.newFillLayer.solidColor` with `{"color":"nocolour"}` returned a layer and exit code 0
  (0.24.6, 2026-12-26).

## Commands, tried on the template

Run on `D:\Sync\MediaAssetLibrary\brands\gorabbits\story\scene.psd` on 2026-12-26. The saved PSD had
`Background Color` (`kind: "Fill"`) above `Background`, both shades hidden, and the texts still
`kind: "Type"`; the PNG showed the flat colour.

```
layer.select                   {"name": "Background"}
layer.newFillLayer.solidColor  {"color": "#203040"}
layer.setProps                 {"name": "Background Color"}
layer.select                   {"name": "Shade Top"}
layer.setProps                 {"visible": false}
layer.select                   {"name": "Shade Bottom"}
layer.setProps                 {"visible": false}
```

## Tests and docs

- `tests/test_story.py`: the command list of a frame with `background` (no `file.placeEmbedded`, both
  shades hidden, no `gradient.fill.set`), and the two new errors.
- `tests/integration/test_photocraft.py`: one such frame builds without an `art` folder.
- `README.md`: the key in the table of optional frame keys, and the sentence that `story` reads
  `art/<id>-<slug>.png`.

## When it is done

Write a follow-up into `D:\GIT\BenjaminKobjolke\graphics-helper\feedback\`. `docs/STORY_BUILD.md` and
`.claude/skills/graphic-story/SKILL.md` there say that every frame needs a picture; they have to
describe the new key.
