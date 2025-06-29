from src.tools.date import get_current_datetime, datetime_tool

def test_get_current_datetime():
    """Test de la fonction get_current_datetime."""
    current_datetime = get_current_datetime()
    assert isinstance(current_datetime, str), "La date et l'heure doivent être une chaîne de caractères."
    assert len(current_datetime) > 0, "La date et l'heure ne doivent pas être vides."

def test_datetime_tool():
    """Test de l'outil datetime_tool."""
    dt = datetime_tool.run("Quelle est la date et l'heure actuelles ?")
    assert dt is not None, "L'outil datetime_tool doit être initialisé."