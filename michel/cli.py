import argparse
import os
import sys

from michel import __version__
from michel.demo import EVENTS
from michel.notify import notify
from michel.render import detail, listing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="michel")
    parser.add_argument("--version", action="version", version=f"Michel {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("history", help="liste des événements")
    commands.add_parser("show", help="détail d'un événement").add_argument(
        "id", type=int
    )
    commands.add_parser("notify", help="envoie la notification").add_argument(
        "id", type=int
    )
    args = parser.parse_args(argv)

    color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    print("(démo : événements fictifs)\n")
    if args.command == "history":
        print(listing(EVENTS, color))
        return 0

    event = next((e for e in EVENTS if e.id == args.id), None)
    if event is None:
        print(f"Aucun événement #{args.id}.", file=sys.stderr)
        return 1
    if args.command == "show":
        print(detail(event, color))
    elif not notify(event):
        print("Pas de notification (élément légitime ou notify-send indisponible).")
    return 0
