from datetime import datetime
import pytz
from langchain.agents import Tool


def get_current_datetime(*args, **kwargs) -> str:
    """Retourne la date et l'heure actuelles avec le jour de la semaine, la date, l'heure et le fuseau horaire."""
    tz = pytz.timezone("Europe/Paris")
    now = datetime.now(tz)
    return (
        f"Date ISO : {now.isoformat()}\n"
        f"Jour de la semaine : {now.strftime('%A')}\n"
        f"Date : {now.strftime('%d/%m/%Y')}\n"
        f"Heure : {now.strftime('%H:%M:%S')}\n"
        f"Fuseau horaire : {now.tzinfo}"
    )


datetime_tool = Tool(
    name="get_current_datetime",
    func=get_current_datetime,
    description=(
        "Renvoie la date et l'heure actuelles à Paris, avec le jour de la semaine, la date complète, "
        "l'heure précise, le fuseau horaire et le format ISO. "
        "Utilisez ce tool pour toute question liée à la date, l'heure, le jour ou le fuseau horaire en France."
    ),
)
