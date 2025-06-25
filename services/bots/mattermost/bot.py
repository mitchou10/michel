import os
from mmpy_bot import Bot, Settings
from services.bots.mattermost.plugins.mention import MentionBotPlugin
from services.bots.mattermost.plugins.grist import GristBotPlugin

MATTERMOST_TOKEN = os.environ['MATTERMOST_TOKEN']
MATTERMOST_URL= os.environ['MATTERMOST_URL']

bot = Bot(
    settings=Settings(
        MATTERMOST_URL=MATTERMOST_URL,
        BOT_TOKEN=MATTERMOST_TOKEN,
        BOT_TEAM="SDID",
        SSL_VERIFY=True,
    ),
    plugins=[MentionBotPlugin(), GristBotPlugin()],
)

if __name__ == "__main__":
    bot.run()
