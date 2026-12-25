"""Ajoute ou retire Michel de la session, selon le système."""

import sys

from michel.platforms import system


def main(argv: list[str]) -> int:
    part = system().launcher if "--launcher" in argv else system().startup
    if warning := system().warning:
        print(warning, file=sys.stderr)
    if part is None:
        print(system().missing, file=sys.stderr)
        return 1
    if "--launcher" in argv:
        part.remove() if "--remove" in argv else part.add()
    elif "--remove" in argv:
        part.uninstall()
    else:
        part.install()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
