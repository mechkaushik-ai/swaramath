"""swaramath command line: analyze, rescore (tonic override), export, serve and purge."""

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

    e = sub.add_parser("export", help="write a cached report as JSON or CSV")
    e.add_argument("song_id")
    e.add_argument("--format", choices=["json", "csv"], default="json")
    e.add_argument("-o", "--output", type=Path)
    e.add_argument("--cache-dir", type=Path)

    s = sub.add_parser("serve", help="run the local API on 127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--host", default="127.0.0.1", help="0.0.0.0 only inside Docker")
    s.add_argument("--cache-dir", type=Path)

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
    if args.command == "serve":
        import uvicorn

        from swaramath.api.app import create_app

        uvicorn.run(create_app(cache), host=args.host, port=args.port)
        return 0
    if args.command == "export":
        from swaramath.storage import exporters

        path = cache / args.song_id / "analysis.json"
        if args.song_id.startswith(".") or "/" in args.song_id or not path.exists():
            parser.error(f"no cached analysis for {args.song_id!r}")
        report = json.loads(path.read_text())
        text = exporters.to_csv(report) if args.format == "csv" else exporters.to_json(report)
        if args.output:
            args.output.write_text(text)
        else:
            print(text)
        return 0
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
        _mirror(report, cache)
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


def _mirror(report: dict, cache: Path) -> None:
    """Upsert into cache/swaramath.duckdb when the storage extra is installed."""
    from importlib.util import find_spec

    if find_spec("duckdb") is None:
        return
    from swaramath.storage.duckdb_store import Store

    cache.mkdir(parents=True, exist_ok=True)
    Store(cache / "swaramath.duckdb").upsert(report)


if __name__ == "__main__":
    raise SystemExit(main())
