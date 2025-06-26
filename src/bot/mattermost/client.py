import io
import json
import logging
from typing import Optional

import aiohttp
import asyncio

from ..grist.client import GristClient
from ..matomo import MatomoClient
from .grist_handler import GristHandler

logger = logging.getLogger(__name__)


class MattermostBot:
    def __init__(self, url: str, token: str):
        self.url = url.rstrip("/")
        self.token = token
        self.headers = {"Authorization": f"Bearer {token}"}
        self.session = None
        self.websocket = None
        self.bot_user_id = None
        self._running = False
        self.command_id = None
        self._listen_task = None

        try:
            self.matomo_client = MatomoClient.from_env()
            logger.info("Client Matomo initialisé avec succès")
        except ValueError as e:
            self.matomo_client = None
            logger.warning(f"Impossible d'initialiser le client Matomo: {e}")

        try:
            grist_client = GristClient.from_env()
            self.grist_handler = GristHandler(grist_client)
            logger.info("Client Grist initialisé avec succès")
        except ValueError as e:
            self.grist_handler = GristHandler(None)
            logger.warning(f"Impossible d'initialiser le client Grist: {e}")

    async def start(self):
        self.session = aiohttp.ClientSession()
        await self._get_bot_info()
        await self._setup_websocket()

        self._listen_task = asyncio.create_task(self._listen_websocket())

    async def _setup_websocket(self):
        ws_url = self.url.replace("http", "ws") + "/api/v4/websocket"
        self.websocket = await self.session.ws_connect(
            ws_url, headers=self.headers, heartbeat=30
        )
        logger.info("🔗 WebSocket connecté")
        self._running = True

    async def _listen_websocket(self):
        """Écoute les messages WebSocket en boucle"""
        try:
            async for msg in self.websocket:
                if not self._running:
                    break

                if msg.type == aiohttp.WSMsgType.TEXT:
                    data = json.loads(msg.data)
                    await self._handle_websocket_message(data)
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"Erreur WebSocket: {self.websocket.exception()}")
                    break
        except Exception as e:
            logger.error(f"Erreur dans l'écoute WebSocket: {e}")

    async def send_message(self, channel_id: str, message: str) -> Optional[dict]:
        payload = {"channel_id": channel_id, "message": message}

        async with self.session.post(
            f"{self.url}/api/v4/posts", json=payload, headers=self.headers
        ) as response:
            if response.status == 201:
                data = await response.json()
                logger.info(f"✅ Message envoyé, ID: {data.get('id')}")
                return data
            else:
                error_text = await response.text()
                logger.error(f"❌ Erreur REST: {response.status} - {error_text}")
                return None

    async def _get_bot_info(self):
        async with self.session.get(
            f"{self.url}/api/v4/users/me", headers=self.headers
        ) as response:
            if response.status == 200:
                return await response.json()
            else:
                logger.error(
                    f"Erreur lors de la récupération user info: {response.status}"
                )
                return None

    # async def _setup_websocket(self):
    #     ws_url = self.url.replace("http", "ws") + "/api/v4/websocket"

    #     self.websocket = await self.session.ws_connect(
    #         ws_url, headers=self.headers, heartbeat=30
    #     )

    #     logger.info("🔗 WebSocket connecté")
    #     self._running = True

    #     async for msg in self.websocket:
    #         if not self._running:
    #             break

    #         if msg.type == aiohttp.WSMsgType.TEXT:
    #             data = json.loads(msg.data)
    #             await self._handle_websocket_message(data)
    #         elif msg.type == aiohttp.WSMsgType.ERROR:
    #             logger.error(f"Erreur WebSocket: {self.websocket.exception()}")
    #             break

    async def _handle_websocket_message(self, data: dict):
        if data.get("event") == "posted":
            msg_data = data.get("data", {})

            if "post" in msg_data:
                post = json.loads(msg_data["post"])

                # Ignore ses propres messages
                if post.get("user_id") == self.bot_user_id:
                    return

                message = post.get("message", "")
                channel_id = post.get("channel_id")

                logger.info(f"💬 Reçu: {message}")
                await self._route_command(channel_id, message)

    async def _route_command(self, channel_id: str, message: str):
        """Route les commandes vers les handlers appropriés"""
        # Grist commands
        if message.strip() == "/grist":
            await self.grist_handler.handle_help(self, channel_id)
        if message.strip() == "/grist tables":
            await self.grist_handler.handle_tables(self, channel_id)
        if message.startswith("/grist records "):
            args = message.split()
            if len(args) >= 3:
                table_id = args[2]
                limit = int(args[3]) if len(args) > 3 and args[3].isdigit() else 10
                await self.grist_handler.handle_records(
                    self, channel_id, table_id, limit
                )
            else:
                await self.send_message(
                    channel_id, "❌ Usage: `/grist records <table_id> [limit]`"
                )
            return
        # Matomo commands
        if message.strip() == "/matomo":
            if self.matomo_client:
                sites = await self.matomo_client.get_sites(self.session)
                response_text = self.matomo_client.format_sites_message(sites)
            else:
                response_text = "❌ Service Matomo non configuré."
            await self.send_message(channel_id, response_text)
            return
        if message.startswith("/matomo "):
            if self.matomo_client:
                try:
                    args = message.split()
                    site_id = args[1]
                    period = "today"
                    if len(args) > 2 and args[2] in ("week", "month"):
                        period = args[2]

                    logger.info(f"Période demandée : {period}")

                    matomo_tmp = MatomoClient(
                        matomo_url=self.matomo_client.matomo_url,
                        site_id=site_id,
                    )
                    data = await matomo_tmp.get_stats(self.session, period)
                    site_info = await matomo_tmp.get_current_site_info(self.session)
                    site_name = site_info.get("name")
                    site_url = site_info.get("main_url")

                    if period in ("week", "month"):
                        logger.info(f"Données brutes Matomo pour {period}: {data}")
                        response_text = matomo_tmp.format_period_stats_message(
                            data, period, site_name, site_url
                        )
                    else:
                        response_text = await matomo_tmp.format_stats_message_enriched(
                            self.session, period, site_name, site_url
                        )
                except Exception as e:
                    logger.error(
                        "Erreur lors de la récupération des stats pour le site "
                        f"{site_id}: {e}"
                    )
                    response_text = "❌ Erreur lors de la récupération des stats"
            else:
                response_text = "❌ Service Matomo non configuré."
            await self.send_message(channel_id, response_text)
            return

    async def stop(self):
        self._running = False

        # Arrêter la tâche d'écoute
        if self._listen_task and not self._listen_task.done():
            self._listen_task.cancel()
            try:
                await self._listen_task
            except asyncio.CancelledError:
                logger.info("Tâche d'écoute WebSocket annulée")

        if self.websocket:
            await self.websocket.close()

        if self.session:
            await self.session.close()

        logger.info("Bot arrêté")

