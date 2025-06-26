import asyncio
import logging
import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import FastAPI
from src.bot.mattermost.client import MattermostBot
from src.bot.tchap.client import TchapMautrixClient

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)
load_dotenv()

bot_mm = MattermostBot(
    url=os.getenv("MM_URL"), 
    token=os.getenv("MM_TOKEN")
)

async def handle_message(sender: str, message: str):
    logger.info(f"📨 Traitement: {sender} -> {message}")

tchap = TchapMautrixClient(
    homeserver=os.getenv("TCHAP_HOMESERVER"),
    user=os.getenv("TCHAP_USER"),
    password=os.getenv("TCHAP_PASSWORD"),
    room_id=os.getenv("TCHAP_ROOM_ID"),
)

tchap.set_message_callback(handle_message)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Application startup")
    sync_task = None
    tchap_available = False

    try:
        logger.info("Démarrage bot Mattermost...")
        await bot_mm.start()
        logger.info("✅ Bot Mattermost démarré")

        logger.info("Démarrage client Tchap...")
        try:
            await tchap.start()
            tchap_available = True
            logger.info("✅ Client Tchap démarré")

            # logger.info("Démarrage synchronisation Tchap...")
            # await tchap.start_sync_loop()

            # sync_task = asyncio.create_task(tchap.start_sync_loop())
            # await tchap.send_message("Hello depuis mautrix-python!")

        except Exception as e:
            logger.error(f"⚠️ Échec du démarrage Tchap (continuant sans): {e}")
            tchap_available = False

        logger.info("✅ Startup completed")
        
        yield

    except Exception as e:
        logger.error(f"❌ Erreur lors du startup: {e}")
        raise
    finally:
        logger.info("🛑 Application shutdown")
        # Annulez la tâche de sync si elle existe
        if sync_task and not sync_task.done():
            sync_task.cancel()
            try:
                await sync_task
            except asyncio.CancelledError:
                logger.info("Tâche de synchronisation annulée")
        
        await bot_mm.stop()
        if tchap_available:
            await tchap.stop()        
        
        logger.info("✅ Shutdown completed")

app = FastAPI(title="Michat Bots", lifespan=lifespan)
