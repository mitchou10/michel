import os
from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to
from src.tools.date import datetime_tool
from src.tools.wiki import wikipedia_tool
from langchain.chat_models.openai import ChatOpenAI
from langchain.agents import initialize_agent

import openai 
from dotenv import load_dotenv
load_dotenv()

OPENAI_API_KEY= os.environ['OPENAI_API_KEY']
OPENAI_API_BASE = os.environ['OPENAI_API_BASE']
MATTERMOST_TOKEN = os.environ['MATTERMOST_TOKEN']
MATTERMOST_URL= os.environ['MATTERMOST_URL']
OPENAI_MODEL = os.environ['OPENAI_MODEL']

client = openai.OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)
llm = ChatOpenAI(temperature=0, api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_MODEL)

agent = initialize_agent(
    tools=[datetime_tool, wikipedia_tool],
    llm=llm,
    agent="zero-shot-react-description",
    verbose=True
)

slashs_commands = ['/kevin', "/resumer"]

system_prompt = """Tu es Sacados, un agent français au service du MI (Ministère de l'Intérieur).

* Tu réponds uniquement si une demande claire ou une commande est détectée.
* Si l'utilisateur écrit "/kevin" ou "/resumer", tu dis que c’est en cours de développement.
* Si c’est une commande inconnue, tu dis qu’elle n’est pas encore dispo et peut être suggérée.
* Sinon, tu ne réponds pas.
* Tu termines toujours par mentionner tes sources.
"""
# TODO: use langgraph instead of langchain 


ALLOWED_CHANNELS = ["sacados"]

class MentionBotPlugin(Plugin):
    def __init__(self):
        super().__init__()
        self.history = [] 
    @listen_to(".*", allowed_channels=ALLOWED_CHANNELS,needs_mention=True, silence_fail_msg=True)  
    async def listen_everything(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        user = message.sender_name
        text = message.text
        self.history.append({"user": user, "text": text})

        if len(self.history) > 50:
            self.history.pop(0)
        res = await agent.ainvoke(text)  
        
        return self.driver.create_post(
            channel_id=message.channel_id, 
            message=res.get('output'), 
            
        )
        
        
class DirectChatPlugin(Plugin):
    def __init__(self):
        super().__init__()
        self.history = [] 

    @listen_to(".*", direct_only=True)
    async def on_direct_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return 
        user = message.sender_name
        text = message.text
        self.history.append({"user": user, "text": text})

        if len(self.history) > 50:
            self.history.pop(0)
        res = await agent.ainvoke(text)
    
        self.driver.create_post(message.channel_id, res.get('output'))