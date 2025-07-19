import logging
from typing import Any, Optional

from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to

from services.commands.registry.matomo import MatomoCommand

logger = logging.getLogger(__name__)


class MatomoPlugin(Plugin):
    """Plugin Mattermost pour la commande `/matomo`."""

    # FIXME
    # _REGEX = r"^/matomo(?:\s+(.*))?$"
    _REGEX = r"^/matomo(?:\s+(.*))?$"

    def __init__(self) -> None:
        super().__init__()
        self.command = MatomoCommand(separator="/")

    # Décorateur pour les messages directs (DM)
    # @listen_to(_REGEX, direct_only=True)

    # Décorateur pour les mentions dans les canaux publics/privés
    @listen_to(_REGEX, needs_mention=True)
    async def handle_matomo(self, message: Message, tail: Optional[str] = None):
        """Callback exécuté lorsqu'un message matche `/matomo`."""

        raw_cmd = f"/matomo {tail.strip()}" if tail else "/matomo"
        logger.debug("MatomoPlugin: command received: %s", raw_cmd)

        try:
            response = self.command(raw_cmd)
            if response:
                self.driver.reply_to(message, response)
        except Exception as exc:
            logger.exception("Erreur pendant l'exécution de MatomoCommand")
            response = f"❌ Erreur inattendue : {exc}"
            self.driver.reply_to(message, response)
        return True
