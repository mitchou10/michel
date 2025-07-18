import logging
from pathlib import Path
from typing import Any, List, Optional

from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to

# Le parseur de commandes haut‑niveau (défini précédemment)
from commands.registry.abrege import AbregeCommand

logger = logging.getLogger(__name__)


class AbregePlugin(Plugin):
    """Plugin Mattermost pour la commande `/abrege`.

    Route n'importe quelle ligne qui commence par `/abrege` vers
    :class:`AbregeCommand`, puis renvoie la réponse retournée au même
    utilisateur. Le parsing fin (sous‑commandes, options…) est entièrement
    délégué à ``AbregeCommand``.
    """

    #: Regex : capture tout ce qui suit « /abrege » (y compris rien).
    _REGEX = r"^/abrege(?:\s+(.*))?$"

    def __init__(self) -> None:
        super().__init__()
        # Le séparateur attendu par BaseCommand est « / ».
        self.command = AbregeCommand(separator="/")

    # ------------------------------------------------------------------
    # Écoute uniquement les DM (direct_only=True) – on peut enlever cet
    # argument si on veut aussi gérer les canaux publics.
    # ------------------------------------------------------------------
    @listen_to(_REGEX, direct_only=True)
    async def handle_abrege(self, message: Message, tail: Optional[str] = None):
        """Callback exécuté lorsqu'un message matche ``_REGEX``.

        Parameters
        ----------
        message : Message
            L'objet message reçu par *mmpy_bot*.
        tail : str | None
            Tout le texte après ``/abrege`` capturé par la regex.
        """

        # Reconstitue la ligne complète – AbregeCommand attend toujours que le
        # *premier* token soit « /abrege ».
        user_id = message.user_id
        
        if message.file_ids:
            tail = f"document --files {message.file_ids} {tail if tail else ""}"
            tail = tail.strip()
            
        raw_cmd = f"/abrege {tail.strip()}" if tail else "/abrege"
        logger.debug("AbregePlugin  commande brute : %s", raw_cmd)
        print(message.file_ids)
        cmd_plugin = """
        /abrege 
        """
        if raw_cmd == "/abrege":
            self.driver.reply_to(message, response=cmd_plugin)
            return 
        
        raw_cmd = f"{raw_cmd} --user-id {user_id}"
        print(tail)
        print(raw_cmd)
        print(79*"*")
        try:
            response: Any = self.command(raw_cmd)
            
        except Exception as exc:  # noqa: BLE001 – on journalise tout
            logger.exception("Erreur pendant l'exécution d'AbregeCommand")
            response = f"❌ Erreur : {exc}"

        # ------------------------------------------------------------------
        # Envoi de la réponse. *mmpy_bot* propose `reply` (thread) et `respond`
        # (canal ou DM). Ici, on répond directement dans la discussion.
        # ------------------------------------------------------------------
        if isinstance(response, str):
            self.driver.reply_to(message, response)
        elif isinstance(response, (list, tuple)):
            # Cas où AbregeCommand renverrait plusieurs chaînes (future‑proof).
            self.driver.reply_to(message,"\n".join(map(str, response)))
        else:
            # Fallback générique : cast → str
            self.driver.reply_to(message, str(response))
        return True