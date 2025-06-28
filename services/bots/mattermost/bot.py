import os
from mmpy_bot import Bot, Settings
from services.bots.mattermost.plugins.mention import MentionBotPlugin, DirectChatPlugin
from services.bots.mattermost.plugins.grist import GristBotPlugin
from services.bots.mattermost.plugins.schedule import LLMNewsLetterBotPlugin

MATTERMOST_TOKEN = os.environ["MATTERMOST_TOKEN"]
MATTERMOST_URL = os.environ["MATTERMOST_URL"]

CHANNEL_ID = "1dp5e6mpoinstcgjus8y9ws3so"  # Replace with your actual channel ID

bot = Bot(
    settings=Settings(
        MATTERMOST_URL=MATTERMOST_URL,
        BOT_TOKEN=MATTERMOST_TOKEN,
        BOT_TEAM="SDID",
        SSL_VERIFY=True,
    ),
    plugins=[
        DirectChatPlugin(),
        MentionBotPlugin(),
        GristBotPlugin(),
        LLMNewsLetterBotPlugin(channel_id=CHANNEL_ID, schedule_at="09:00"),
    ],
)

if __name__ == "__main__":
    bot.run()
