import os

from mmpy_bot import Bot, Settings

from services.bots.mattermost.registry.plugin import PLUGINS

MATTERMOST_TOKEN = os.environ["MATTERMOST_TOKEN"]
MATTERMOST_URL = os.environ["MATTERMOST_URL"]


bot = Bot(
    settings=Settings(
        MATTERMOST_URL=MATTERMOST_URL,
        BOT_TOKEN=MATTERMOST_TOKEN,
        BOT_TEAM="SDID",
        SSL_VERIFY=True,
    ),
    plugins=PLUGINS,
)

if __name__ == "__main__":
    bot.run()
