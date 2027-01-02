"""The command line: `photocraft-connector headlines ...` and `photocraft-connector story ...`.

Exit codes: 0 done, 1 a failure with its message on stderr, 2 wrong arguments.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from photocraft_connector import headlines, story
from photocraft_connector.app_logger import AppLogger
from photocraft_connector.errors import ConnectorError
from photocraft_connector.json_file import load_json
from photocraft_connector.settings import Settings


def _numbers(value: str) -> set[int]:
    return {int(part) for part in value.split(",") if part.strip()}


def _load_object(path: str | Path) -> dict[str, Any]:
    data = load_json(path)
    if not isinstance(data, dict):
        raise ConnectorError(f"{path}: expected a JSON object")
    return data


def _headlines(args: argparse.Namespace) -> None:
    source = Path(args.headlines).resolve()
    beats = _load_object(source).get("beats", [])
    style = _load_object(args.style)
    try:
        result = headlines.render_all(style, beats, args.out, base_dir=source.parent, only=args.only)
    except KeyError as error:  # the beats are read with .get(), the style is not
        raise ConnectorError(f"{args.style} has no {error}") from error
    print(json.dumps(result, indent=2))


def _story(args: argparse.Namespace) -> None:
    story.build_story(Path(args.folder), Path(args.layout), args.ids, posts_folder=args.posts_folder)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="photocraft-connector", description="Build layered graphics with PhotoCraft.")
    commands = parser.add_subparsers(required=True, metavar="command")

    command = commands.add_parser("headlines", help="render the headline panel of a video: base.png and beat_NN.png")
    command.add_argument("headlines", help="project headlines.json; its image paths are relative to its folder")
    command.add_argument("--style", required=True, help="style.json")
    command.add_argument("--out", required=True, help="folder for base.png and beat_NN.png")
    command.add_argument("--only", type=_numbers, help="comma-separated 1-based beat numbers")
    command.set_defaults(handler=_headlines)

    command = commands.add_parser("story", help="build the frames of a story: PSD, PNG and the JPEG to post")
    command.add_argument("folder", help="story folder with story.json and its pictures art/<id>-<slug>.png")
    command.add_argument("--layout", required=True, help="the brand's layout.json")
    command.add_argument("--posts-folder", help="folder name for the JPEGs (default: posts_folder of the layout)")
    command.add_argument("ids", nargs="*", help="frame ids, e.g. 05 07 (default: all)")
    command.set_defaults(handler=_story)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    AppLogger.configure(Settings().log_level)
    try:
        args.handler(args)
    except (ConnectorError, OSError) as error:
        AppLogger.error(str(error))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
