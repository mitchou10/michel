import os
from mmpy_bot import Bot, Settings
from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to
from mmpy_bot.scheduler import schedule
from src.tools import search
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
        
    def on_start(self):
        # ID du canal où envoyer le message
        channel_id = " 1dp5e6mpoinstcgjus8y9ws3so"
        result = search.invoke('Latest llm')
        prompt = f"Voici la recherche internet de la recherche 'Latest llm' {result} fait moi un résumer en mentionnant la source. "
        
        completion = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                *[{"role": "user", "content": prompt}],
            ],
        )
        message = str(completion.choices[0].message.content) 

        schedule.every().day.at("09:00").do(
            lambda: self.driver.create_post(channel_id=channel_id, message=message)
        )
    @listen_to(".*", allowed_channels=ALLOWED_CHANNELS,needs_mention=True)  
    async def listen_everything(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        user = message.sender_name
        text = message.text
        self.history.append({"user": user, "text": text})

        if len(self.history) > 50:
            self.history.pop(0)
        # Génère la réponse
        # completion = client.chat.completions.create(
        #     model=OPENAI_MODEL,
        #     messages=[
        #         {"role": "system", "content": system_prompt},
        #         *[{"role": "user", "content": f"{m['user']}: {m['text']}"} for m in self.history],
        #     ],
        # )
        # res = str(completion.choices[0].message.content) 
        res = agent.invoke(text)  
        print(res)
        return self.driver.create_post(
            channel_id=message.channel_id, 
            message=res.get('output'), 
            
        )

bot = Bot(
    settings=Settings(
        MATTERMOST_URL=MATTERMOST_URL,
        BOT_TOKEN=MATTERMOST_TOKEN,
        BOT_TEAM="SDID",
        SSL_VERIFY=True,
    ),
    plugins=[MentionBotPlugin()],
)

if __name__ == "__main__":
    bot.run()
