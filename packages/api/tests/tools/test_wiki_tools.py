from services.tools.wiki import WikipediaTool


def test_wikipedia_with_source():
    """Test de la fonction wikipedia_with_source."""
    query = "Python (langage de programmation)"
    result = WikipediaTool().execute(query)

    assert isinstance(result, str), "Le résultat doit être une chaîne de caractères."
    assert len(result) > 0, "Le résultat ne doit pas être vide."

    # Vérifier que le résultat contient des sections attendues
    assert "Source :" in result, "Le résultat doit contenir une source."
    assert "Python est un langage de programmation" in result, (
        "Le résultat doit contenir une description du langage Python."
    )


def test_wikipedia_no_results():
    """Test de la fonction wikipedia_with_source avec une requête qui ne retourne aucun résultat."""
    query = "nonexistenttopic1234567890"
    result = WikipediaTool().execute(query)

    assert isinstance(result, str), "Le résultat doit être une chaîne de caractères."
    assert result == "Aucun résultat trouvé sur Wikipedia.", (
        "Le résultat doit indiquer qu'aucun résultat n'a été trouvé."
    )


def test_wikipedia_tool():
    """Test de l'outil wikipedia_tool."""
    query = "Python (langage de programmation)"
    result = WikipediaTool().tool.run(query)

    assert isinstance(result, str), (
        "Le résultat de l'outil doit être une chaîne de caractères."
    )
    assert len(result) > 0, "Le résultat de l'outil ne doit pas être vide."

    # Vérifier que le résultat contient des sections attendues
    assert "Source :" in result, "Le résultat de l'outil doit contenir une source."
    assert "Python est un langage de programmation" in result, (
        "Le résultat de l'outil doit contenir une description du langage Python."
    )
