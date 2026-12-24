"""Ce qui dépend du système : une classe par système, derrière la même interface.

Le reste de Michel passe par `system()`. Ce qu'un système ne sait pas encore faire est
annoncé clairement, et ne donne jamais un meilleur score.
"""

import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from michel.platforms.base import System

_system: "System | None" = None


def choose(platform: str) -> "System":
    # Importé ici : le code d'un système ne se charge pas toujours sur un autre.
    if platform == "linux":
        from michel.platforms.linux import Linux

        return Linux()
    if platform == "darwin":
        from michel.platforms.macos import MacOS

        return MacOS()
    if platform == "win32":
        from michel.platforms.windows import Windows

        return Windows()
    from michel.platforms.base import System

    return System()


def system() -> "System":
    global _system
    if _system is None:
        _system = choose(sys.platform)
    return _system
