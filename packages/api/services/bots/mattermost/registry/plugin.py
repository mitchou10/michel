from langchain_openai.chat_models import ChatOpenAI

from services.bots.mattermost.config import (
    ACTIVE_PLUGINS,
    NEWSLETTER_CHANNEL_ID,
    OPENAI_API_BASE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from services.bots.mattermost.plugins.abrege import AbregePlugin
from services.bots.mattermost.plugins.grist import GristBotPlugin
from services.bots.mattermost.plugins.matomo import MatomoPlugin
from services.bots.mattermost.plugins.mention import ChatBotPlugin, DirectMessagePlugin
from services.bots.mattermost.plugins.schedule import LLMNewsLetterBotPlugin

llm = ChatOpenAI(
    temperature=0, api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_MODEL
)

ALL_PLUGINS = {
    "GristBotPlugin": GristBotPlugin(),
    "AbregePlugin": AbregePlugin(),
    "MatomoPlugin": MatomoPlugin(),
    "ChatBotPlugin": ChatBotPlugin(),
    "DirectMessagePlugin": DirectMessagePlugin(),
    "LLMNewsLetterBotPlugin": LLMNewsLetterBotPlugin(
        channel_id=NEWSLETTER_CHANNEL_ID, schedule_at="09:00"
    ),
}

PLUGINS = [
    ALL_PLUGINS[plugin_name]
    for plugin_name in ACTIVE_PLUGINS
    if plugin_name in ALL_PLUGINS
]
