"""Command-line entry point. Subcommands (analyze, separate, purge, rescore) land in Phase 2+."""

import argparse

from swaramath import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="swaramath", description=__doc__)
    parser.add_argument("--version", action="version", version=f"swaramath {__version__}")
    parser.parse_args(argv)
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
