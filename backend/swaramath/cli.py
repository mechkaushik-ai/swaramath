"""swaramath command line: analyze, rescore (tonic override) and purge."""

import argparse
import json
import sys
from pathlib import Path

from swaramath import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="swaramath", description=__doc__)
    parser.add_argument("--version", action="version", version=f"swaramath {__version__}")
    sub = parser.add_subparsers(dest="command")

    a = sub.add_parser("analyze", help="decode, separate stems, extract features")
    a.add_argument("audio", type=Path)
    a.add_argument("-o", "--output", type=Path, help="write the JSON report here")
    a.add_argument("--cache-dir", type=Path)
    a.add_argument("--no-separate", action="store_true", help="skip Demucs (mix only)")
    a.add_argument("--backend", choices=["auto", "audioflux", "librosa"], default="auto")
    a.add_argument("--no-cache", action="store_true", help="delete audio and stems afterwards")

    r = sub.add_parser("rescore", help="re-run the maths on a cached song (tonic override)")
    r.add_argument("song_id")
    r.add_argument("--tonic", type=float, help="Sa in Hz; omit to re-estimate")
    r.add_argument("-o", "--output", type=Path)
    r.add_argument("--cache-dir", type=Path)

    p = sub.add_parser("purge", help="delete cached audio, stems and arrays")
    p.add_argument("song_id", nargs="?")
    p.add_argument("--all", action="store_true")
    p.add_argument("--cache-dir", type=Path)

    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    from swaramath import pipeline

    cache = args.cache_dir or pipeline.DEFAULT_CACHE
    if args.command in ("analyze", "rescore"):
        if args.command == "rescore":
            report = pipeline.rescore(args.song_id, args.tonic, cache)
        else:
            report = pipeline.run(
                args.audio, cache, separate=not args.no_separate, backend=args.backend
            )
            if args.no_cache:
                pipeline.purge(cache, report["metadata"]["song_id"])
                report["artifacts"] = {}
        text = json.dumps(report, indent=2)
        if args.output:
            args.output.write_text(text)
        else:
            print(text)
        return 0

    if not args.song_id and not args.all:
        parser.error("purge needs a song_id or --all")
    removed = pipeline.purge(cache, None if args.all else args.song_id)
    print(f"removed {len(removed)} song(s)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
