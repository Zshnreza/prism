"""``prism`` command-line entrypoint.

A thin wrapper around uvicorn so operators can ``prism serve`` without memorising
the module path, plus a ``prism version`` for quick diagnostics.
"""

from __future__ import annotations

import argparse
import sys

from prism import __version__
from prism.config import get_settings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prism", description="Prism LLM gateway")
    sub = parser.add_subparsers(dest="command")

    serve = sub.add_parser("serve", help="Run the gateway HTTP server")
    serve.add_argument("--host", default=None)
    serve.add_argument("--port", type=int, default=None)
    serve.add_argument("--reload", action="store_true", help="Auto-reload (dev only)")

    sub.add_parser("version", help="Print version and exit")

    args = parser.parse_args(argv)

    if args.command == "version":
        print(f"prism {__version__}")
        return 0

    if args.command == "serve" or args.command is None:
        import uvicorn

        settings = get_settings()
        uvicorn.run(
            "prism.main:app",
            host=args.host or settings.host if args.command else settings.host,
            port=(args.port or settings.port) if args.command else settings.port,
            reload=getattr(args, "reload", False),
            log_config=None,  # we configure logging ourselves
        )
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
