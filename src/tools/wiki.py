from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.tools import Tool

# Initialiser le wrapper Wikipedia
api_wrapper = WikipediaAPIWrapper(lang="fr", top_k_results=2)


# Définir une fonction personnalisée pour interroger Wikipedia
def wikipedia_with_source(query: str) -> str:
    documents = api_wrapper.load(query)
    if documents:
        doc = documents[0]
        results = []
        for doc in documents:
            source = doc.metadata.get("source", "Source non disponible")
            results.append(f"{doc.page_content}\n\n Source : {source}")
        return "\n".join(results)
    else:
        return "Aucun résultat trouvé sur Wikipedia."


wikipedia_tool = Tool(
    name="wikipedia_with_source",
    func=wikipedia_with_source,
    description="Recherche sur Wikipedia avec inclusion de la source.",
)
