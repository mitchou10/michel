import aiohttp
import asyncio
import logging
from typing import Optional
from mautrix.client import Client

from mautrix.types import EventType, MessageEvent, TextMessageEventContent, RoomID, PaginationDirection, FilterID
from mautrix.util.logging import TraceLogger

logger = logging.getLogger(__name__)

class TchapMautrixClient:
    def __init__(self, homeserver: str, user: str, password: str, room_id: str):
        self.homeserver = homeserver.rstrip("/")
        self.user = user
        self.password = password
        self.room_id = room_id
        self.client: Optional[Client] = None
        self._running = False
        self._sync_task: Optional[asyncio.Task] = None
        self.message_callback = None

    async def start(self):
        logger.info("🚀 Initialisation du client Tchap avec mautrix-python")
        try:
            self.client = Client(
                mxid=self.user,
                base_url=self.homeserver,
                log=TraceLogger("mautrix.client").getChild("tchap")
            )
            
            await self.client.login(password=self.password, login_type="m.login.password")
            logger.info(f"✅ Authentifié avec succès: {self.user}")
            
            # Configurer les handlers d'événements
            @self.client.on(EventType.ROOM_MESSAGE)
            async def message_handler(event):
                await self._handle_message(event)
                # print(f"Nouveau message de {event.sender}: {event.content.body}")
                # # Appeler votre callback personnalisé si défini
                # if self.message_callback:
                #     await self.message_callback(event)

            # Démarrer la synchronisation dans une tâche séparée
            self._sync_task = asyncio.create_task(self._run_sync())
            self._running = True
            logger.info("✅ Client Tchap démarré avec succès")
            
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'initialisation: {e}")
            if self.client:
                await self.client.stop()
            raise

    async def _run_sync(self):
        """Exécute la synchronisation dans une tâche séparée"""
        try:
            # Créer un filtre simple pour la synchronisation
            # filter_data = {
            #     "room": {
            #         "timeline": {
            #             "types": ["m.room.message"]
            #         }
            #     }
            # }

            # Structure de filtre correcte pour Matrix
            # filter_data = {
            #     "room": {
            #         "timeline": {
            #             "types": ["m.room.message"],
            #             "limit": 10  # Optionnel : limite le nombre d'événements
            #         }
            #     }
            # }

            # Ou utilisez un filtre plus simple
            # filter_data = {
            #     "limit": 10,
            #     "event_format": "client",
            #     "event_fields": ["type", "content", "sender"],
            #     "room": {
            #         "timeline": {
            #             "types": ["m.room.message"]
            #         }
            #     }
            # }
            
            filter_data = {
                "room": {
                    "rooms": [self.room_id],
                    "timeline": {
                        "types": ["m.room.message"],
                        "limit": 50
                    },
                    "state": {
                        "types": []  # Pas d'événements d'état
                    },
                    "ephemeral": {
                        "types": []  # Pas d'événements éphémères
                    }
                },
                "presence": {
                    "types": []  # Pas d'événements de présence
                }
            }

            filter_id = await self.client.create_filter(filter_data)
            logger.info(f"✅ Filtre créé: {filter_id}")

            await self.client.start(filter_data=filter_id)
            logger.info("🔄 Synchronisation Matrix démarrée avec filtre")

        except Exception as e:
            logger.error(f"❌ Erreur dans la synchronisation: {e}")
            self._running = False

    def set_message_callback(self, callback):
        """Définit un callback personnalisé pour les messages"""
        self.message_callback = callback
       
    async def _handle_message(self, event: MessageEvent):
        """Gestionnaire des messages reçus"""
        if event.sender == self.user:
            return
        
        if isinstance(event.content, TextMessageEventContent):
            sender = event.sender
            message = event.content.body
            logger.info(f"💬 Message reçu de {sender}: {message}")
            if self.message_callback:
                try:
                    await self.message_callback(sender, message)
                except Exception as e:
                    logger.error(f"❌ Erreur dans le callback: {e}")

    def set_message_callback(self, callback):
        """Définit la fonction callback pour traiter les messages"""
        self.message_callback = callback

    async def _handle_sync_error(self, error):
        """Gestionnaire d'erreurs de synchronisation"""
        logger.error(f"❌ Erreur de synchronisation: {error}")
        await asyncio.sleep(5)

    async def send_message(self, message: str):
        """Envoie un message dans la room"""
        if not self.client:
            raise RuntimeError("Client non initialisé")
        try:
            await self.client.send_text(self.room_id, message)
            logger.info(f"📤 Message envoyé: {message}")
        except Exception as e:
            logger.error(f"❌ Erreur envoi message: {e}")
            raise

    async def stop(self):
        """Arrête le client"""
        logger.info("🛑 Arrêt du client Tchap")
        self._running = False
        if self._sync_task and not self._sync_task.done():
            self._sync_task.cancel()
            try:
                await self._sync_task
            except asyncio.CancelledError:
                logger.info("Synchronisation annulée")
        if self.client:
            await self.client.stop()
        logger.info("✅ Client Tchap arrêté")
