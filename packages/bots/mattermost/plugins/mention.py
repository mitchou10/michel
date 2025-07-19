import tempfile
from time import time

from langchain_core.messages import AIMessage, HumanMessage
from mattermostautodriver.endpoints.files import Files
from mattermostautodriver.endpoints.posts import Posts
from mmpy_bot import Message, Plugin, listen_to
from services.agents.react import react_agent_creator
from services.bots.mattermost.config import ALLOWED_CHANNELS_PLUGIN_MENTION
from services.bots.mattermost.prompts.mention_prompt import get_mention_system_prompt
from services.bots.mattermost.registry.llm import llm
from services.bots.mattermost.registry.tools import DEFAULT_TOOLS
from services.bots.mattermost.utils import logger
from services.bots.mattermost.utils.load_files import (
    converter_file_to_document,
    get_gdrant_collection,
)
from services.tools.rag.retriever import RetrieverTool, RetrieverToolFiltered


class ChatBotPlugin(Plugin):
    def __init__(self):
        super().__init__()
        self.history = []

    @listen_to(
        ".*",
        allowed_channels=ALLOWED_CHANNELS_PLUGIN_MENTION,
        needs_mention=True,
        silence_fail_msg=True,
    )
    async def on_mention_channel_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        logger.info(f"ChatBotPlugin received message: {message.text}")  # ADDED
        if message.user_id == self.driver.user_id:
            return
        logger.info(
            f"Direct message received: from {message.user_id} {message.channel_id}"
        )
        t = time()
        q_vector_store = get_gdrant_collection(collection=message.channel_id)
        logger.debug(
            f"Vector store initialized in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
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
                        f"Le document {metadata.get('name', 'fichier inconnu')} a été ingéré avec succès.",  # noqa: E501
                    )
                logger.debug(
                    f"File {filename} processed in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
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
        tools = DEFAULT_TOOLS
        logger.debug(f"Tools size: {len(tools)}")
        tools += [RetrieverTool(vector_store=q_vector_store).tool]
        logger.debug(f"Tools size: {len(tools)}")
        if message_ids:
            message_ids = [message_ids[-1]]
            filter = {"must": [{"key": "message_id", "match": {"any": message_ids}}]}
            tools.append(
                RetrieverToolFiltered(vector_store=q_vector_store, filter=filter).tool
            )
        logger.debug(f"Tools size: {len(tools)}")

        system_prompt = get_mention_system_prompt(tools=tools)
        t = time()
        agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)
        logger.debug(
            f"Agent created in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
        )
        t = time()
        res = await agent.ainvoke({"messages": chat_history})
        logger.debug(
            f"Agent invoked in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
        )

        ai_message: AIMessage = res["messages"][-1]
        self.driver.create_post(message.channel_id, ai_message.content)


class DirectMessagePlugin(ChatBotPlugin):
    # FIXME
    # @listen_to(r"^(?!/(?:abrege|grist|matomo)\b).*", direct_only=True)
    @listen_to(r"^(?!/(?:abrege|grist|matomo)).*", direct_only=True)
    async def on_mention_channel_message(self, message: Message):
        """Réagit à tout message dans un canal spécifique."""
        if message.user_id == self.driver.user_id:
            return
        logger.info(
            f"Direct message received: from {message.user_id} {message.channel_id}"
        )
        t = time()
        q_vector_store = get_gdrant_collection(collection=message.channel_id)
        logger.debug(
            f"Vector store initialized in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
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
                        f"Le document {metadata.get('name', 'fichier inconnu')} a été ingéré avec succès.",  # noqa: E501
                    )
                logger.debug(
                    f"File {filename} processed in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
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
        tools = DEFAULT_TOOLS
        logger.debug(f"Tools size: {len(tools)}")
        tools += [RetrieverTool(vector_store=q_vector_store).tool]
        logger.debug(f"Tools size: {len(tools)}")
        if message_ids:
            message_ids = [message_ids[-1]]
            filter = {"must": [{"key": "message_id", "match": {"any": message_ids}}]}
            tools.append(
                RetrieverToolFiltered(vector_store=q_vector_store, filter=filter).tool
            )
        logger.debug(f"Tools size: {len(tools)}")

        system_prompt = get_mention_system_prompt(tools=tools)
        t = time()
        agent = react_agent_creator(llm=llm, tools=tools, prompt=system_prompt)
        logger.debug(
            f"Agent created in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
        )
        t = time()
        res = await agent.ainvoke({"messages": chat_history})
        logger.debug(
            f"Agent invoked in {time() - t:.2f} seconds for channel {message.channel_id}"  # noqa: E501
        )

        ai_message: AIMessage = res["messages"][-1]
        self.driver.create_post(message.channel_id, ai_message.content)


# TODO:
# - Ajouter les résumer des documnents pour retrouver les informations pertinentes
# - Ajouter la possibilité de répondre à des questions sur les documents
# - Ajouter la connection avec les produit MIRAI
# - Ajouter le fais de delete les documents dans la base de données qui ne sont plus dans la conversation (conversation, message_id) sauvegarder dans une base chaque id de message pour une conv et comparer avec ce qu'il ya # noqa: E501
# - Ajouter en arriere plan le fait de récuperer les anciens documents pour les mettre dans la vector store si elles n'existent pas encore faire aussi un hash du fichier pour ne pas avoir de doublon # noqa: E501
