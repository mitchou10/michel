from langchain.tools import StructuredTool
from langchain.vectorstores import VectorStore
from langchain_core.documents import Document

from services.bots.mattermost.utils.load_files import get_gdrant_collection
from tools.base import BaseTool


class RetrieverTool(BaseTool):
    """
    Outil pour interroger la base de données vectorielle.
    Il permet de récupérer des documents pertinents en fonction d'une requête.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        name: str = "retrieve_from_vector_store",
        description: str = (
            "Interroge la base de données vectorielle pour récupérer les documents pertinents. "
            "Utilisez ce tool pour obtenir des informations sur les documents stockés."
        ),
    ):
        super().__init__(
            name=name,
            description=description,
        )
        self.vector_store = vector_store

    def execute(self, query: str, filter: dict = None) -> str:
        """
        Interroge la base de données vectorielle pour récupérer les documents pertinents.
        Args:
            query (str): La requête à interroger dans la base de données vectorielle.
            collection_name (str): Le nom de la collection dans laquelle interroger les documents.
            filter (dict, optional): Un filtre optionnel pour restreindre les résultats. Par exemple, {'file_id': '12345'} pour ne récupérer que les documents associés à un fichier spécifique.
        Returns:
            str: Les résultats trouvés, formatés en texte.
        """

        results: list[Document] = self.vector_store.similarity_search(
            query, k=5, filter=filter
        )
        if not results:
            return "Aucun résultat trouvé."

        # Formater les résultats
        formatted_results = "\n".join(
            [
                f"- {doc.page_content}  Source: {doc.metadata.get('source', 'inconnu')}"
                for doc in results
            ]
        )
        return f"Résultats trouvés :\n{formatted_results}"


class RetrieverToolFiltered(RetrieverTool):
    """
    Outil pour interroger la base de données vectorielle avec un filtre.
    Il permet de récupérer des documents pertinents en fonction d'une requête et d'un filtre.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        filter: dict = None,
        custom_description: str = None,
    ):
        super().__init__(
            vector_store=vector_store,
            name="retrieve_from_vector_store_filtered",
            description=(
                "Interroge la base de données vectorielle pour récupérer les documents pertinents avec un filtre. "
                "Utilisez ce tool pour obtenir des informations sur les documents stockés avec un filtre spécifique."
                "" + (custom_description if custom_description else "")
            ),
        )
        self.filter = filter

    def execute(self, query: str) -> str:
        """
        Interroge la base de données vectorielle pour récupérer les documents pertinents avec un filtre.
        Args:
            query (str): La requête à interroger dans la base de données vectorielle.
        Returns:
            str: Les résultats trouvés, formatés en texte.
        """
        return super().execute(query, filter=self.filter)


def retrieve_from_vector_store(
    query: str, collection_name: str, filter: dict = None, **kwargs
) -> str:
    """
    Interroge la base de données vectorielle pour récupérer les documents pertinents.
    Args:
        query (str): La requête à interroger dans la base de données vectorielle.
        collection_name (str): Le nom de la collection dans laquelle interroger les documents.
        filter (dict, optional): Un filtre optionnel pour restreindre les résultats. Par exemple, {'file_id': '12345'} pour ne récupérer que les documents associés à un fichier spécifique.
    Returns:
        str: Les résultats trouvés, formatés en texte.
    """
    vector_store = get_gdrant_collection(collection=collection_name)
    results: list[Document] = vector_store.similarity_search(query, k=5, filter=filter)
    if not results:
        return "Aucun résultat trouvé."

    # Formater les résultats
    formatted_results = "\n".join(
        [
            f"- {doc.page_content}  Source: {doc.metadata.get('source', 'inconnu')}"
            for doc in results
        ]
    )
    return f"Résultats trouvés :\n{formatted_results}"


def tool_retriver_from_collection(collection_name: str) -> StructuredTool:
    """
    Crée un tool pour interroger la base de données vectorielle avec un nom de collection et un filtre.

    Args:
        collection_name (str): Le nom de la collection à interroger.
        filter (dict, optional): Un filtre optionnel pour restreindre les résultats.

    Returns:
        StructuredTool: Un tool configuré pour interroger la base de données vectorielle.
    """
    return StructuredTool.from_function(
        name="retrieve_from_vector_store",
        func=lambda query, filter: retrieve_from_vector_store(
            query, collection_name, filter
        ),
        description=(
            "Utilisez ce tool pour interroger la base de données vectorielle sur tout les documents de la conversation. "
            "Il renvoie les documents les plus pertinents en fonction de la requête. "
        ),
        return_direct=False,
    )


def tool_retriver_last_document_from_collection(
    collection_name: str, filter: dict
) -> StructuredTool:
    """
    Crée un tool pour interroger la base de données vectorielle avec un nom de collection et un filtre.

    Args:
        collection_name (str): Le nom de la collection à interroger.
        filter (dict, optional): Un filtre optionnel pour restreindre les résultats.

    Returns:
        StructuredTool: Un tool configuré pour interroger la base de données vectorielle.
    """
    return StructuredTool.from_function(
        name="last_retrieve_from_vector_store",
        func=lambda query: retrieve_from_vector_store(query, collection_name, filter),
        description=(
            "Utilisez ce tool pour interroger la base de données vectorielle sur les derniers documents de la conversation. "
            "Il renvoie les documents les plus pertinents en fonction de la requête. "
        ),
        return_direct=False,
    )
