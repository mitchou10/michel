import os
from pathlib import Path
from time import time
import tempfile
from mmpy_bot import Plugin, Message
from mmpy_bot import listen_to
from mattermostautodriver.endpoints.posts import Posts
from langchain_openai.chat_models import ChatOpenAI

from langchain_core.messages import HumanMessage, AIMessage

from src.tools.date import datetime_tool
from src.tools.wiki import wikipedia_tool
from src.tools.search import arxiv_tool
from src.tools.rag.retriever import (
    tool_retriver_from_collection,
    tool_retriver_last_document_from_collection,
)
from src.agents.react import react_agent_creator
from mattermostautodriver.endpoints.files import Files

from services.bots.mattermost.prompts.mention_prompt import get_mention_system_prompt
from services.bots.mattermost.utils.load_files import (
    converter_file_to_document,
    get_gdrant_collection,
)
from services.bots.mattermost.utils import logger


OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OPENAI_API_BASE = os.environ["OPENAI_API_BASE"]
MATTERMOST_TOKEN = os.environ["MATTERMOST_TOKEN"]
MATTERMOST_URL = os.environ["MATTERMOST_URL"]
OPENAI_MODEL = os.environ["OPENAI_MODEL"]

llm = ChatOpenAI(
    temperature=0, api_key=OPENAI_API_KEY, base_url=OPENAI_API_BASE, model=OPENAI_MODEL
)
tools = [datetime_tool, wikipedia_tool, arxiv_tool]

system_prompt = get_mention_system_prompt(tools=tools)

agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)

ALLOWED_CHANNELS = ["sacados"]


class MentionBotPlugin(Plugin):
    def __init__(self, agent=agent):
        super().__init__()
        self.history = []
        self.agent = agent

    @listen_to(
        ".*",
        allowed_channels=ALLOWED_CHANNELS,
        needs_mention=True,
        silence_fail_msg=True,
    )
    async def on_direct_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return
        logger.info(
            f"Direct message received: from {message.user_id} {message.channel_id}"
        )
        t = time()
        q_vector_store = get_gdrant_collection(collection=message.channel_id)
        logger.debug(
            f"Vector store initialized in {time() - t:.2f} seconds for channel {message.channel_id}"
        )

        if message.file_ids:
            self.driver.react_to(message, emoji_name="+1")
            for file_id in message.file_ids:
                files: Files = self.driver.files
                metadata = files.get_file_info(file_id)
                filename = metadata.get("name", f"fichier_{file_id}")
                response = files.get_file(file_id)
                t = time()
                with tempfile.NamedTemporaryFile(
                    delete=True, suffix=f"_{filename}"
                ) as tmp_file:
                    tmp_file.write(response.content)
                    tmp_file_path = tmp_file.name
                    metadata["file_path"] = filename
                    metadata["message_id"] = message.id
                    metadata["channel_id"] = message.channel_id
                    metadata["user_id"] = message.user_id
                    documents = converter_file_to_document(
                        file_path=tmp_file_path, metadata=metadata
                    )
                    await q_vector_store.aadd_documents(documents)
                    self.driver.reply_to(
                        message,
                        f"Le document {metadata.get('name', 'fichier inconnu')} a été ingéré avec succès.",
                    )
                logger.debug(
                    f"File {filename} processed in {time() - t:.2f} seconds for channel {message.channel_id}"
                )

        posts: Posts = self.driver.posts
        posts_data = posts.get_posts_for_channel(
            message.channel_id, params=dict(page=0, per_page=100)
        )

        posts = posts_data.get("posts", {})

        # Trier les messages par date de création
        sorted_posts = sorted(posts.values(), key=lambda x: x["create_at"])
        users: dict[str, dict] = {}

        # Construire l'historique des messages
        chat_history = []
        message_ids = []
        for post in sorted_posts:
            role = "assistant" if post.get("user_id") == self.driver.user_id else "user"
            username = post.get("username", "Utilisateur")
            if post["user_id"] not in users:
                user_info = self.driver.users.get_user(post["user_id"])
                users[post["user_id"]] = user_info
            # Ajouter le message à l'historique
            content = post.get("message", "")
            username = users[post["user_id"]].get("username", "Utilisateur")

            if content:
                message_model = HumanMessage if role == "user" else AIMessage
                chat_history.append(message_model(content=f"{content}", name=username))

            if post.get("file_ids"):
                message_ids.extend(post.get("file_ids", []))

        chat_history.append(HumanMessage(content=f"{message.text}", name=username))
        tools = [datetime_tool, wikipedia_tool, arxiv_tool]
        logger.debug(f"Tools size: {len(tools)}")
        tools += [tool_retriver_from_collection(collection_name=message.user_id)]
        logger.debug(f"Tools size: {len(tools)}")
        if message_ids:
            message_ids = [message_ids[-1]]
            filter = {"must": [{"key": "message_id", "match": {"any": message_ids}}]}
            tools.append(
                tool_retriver_last_document_from_collection(
                    collection_name=message.user_id, filter=filter
                )
            )
        logger.debug(f"Tools size: {len(tools)}")

        system_prompt = get_mention_system_prompt(tools=tools)
        t = time()
        agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)
        logger.debug(
            f"Agent created in {time() - t:.2f} seconds for channel {message.channel_id}"
        )
        t = time()
        res = await agent.ainvoke({"messages": chat_history})
        logger.debug(
            f"Agent invoked in {time() - t:.2f} seconds for channel {message.channel_id}"
        )

        ai_message: AIMessage = res["messages"][-1]
        self.driver.create_post(message.channel_id, ai_message.content)

# TODO: 
# - Ajouter les résumer des documnents pour retrouver les informations pertinentes
# - Ajouter la possibilité de répondre à des questions sur les documents
# - Ajouter la connection avec les produit MIRAI
# - Ajouter le fais de delete les documents dans la base de données qui ne sont plus dans la conversation (conversation, message_id) sauvegarder dans une base chaque id de message pour une conv et comparer avec ce qu'il ya 
# - Ajouter en arriere plan le fait de récuperer les anciens documents pour les mettre dans la vector store si elles n'existent pas encore faire aussi un hash du fichier pour ne pas avoir de doublon

class DirectChatPlugin(Plugin):
    def __init__(self, agent=agent):
        super().__init__()
        self.agent = agent

    @listen_to(".*", direct_only=True)
    async def on_direct_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return
        logger.info(
            f"Direct message received: from {message.user_id} {message.channel_id}"
        )
        t = time()
        q_vector_store = get_gdrant_collection(collection=message.channel_id)
        logger.debug(
            f"Vector store initialized in {time() - t:.2f} seconds for channel {message.channel_id}"
        )

        if message.file_ids:
            self.driver.react_to(message, emoji_name="+1")
            for file_id in message.file_ids:
                files: Files = self.driver.files
                metadata = files.get_file_info(file_id)
                filename = metadata.get("name", f"fichier_{file_id}")
                response = files.get_file(file_id)
                t = time()
                with tempfile.NamedTemporaryFile(
                    delete=True, suffix=f"_{filename}"
                ) as tmp_file:
                    tmp_file.write(response.content)
                    tmp_file_path = tmp_file.name
                    metadata["file_path"] = filename
                    metadata["message_id"] = message.id
                    metadata["channel_id"] = message.channel_id
                    metadata["user_id"] = message.user_id
                    documents = converter_file_to_document(
                        file_path=tmp_file_path, metadata=metadata
                    )
                    await q_vector_store.aadd_documents(documents)
                    self.driver.reply_to(
                        message,
                        f"Le document {metadata.get('name', 'fichier inconnu')} a été ingéré avec succès.",
                    )
                logger.debug(
                    f"File {filename} processed in {time() - t:.2f} seconds for channel {message.channel_id}"
                )

        posts: Posts = self.driver.posts
        posts_data = posts.get_posts_for_channel(
            message.channel_id, params=dict(page=0, per_page=100)
        )

        posts = posts_data.get("posts", {})

        # Trier les messages par date de création
        sorted_posts = sorted(posts.values(), key=lambda x: x["create_at"])
        users: dict[str, dict] = {}

        # Construire l'historique des messages
        chat_history = []
        message_ids = []
        for post in sorted_posts:
            role = "assistant" if post.get("user_id") == self.driver.user_id else "user"
            username = post.get("username", "Utilisateur")
            if post["user_id"] not in users:
                user_info = self.driver.users.get_user(post["user_id"])
                users[post["user_id"]] = user_info
            # Ajouter le message à l'historique
            content = post.get("message", "")
            username = users[post["user_id"]].get("username", "Utilisateur")

            if content:
                message_model = HumanMessage if role == "user" else AIMessage
                chat_history.append(message_model(content=f"{content}", name=username))

            if post.get("file_ids"):
                message_ids.extend(post.get("file_ids", []))

        chat_history.append(HumanMessage(content=f"{message.text}", name=username))
        tools = [datetime_tool, wikipedia_tool, arxiv_tool]
        logger.debug(f"Tools size: {len(tools)}")
        tools += [tool_retriver_from_collection(collection_name=message.user_id)]
        logger.debug(f"Tools size: {len(tools)}")
        if message_ids:
            message_ids = [message_ids[-1]]
            filter = {"must": [{"key": "message_id", "match": {"any": message_ids}}]}
            tools.append(
                tool_retriver_last_document_from_collection(
                    collection_name=message.user_id, filter=filter
                )
            )
        logger.debug(f"Tools size: {len(tools)}")

        system_prompt = get_mention_system_prompt(tools=tools)
        t = time()
        agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)
        logger.debug(
            f"Agent created in {time() - t:.2f} seconds for channel {message.channel_id}"
        )
        t = time()
        res = await agent.ainvoke({"messages": chat_history})
        logger.debug(
            f"Agent invoked in {time() - t:.2f} seconds for channel {message.channel_id}"
        )

        ai_message: AIMessage = res["messages"][-1]
        self.driver.create_post(message.channel_id, ai_message.content)
