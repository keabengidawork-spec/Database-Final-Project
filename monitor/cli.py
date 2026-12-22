"""Command line entry point: python -m monitor.cli <command> ..."""
import argparse
import importlib

import psycopg

# Each member's module defines register(subparsers).
MODULES = ["importer", "reports_history", "reports_changes", "rule", "review"]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="monitor")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in MODULES:
        try:
            module = importlib.import_module(f"monitor.{name}")
        except ModuleNotFoundError as e:
            if e.name != f"monitor.{name}":
                raise
            continue  # not pushed yet
        module.register(sub)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except psycopg.Error as e:
        raise SystemExit(f"Database error: {e.diag.message_primary or e}")


if __name__ == "__main__":
    main()
