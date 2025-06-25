from datetime import datetime
from langchain.agents import Tool

def get_current_datetime(*args, **kwargs) -> str:
    """ that give you the current date in format YYYY-MM-DD HH:MM:SS.mmmmmm
    """
    return datetime.now().isoformat()



datetime_tool = Tool(
    name="get_current_datetime",
    func=get_current_datetime,
    description="Utile pour obtenir la date et l'heure actuelles appelable seulement en utilisant le mot clés /date."
)