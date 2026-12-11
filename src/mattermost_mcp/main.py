import argparse
import logging

from mattermost_mcp.server import mcp

logger = logging.getLogger(__name__)


def main() -> None:

    parser = argparse.ArgumentParser(prog="mattermost-mcp")
    parser.add_argument(
        "--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="WARNING"
    )

    args = parser.parse_args()
    logging.getLogger().setLevel(args.log_level)

    mcp.run("stdio")
