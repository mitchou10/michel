from typing import Any, Dict

from commands.base import BaseCommand


class SubCommand(BaseCommand):
    """Classe utilitaire : on n’a pas besoin de séparateur (/ déjà mangé)."""

    def __init__(self, name: str) -> None:
        super().__init__(name, separator="")  # pas de / devant


class StatusCmd(SubCommand):
    def __init__(self) -> None:
        super().__init__("status")
        self.parser.add_argument("--task-id")
        self.parser.add_argument("--user-id", required=True)
        ## Get all task and show them with some id, latest n
        ## task-id, filename, status, percentage
        ## exemple of calling the result /abrege result --task-id ...

    def handle(self, p: dict):
        tid = p.get("task_id") or "ALL"
        return f"Statut demandé → task={tid}, user={p['user_id']}"


class ResultCmd(SubCommand):
    def __init__(self) -> None:
        super().__init__("result")
        self.parser.add_argument("--task-id")
        self.parser.add_argument("--user-id", required=True)
        ## Get all task and show them with some id, need id

    def handle(self, p: dict):
        tid = p.get("task_id") or "ALL"
        return f"Resultat demandé → task={tid}, user={p['user_id']}"


class UrlCmd(SubCommand):
    def __init__(self) -> None:
        super().__init__("url")
        self.parser.add_argument("--user-id", required=True)
        self.parser.add_argument("--size", default=4000)
        self.parser.add_argument("--language", default="french")
        self.parser.add_argument("--custom_prompt", default=None)

    def handle(self, p: dict):
        url = p.get("url")
        size = p.get("size")
        language = p.get("language")
        custom_prompt = p.get("custom_prompt")

        return f"Abrege url → {url} - {size} - {language} - {custom_prompt}"


class DocumentCmd(SubCommand):
    def __init__(self) -> None:
        super().__init__("document")
        self.parser.add_argument("--user-id", required=True)
        self.parser.add_argument("--size", default=4000)
        self.parser.add_argument("--language", default="french")
        self.parser.add_argument("--custom_prompt", default=None)
        self.parser.add_argument("--files", nargs="+", required=True)

    def handle(self, p: dict):
        files = p.get("files")
        size = p.get("size")
        language = p.get("language")
        custom_prompt = p.get("custom_prompt")
        return f"Abrege document → {files} - {size} - {language} - {custom_prompt}"


class AbregeCommand(BaseCommand):
    """
    /abrege status   [--task-id TID] --user-id UID
    /abrege result   --task-id TID   --user-id UID
    /abrege url      --url URL [--size N] [--language L] [--custom_prompt TXT] --user-id UID # noqa: E501
    /abrege document --files F1 F2 … [--size N] [--language L] [--custom_prompt TXT] --user-id UID # noqa: E501
    """  # noqa: E501

    def __init__(self, separator: str = "/") -> None:
        super().__init__("abrege", separator=separator)

        self.parser.description = (
            "📄 Commande de génération de résumés (« abrégés »).\n\n"
            "Sous-commandes :\n"
            "  status     Statut d’une tâche\n"
            "  result     Récupère le résultat d’une tâche terminée\n"
            "  url        Résumé d’une page web\n"
            "  document   Résumé d’un ou plusieurs fichiers\n"
        )

        self.subs = {
            "status": StatusCmd(),
            "result": ResultCmd(),
            "url": UrlCmd(),
            "document": DocumentCmd(),
        }

        self.parser.add_argument("action", choices=self.subs.keys())
        self.parser.add_argument("--task-id", default=None, required=False)
        self.parser.add_argument("--user-id", default=None, required=False)
        self.parser.add_argument("--size", default=4000, required=False)
        self.parser.add_argument("--language", default="french", required=False)
        self.parser.add_argument("--custom_prompt", default=None, required=False)
        self.parser.add_argument("--files", nargs="+", required=False)

    # ------------------------------------------------------------------
    # Logique métier (demo)
    # ------------------------------------------------------------------
    def handle(self, p: Dict[str, Any]) -> str:
        action = p["action"]
        rest = " ".join(self._raw_tokens[2:])
        return self.subs[action](f"{action} {rest}")

    def __call__(self, raw: str):
        self._raw_tokens = raw.split()

        return super().__call__(raw)


# obj = AbregeCommand()
# print(79*"*")
# #### Status ####
# print(obj('/abrege status'))
# print(obj('/abrege status --user-id 1'))
# print(obj('/abrege status --user-id 1 --task-id 2'))
# print(79*"*")
# #####
# #### Result ####
# print(obj('/abrege result'))
# print(obj('/abrege result --user-id 1'))
# print(obj('/abrege result --user-id 1 --task-id 2'))
# #########

# #### url ####
# print(obj('/abrege url'))
# print(obj('/abrege url --user-id 1'))
# print(obj('/abrege url --user-id 1 --url http://google.com'))
# print(obj('/abrege url --user-id 1 --url http://google.com --size 200'))
# print(obj('/abrege url --user-id 1 --url http://google.com --size 200 --language french'))# noqa: E501
# print(obj('/abrege url --user-id 1 --url http://google.com --size 200 --language french --custom_prompt "sans fior"'))# noqa: E501
# #########


# #### Documents ####
# print(obj('/abrege document'))
# print(obj('/abrege document --user-id 1'))
# print(obj('/abrege document --user-id 1 --files file.pdf'))
# print(obj('/abrege document --user-id 1 --files file.pdf --size 200'))
# print(obj('/abrege document --user-id 1 --files file.pdf --size 200 --language french'))# noqa: E501
# print(obj('/abrege document --user-id 1 --files file.pdf --size 200 --language french --custom_prompt "sans fior"')) # noqa: E501
# #########


# print(79*"*")
# print(obj('/abrege document --files 1 --user-id 1'))
# print(79*"*")
