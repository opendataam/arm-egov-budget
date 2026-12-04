import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-egov-budget")
    parser.add_argument("command", choices=("collect", "build", "translate", "attachments", "docs", "qc"))
    parser.add_argument("--offline", action="store_true", help="Refresh the translation manifest without network requests")
    parser.add_argument("--limit", type=int, help="Maximum number of attachments to download in this run")
    parser.add_argument("--host", help="Only download attachments for this exact URL host")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")

    if args.command == "collect":
        from .collect import collect
        collect()
    elif args.command == "build":
        from .build import build
        build()
    elif args.command == "translate":
        from .translations import translate
        translate(offline=args.offline)
    elif args.command == "attachments":
        from .attachments import download_all
        download_all(limit=args.limit, host=args.host)
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "qc":
        from .build import print_qc
        print_qc()
