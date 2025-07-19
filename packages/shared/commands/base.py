import argparse
import shlex
from abc import ABC, abstractmethod
from typing import Any


class BaseCommand(ABC):
    """
    Slash-commande générique.
    Les sous-classes configurent self.parser puis surchargent handle().
    """

    def __init__(self, command_name: str, separator: str = "/") -> None:
        self.separator = separator
        self.name = command_name
        self.prog = f"{self.separator}{command_name}"

        self.parser = argparse.ArgumentParser(
            prog=self.prog,
            add_help=True,
            allow_abbrev=False,  # pas d’abréviations ambiguës
        )

    # Le « point d’entrée » public
    def __call__(self, raw: str) -> Any:
        tokens = shlex.split(raw)  # découpe sûre (shell-like)
        if not tokens or tokens[0] != self.prog:
            raise ValueError(f"Not for me: {raw!r}")
        try:
            ns = self.parser.parse_args(tokens[1:])
        except SystemExit:
            # argparse lève SystemExit sur erreur ou --help => on remonte une
            # exception propre, pour que le routeur affiche le message.
            return self.parser.format_help()
        params = {}
        for k, v in vars(ns).items():
            params[k] = v

        return self.handle(params)

    @abstractmethod
    def handle(self, params: dict): ...
