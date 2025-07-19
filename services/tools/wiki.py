from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import Tool
from services.tools.base import BaseTool


class WikipediaTool(BaseTool):
    """Outil pour interroger Wikipedia."""

    def __init__(self, lang: str = "fr", top_k_results: int = 2):
        super().__init__(
            name="wikipedia_search",
            description=(
                "Recherche des articles sur Wikipedia dans la langue spécifiée "
                "et retourne le contenu et la source."
            ),
        )
        self.lang = lang
        self.top_k_results = top_k_results
        self.api_wrapper = WikipediaAPIWrapper(
            lang=self.lang, top_k_results=self.top_k_results
        )

    def execute(self, query: str) -> str:
        """Exécute la recherche sur Wikipedia."""

        documents = self.api_wrapper.load(query)
        if documents:
            results = []
            for doc in documents:
                source = doc.metadata.get("source", "Source non disponible")
                results.append(f"{doc.page_content}\n\n Source : {source}")
            return "===========\n".join(results)
        else:
            return "Aucun résultat trouvé sur Wikipedia."
