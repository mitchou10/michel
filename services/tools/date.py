from datetime import datetime
import pytz
from langchain.agents import Tool
from services.tools.base import BaseTool


class DateTool(BaseTool):
    def __init__(self):
        super().__init__(
            name="get_current_datetime",
            description=(
                "Renvoie la date et l'heure actuelles à Paris, avec le jour de la semaine, "
                "la date complète, l'heure précise, le fuseau horaire et le format ISO. "
                "Utilisez ce tool pour toute question liée à la date, l'heure, le jour ou le fuseau horaire en France."
            ),
        )

    def execute(self, *args, **kwargs) -> str:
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
