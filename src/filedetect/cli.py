# SPDX-FileCopyrightText: 2025-present Marceau <git@marceau-h.fr>
#
# SPDX-License-Identifier: AGPL-3.0-or-later
from argparse import ArgumentParser, Namespace

from .FileDetect import FileDetect


def run(args: Namespace) -> FileDetect:
    return FileDetect.find(
        path=args.path,
        format=args.format,
        deep=args.deep,
        only_stems=args.only_stems,
        suffixes=args.suffixes,
    )


def parse_args() -> Namespace:
    from .Formats import Formats
    from .__about__ import __version__

    formats_help = "Available file types:\n" + "\n".join(
        f"- {fmt.name}: {', '.join(sorted(fmt.value))}" for fmt in Formats
    )

    parser = ArgumentParser(description="Find files in a directory.")
    parser.add_argument(
        "path",
        type=str,
        help="Path to the directory to search in.",
    )
    filter_group = parser.add_mutually_exclusive_group()
    filter_group.add_argument(
        "--format",
        type=str.lower,
        default=None,
        help="Format to search for.",
        choices=[f.name for f in Formats],
    )
    filter_group.add_argument(
        "--suffixes",
        type=str,
        default=None,
        help="Comma-separated file suffixes to search for (e.g., .mp4,.jpg).",
    )
    parser.add_argument(
        "--deep",
        type=int,
        default=-1,
        help="Depth of the search (0 for root only, -1 for infinite depth).",
    )
    parser.add_argument(
        "--only-stems",
        type=str,
        default=None,
        help="Comma-separated stem filters.",
    )
    parser.add_argument(
        "--list-formats",
        action="version",
        version=formats_help,
        help="List all available formats and exit.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Show the version number and exit.",
    )

    args = parser.parse_args()

    if args.suffixes:
        args.suffixes = {a.strip() for a in args.suffixes.split(",") if a.strip()}
    else:
        args.suffixes = None

    if args.only_stems:
        args.only_stems = {a.strip() for a in args.only_stems.split(",") if a.strip()}
    else:
        args.only_stems = None

    return args


def main() -> None:
    args = parse_args()
    finder = run(args)
    files = "\n".join(str(file) for file in finder)
    print(
        f"""\
Found {len(finder)} files matching the criteria in {args.path}:
File type: {args.format}
Suffixes: {sorted(args.suffixes) if args.suffixes else None}
Deepness: {args.deep}
Only stems: {sorted(args.only_stems) if args.only_stems else None}
Files:
{files}"""
    )


if __name__ == "__main__":
    main()
