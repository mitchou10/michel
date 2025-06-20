import asyncio
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI

from src.bot.mattermost.client import MattermostBot

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

load_dotenv()

app = FastAPI(title="Mattermost Bot")

bot_instance = None


async def main():
    global bot_instance
    bot_instance = MattermostBot(url=os.getenv("MM_URL"), token=os.getenv("MM_TOKEN"))
    try:
        await bot_instance.start()
    except KeyboardInterrupt:
        await bot_instance.stop()


@app.on_event("startup")
async def startup_event():
    asyncio.create_task(main())
