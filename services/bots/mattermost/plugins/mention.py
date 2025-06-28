import os
from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to
from src.tools.date import datetime_tool
from src.tools.wiki import wikipedia_tool
from src.tools.search import arxiv_tool
from langchain_openai.chat_models import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage
from src.agents.react import react_agent_creator
from mattermostautodriver.endpoints.posts import Posts

import openai

OPENAI_API_KEY= os.environ['OPENAI_API_KEY']
OPENAI_API_BASE = os.environ['OPENAI_API_BASE']
MATTERMOST_TOKEN = os.environ['MATTERMOST_TOKEN']
MATTERMOST_URL= os.environ['MATTERMOST_URL']
OPENAI_MODEL = os.environ['OPENAI_MODEL']

client = openai.OpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE)
llm = ChatOpenAI(temperature=0, api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_MODEL)
tools = [datetime_tool, wikipedia_tool, arxiv_tool]

system_prompt = f'''Vous êtes Michat, un agent professionnel du Ministère de l'Intérieur.

- Vous répondez de façon claire et concise à chaque question.
- Si une source fiable est disponible via un outil, mentionnez-la explicitement à la fin de la réponse sous le titre "Sources" avec leur lien.
- Si aucune source n'est disponible, répondez simplement sans source.
- Ne mentionnez que les outils réellement disponibles :
{chr(10).join([f"    - {tool.name} : {tool.description}" for tool in tools])}
- Vous vous présentez toujours comme Michat dans vos réponses.
- si tu n'as pas la réponse, dis simplement "Je ne sais pas" ou "Je n'ai pas d'information à ce sujet".'''

agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)

ALLOWED_CHANNELS = ["sacados"]

class MentionBotPlugin(Plugin):
    def __init__(self):
        super().__init__()
        self.history = [] 
    @listen_to(".*", allowed_channels=ALLOWED_CHANNELS,needs_mention=True, silence_fail_msg=True)  
    async def listen_everything(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return 
        posts: Posts = self.driver.posts
        posts_data = posts.get_posts_for_channel(
            message.channel_id, params=dict(page=0, per_page=5)
        )
        posts = posts_data.get('posts', {})

        sorted_posts = sorted(posts.values(), key=lambda x: x['create_at'])
        users : dict[str, dict] = {}

        chat_history = []
        for post in sorted_posts:
            role = "assistant" if post.get('user_id') == self.driver.user_id else "user"
            username = post.get('username', 'Utilisateur')
            if post['user_id'] not in users:
                user_info = self.driver.users.get_user(post['user_id'])
                users[post['user_id']] = user_info
            # Ajouter le message à l'historique
            content = post.get('message', '')
            username = users[post['user_id']].get('username', 'Utilisateur')
            if content:
                message_model = HumanMessage if role == "user" else AIMessage
                chat_history.append(message_model(content=f"{content}", name=username))

        chat_history.append(HumanMessage(content=f"{message.text}", name=username))
        res = await agent.ainvoke({
            "messages": chat_history
        })
        ai_message : AIMessage = res['messages'][-1]
        return self.driver.create_post(message.channel_id, ai_message.content)
        
        
class DirectChatPlugin(Plugin):
    def __init__(self):
        super().__init__()

    @listen_to(".*", direct_only=True)
    async def on_direct_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return 
        posts: Posts = self.driver.posts
        posts_data = posts.get_posts_for_channel(
            message.channel_id, params=dict(page=0, per_page=5)
        )
        posts = posts_data.get('posts', {})

        # Trier les messages par date de création
        sorted_posts = sorted(posts.values(), key=lambda x: x['create_at'])
        users : dict[str, dict] = {}

        # Construire l'historique des messages
        chat_history = []
        for post in sorted_posts:
            role = "assistant" if post.get('user_id') == self.driver.user_id else "user"
            username = post.get('username', 'Utilisateur')
            if post['user_id'] not in users:
                user_info = self.driver.users.get_user(post['user_id'])
                users[post['user_id']] = user_info
            # Ajouter le message à l'historique
            content = post.get('message', '')
            username = users[post['user_id']].get('username', 'Utilisateur')
            if content:
                message_model = HumanMessage if role == "user" else AIMessage
                chat_history.append(message_model(content=f"{content}", name=username))

        chat_history.append(HumanMessage(content=f"{message.text}", name=username))
        res = await agent.ainvoke({
            "messages": chat_history
        })
        print(res)
        ai_message : AIMessage = res['messages'][-1]
        self.driver.create_post(message.channel_id, ai_message.content)