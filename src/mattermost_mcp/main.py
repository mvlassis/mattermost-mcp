import argparse
import logging

from mattermost_mcp.server import mcp

logger = logging.getLogger(__name__)


def main() -> None:

    parser = argparse.ArgumentParser(prog="mattermost-mcp")
    parser.add_argument(
        "--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="WARNING"
    )
    parser.add_argument("--log-file", default=None)

    args = parser.parse_args()
    logging.basicConfig(level=args.log_level, filename=args.log_file, force=True)

    mcp.run("stdio")
