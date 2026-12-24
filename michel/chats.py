"""Conversations de la barre, une par fichier. Les secrets reconnus y sont masqués."""

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

from michel.llm import Reply
from michel.redact import MASK, looks_like_password, redact

ME, MICHEL = "moi", "michel"


@dataclass
class Chat:
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    updated: float = 0.0
    lines: list[list[str]] = field(default_factory=list)  # qui, titre, texte
    # Ce que l'IA doit retrouver pour poursuivre : dernière question, commande
    # proposée mais pas lancée, et messages échangés, sans le prompt.
    question: str = ""
    command: str = ""
    memory: list[dict] = field(default_factory=list)

    @property
    def title(self) -> str:
        """La première chose demandée. Vide tant que rien ne l'a été."""
        mine = (text for who, _, text in self.lines if who == ME)
        return " ".join(next(mine, "").split())[:80]

    def add(self, who: str, title: str, text: str) -> None:
        hidden = who == ME and looks_like_password(text)
        self.lines.append([who, title, MASK if hidden else redact(text)])

    def remember(self, reply: Reply) -> None:
        self.question, self.command = reply.question, reply.command
        self.memory = list(reply.messages[1:])

    @property
    def reply(self) -> Reply | None:
        """Dernière réponse de l'IA, à donner à `Brain.chat` pour poursuivre."""
        if not self.memory:
            return None
        messages = ({"role": "system", "content": ""}, *self.memory)
        return Reply(self.question, "", self.command, messages)


def _read(path: Path) -> Chat | None:
    try:
        data = json.loads(path.read_text())
        chat = Chat(
            path.stem,
            float(data["updated"]),
            [[str(who), str(title), str(text)] for who, title, text in data["lines"]],
            str(data["question"]),
            str(data["command"]),
            [
                {"role": str(m["role"]), "content": str(m["content"])}
                for m in data["memory"]
            ],
        )
    except (OSError, ValueError, LookupError, TypeError):
        return None  # fichier abîmé : les autres restent lisibles
    return chat if chat.title else None


class Chats:
    def __init__(self, folder: Path):
        self.folder = folder

    def all(self) -> list[Chat]:
        """Les plus récentes d'abord."""
        found = (_read(path) for path in self.folder.glob("*.json"))
        return sorted((c for c in found if c), key=lambda c: -c.updated)

    def save(self, chat: Chat) -> None:
        if not chat.title:
            return
        chat.updated = time.time()
        self.folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        path = self.folder / f"{chat.id}.json"
        temporary = path.with_suffix(".tmp")
        temporary.touch(mode=0o600)
        temporary.write_text(json.dumps(asdict(chat), ensure_ascii=False))
        temporary.replace(path)

    def delete(self, chat: Chat) -> None:
        (self.folder / f"{chat.id}.json").unlink(missing_ok=True)

    def clear(self) -> None:
        for path in self.folder.glob("*.json"):
            path.unlink(missing_ok=True)
