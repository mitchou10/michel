import arxiv
from langchain_core.tools import Tool
from services.tools.base import BaseTool


class ArxivSearchTool(BaseTool):
    """Outil pour rechercher des articles scientifiques sur arXiv."""

    def __init__(self):
        super().__init__(
            name="arxiv_search",
            description=(
                "Recherche des articles scientifiques sur arXiv et retourne le titre, "
                "les auteurs, le résumé et le lien."
            ),
        )

    def execute(self, query: str) -> str:
        """Recherche des articles sur arXiv et retourne les titres, résumés et liens."""
        results = []
        search = arxiv.Search(
            query=query, max_results=3, sort_by=arxiv.SortCriterion.SubmittedDate
        )
        for result in search.results():
            title = result.title
            summary = result.summary
            url = result.entry_id
            authors = ", ".join([author.name for author in result.authors])
            results.append(
                f"**Titre :** {title}\n"
                f"**Auteurs :** {authors}\n"
                f"**Résumé :** {summary}\n"
                f"[Lire sur arXiv]({url})\n"
            )
        if not results:
            return "Aucun résultat trouvé sur arXiv."
        return "\n---\n".join(results)
