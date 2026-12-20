"""CLI entry point for ha_pantry."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from collections.abc import Sequence

from ._version import __version__

logger = logging.getLogger(__name__)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ha_pantry",
        description="Pantry and stock manager for Home Assistant",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--host", default=None, help="Bind host (overrides HOST env var)")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides PORT env var)")
    parser.add_argument(
        "--db-path", default=None, help="SQLite DB path (overrides DB_PATH env var)"
    )
    parser.add_argument("--log-level", default=None, help="Log level (overrides LOG_LEVEL env var)")
    parser.add_argument(
        "--shopping-list-url",
        default=None,
        help="Base URL of the Shopping List add-on (overrides SHOPPING_LIST_URL env var)",
    )
    parser.add_argument(
        "--shopping-list-api-key",
        default=None,
        help="API key of the Shopping List add-on (overrides SHOPPING_LIST_API_KEY env var)",
    )

    parser.add_argument(
        "--product-lookup",
        choices=["true", "false"],
        default=None,
        help="Look up unknown barcodes in Open Food Facts (overrides PRODUCT_LOOKUP env var)",
    )

    args = parser.parse_args(argv)

    # Push CLI overrides into env before Settings is instantiated.
    if args.db_path:
        os.environ["DB_PATH"] = args.db_path
    if args.host:
        os.environ["HOST"] = args.host
    if args.port is not None:
        os.environ["PORT"] = str(args.port)
    if args.log_level:
        os.environ["LOG_LEVEL"] = args.log_level
    if args.shopping_list_url:
        os.environ["SHOPPING_LIST_URL"] = args.shopping_list_url
    if args.shopping_list_api_key:
        os.environ["SHOPPING_LIST_API_KEY"] = args.shopping_list_api_key
    if args.product_lookup:
        os.environ["PRODUCT_LOOKUP"] = args.product_lookup

    from .settings import get_settings

    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    import uvicorn

    uvicorn.run(
        "ha_pantry.app:create_app",
        factory=True,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
