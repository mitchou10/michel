from langchain_openai.chat_models import ChatOpenAI
from services.bots.mattermost.config import (
    OPENAI_API_BASE,
    OPENAI_API_KEY,
    OPENAI_MODEL,
)
from services.bots.mattermost.plugins.mention import ChatBotPlugin, DirectMessagePlugin
from services.bots.mattermost.plugins.grist import GristBotPlugin
from services.bots.mattermost.plugins.schedule import LLMNewsLetterBotPlugin
from services.bots.mattermost.plugins.abrege import AbregePlugin
from services.bots.mattermost.config import NEWSLETTER_CHANNEL_ID


llm = ChatOpenAI(
    temperature=0, api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_MODEL
)

PLUGINS = [
    GristBotPlugin(),
    AbregePlugin(),
    ChatBotPlugin(),
    DirectMessagePlugin(),
    LLMNewsLetterBotPlugin(channel_id=NEWSLETTER_CHANNEL_ID, schedule_at="09:00"),
]
