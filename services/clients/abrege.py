from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, TypedDict

import requests


class AbregeError(RuntimeError):
    """Erreur renvoyée quand l’API répond avec un code HTTP non-2xx."""


# ───────────── Types communs ─────────────
class Extras(TypedDict, total=False):
    additionalProp1: Dict[str, Any]


class Parameters(TypedDict, total=False):
    temperature: float
    language: str
    size: int
    extras: Extras
    method: Literal["map_reduce", "refine"]
    custom_prompt: Optional[str]


@dataclass
class Task:
    task_id: str
    status: str
    payload: Dict[str, Any]

    @classmethod
    def from_json(cls, data: Dict[str, Any]) -> "Task":
        return cls(
            task_id=data.get("task_id") or data.get("id") or "unknown",
            status=data.get("status", "unknown"),
            payload=data,
        )


# ───────────── Client principal ─────────────
class AbregeClient:
    def __init__(
        self,
        base_url: str ,
        timeout: int | float = 15,
        *,
        api_key: str | None = None,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.s = session or requests.Session()
        self.s.headers.update({"Accept": "application/json"})
        if api_key:
            self.s.headers.update({"Authorization": f"Bearer {api_key}"})

    # ----------  GET /health  ----------
    def health_check(self) -> Dict[str, Any]:
        r = self.s.get(f"{self.base_url}/health", timeout=self.timeout)
        if r.ok:
            return r.json()
        raise AbregeError(f"Health-check failed ({r.status_code}): {r.text}")

    # -----  POST /api/task/text-url  -----
    def create_text_from_url(
        self,
        *,
        user_id: str,
        url: str,
        parameters: Optional[Parameters] = None,
    ) -> Task:
        payload = {
            "user_id": user_id,
            "content": {"url": url},
            "parameters": parameters or {},
        }
        r = self.s.post(
            f"{self.base_url}/api/task/text-url",
            json=payload,
            timeout=self.timeout,
        )
        if r.ok:
            return Task.from_json(r.json())
        raise AbregeError(f"POST /text-url failed ({r.status_code}): {r.text}")

    # ----------  GET /api/task/{id}  ----------
    def get_task_status(self, task_id: str) -> Task:
        r = self.s.get(
            f"{self.base_url}/api/task/{task_id}", timeout=self.timeout
        )
        if r.ok:
            return Task.from_json(r.json())
        raise AbregeError(f"GET /task/{task_id} failed ({r.status_code}): {r.text}")

    # --  GET /api/task/user/{uid}?offset=&limit=  --
    def list_user_tasks(
        self,
        user_id: str,
        *,
        offset: int = 1,
        limit: int = 10,
    ) -> List[Task]:
        r = self.s.get(
            f"{self.base_url}/api/task/user/{user_id}",
            params={"offset": offset, "limit": limit},
            timeout=self.timeout,
        )
        if r.ok:
            data = r.json()
            raw_tasks = data if isinstance(data, list) else data.get("items", [])
            return [Task.from_json(t) for t in raw_tasks]
        raise AbregeError(
            f"GET /task/user/{user_id} failed ({r.status_code}): {r.text}"
        )

    # -----  NEW : POST /api/task/document  -----
    def create_document_task(
        self,
        *,
        user_id: str,
        files: List[Path],
        prompt: Optional[str] = None,
        parameters: Optional[Parameters] = None,
        extras: Optional[Extras] = None,
    ) -> Task:
        """
        Envoie un ou plusieurs fichiers pour générer un résumé.

        Args:
            user_id: identifiant utilisateur.
            files:   liste de chemins vers les fichiers (Path ou str).
            prompt:  prompt classique (champ `prompt` dans le multipart).
            parameters: JSON dict → champ `parameters` (sera dumpé en str).
            extras:  JSON dict → champ `extras` (dumpé ou vide).
        """

        endpoint = f"{self.base_url}/api/task/document"

        # Construction des champs multipart
        m_files = []
        for path in files:
            path = Path(path)
            mime = "application/octet-stream"
            if path.suffix.lower() == ".pdf":
                mime = "application/pdf"
            m_files.append(
                ("file", (path.name, path.open("rb"), mime))
            )

        data = {
            "user_id": user_id,
            "prompt": prompt or "",
            "parameters": json.dumps(parameters or {}),
            "extras": json.dumps(extras or {}),
        }

        r = self.s.post(
            endpoint,
            files=m_files,
            data=data,
            timeout=self.timeout,
        )
        if r.ok:
            return Task.from_json(r.json())
        raise AbregeError(f"POST /document failed ({r.status_code}): {r.text}")


# ───────────── Mini-démo ─────────────
if __name__ == "__main__":
    client = AbregeClient()

    # 0. Health
    print("Health:", client.health_check())

    # 1. Création d'une tâche depuis une URL
    task1 = client.create_text_from_url(
        user_id="42",
        url="http://example.com",
        parameters={"language": "French", "size": 4000},
    )
    print("Task URL :", task1)
    while task1.status not in ['failed', 'completed']:
        task1 = client.get_task_status(task_id=task1.task_id)
        print(task1)

    # 2. Envoi d'un document PDF
    pdf_path = Path("Cheat_sheetInterviewQuestion (1).pdf")
    if pdf_path.exists():
        task2 = client.create_document_task(
            user_id="mikolp",
            files=[pdf_path],
            prompt="string",
            parameters={
                "temperature": 0,
                "language": "French",
                "size": 4000,
                "method": "map_reduce",
                "custom_prompt": None,
            },
        )
        print("Task DOC :", task2)
