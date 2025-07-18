from services.tools.search import ArxivSearchTool


def test_arxiv_search():
    """Test de la fonction arxiv_search."""
    query = "machine learning"
    result = ArxivSearchTool().execute(query=query)

    assert isinstance(result, str), "Le résultat doit être une chaîne de caractères."
    assert len(result) > 0, "Le résultat ne doit pas être vide."

    # Vérifier que le résultat contient des sections attendues
    assert "**Titre :**" in result, "Le résultat doit contenir un titre."
    assert "**Auteurs :**" in result, "Le résultat doit contenir des auteurs."
    assert "**Résumé :**" in result, "Le résultat doit contenir un résumé."
    assert "[Lire sur arXiv]" in result, "Le résultat doit contenir un lien vers arXiv."


def test_arxiv_search_no_results():
    """Test de la fonction arxiv_search avec une requête qui ne retourne aucun résultat."""
    query = "nonexistenttopic1234567890"
    result = ArxivSearchTool().execute(query=query)

    assert isinstance(result, str), "Le résultat doit être une chaîne de caractères."
    assert result == "Aucun résultat trouvé sur arXiv.", (
        "Le résultat doit indiquer qu'aucun résultat n'a été trouvé."
    )


def test_arxiv_tool():
    """Test de l'outil arxiv_tool."""
    query = "deep learning"
    result = ArxivSearchTool().tool.run(query)

    assert isinstance(result, str), (
        "Le résultat de l'outil doit être une chaîne de caractères."
    )
    assert len(result) > 0, "Le résultat de l'outil ne doit pas être vide."

    # Vérifier que le résultat contient des sections attendues
    assert "**Titre :**" in result, "Le résultat de l'outil doit contenir un titre."
    assert "**Auteurs :**" in result, (
        "Le résultat de l'outil doit contenir des auteurs."
    )
    assert "**Résumé :**" in result, "Le résultat de l'outil doit contenir un résumé."
    assert "[Lire sur arXiv]" in result, (
        "Le résultat de l'outil doit contenir un lien vers arXiv."
    )
