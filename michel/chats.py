"""Conversations de la barre, une par fichier. Les secrets reconnus y sont masqués."""

import json
import time
import uuid
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from michel.llm import Reply
from michel.models import Spent
from michel.redact import MASK, looks_like_password, redact
from michel.usage import Total
from michel.vision import without_pictures

ME, MICHEL = "moi", "michel"


@dataclass
class Line:
    who: str
    title: str
    text: str
    when: float = 0.0  # secondes ; 0 pour les conversations d'avant l'horodatage
    spent: Spent | None = None  # pour un message de l'IA
    badges: list[list[str]] = field(default_factory=list)  # style, texte, bulle


@dataclass
class Chat:
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    updated: float = 0.0
    lines: list[Line] = field(default_factory=list)
    # Ce que l'IA doit retrouver pour poursuivre : dernière question, commande
    # (ou fichier) en attente d'accord, et messages échangés, sans le prompt.
    question: str = ""
    command: str = ""
    memory: list[dict] = field(default_factory=list)

    @property
    def title(self) -> str:
        """La première chose demandée. Vide tant que rien ne l'a été."""
        mine = (line.text for line in self.lines if line.who == ME)
        return " ".join(next(mine, "").split())[:80]

    @property
    def total(self) -> Total:
        """Ce que les messages de l'IA ont consommé dans cette conversation."""
        calls = [line.spent for line in self.lines if line.spent]
        costs = [call.cost for call in calls if call.cost is not None]
        return Total(
            requests=len(calls),
            sent=sum(call.sent for call in calls),
            received=sum(call.received for call in calls),
            unknown=sum(not call.sent + call.received for call in calls),
            priced=len(costs),
            cost=sum(costs),
        )

    def add(
        self,
        who: str,
        title: str,
        text: str,
        spent: Spent | None = None,
        badges: Iterable[Iterable[str]] = (),
    ) -> None:
        hidden = who == ME and looks_like_password(text)
        shown = MASK if hidden else redact(text)
        self.lines.append(
            Line(who, title, shown, time.time(), spent, [list(b) for b in badges])
        )

    def remember(self, reply: Reply) -> None:
        self.question, self.command = reply.question, reply.command or reply.path
        # Une image n'est jamais écrite sur le disque.
        self.memory = without_pictures(reply.messages[1:])

    @property
    def reply(self) -> Reply | None:
        """Dernière réponse de l'IA, à donner à `Brain.chat` pour poursuivre."""
        if not self.memory:
            return None
        messages = ({"role": "system", "content": ""}, *self.memory)
        return Reply(self.question, "", self.command, messages=messages)


def _spent(data) -> Spent | None:
    if not data:
        return None
    cost = data["cost"]
    return Spent(
        str(data["model"]),
        int(data["sent"]),
        int(data["received"]),
        None if cost is None else float(cost),
        float(data["seconds"]),
    )


def _line(data) -> Line:
    if isinstance(data, list):  # ancien format, sans l'heure
        who, title, text = data
        return Line(str(who), str(title), str(text))
    when = float(data["when"])
    datetime.fromtimestamp(when)  # refuse une date impossible à afficher
    return Line(
        str(data["who"]),
        str(data["title"]),
        str(data["text"]),
        when,
        _spent(data.get("spent")),
        [
            [str(x) for x in badge]
            for badge in data.get("badges", [])
            if len(badge) == 3
        ],
    )


def _read(path: Path) -> Chat | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        chat = Chat(
            path.stem,
            float(data["updated"]),
            [_line(line) for line in data["lines"]],
            str(data["question"]),
            str(data["command"]),
            [
                {"role": str(m["role"]), "content": str(m["content"])}
                for m in data["memory"]
            ],
        )
    except (OSError, ValueError, LookupError, TypeError, OverflowError):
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
        temporary.write_text(
            json.dumps(asdict(chat), ensure_ascii=False), encoding="utf-8"
        )
        temporary.replace(path)

    def delete(self, chat: Chat) -> None:
        (self.folder / f"{chat.id}.json").unlink(missing_ok=True)

    def clear(self) -> None:
        for path in self.folder.glob("*.json"):
            path.unlink(missing_ok=True)
