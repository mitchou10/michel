from abc import ABC, abstractmethod
from langchain.tools import Tool
class BaseTool(ABC):
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        
    @property
    def tool(self) -> Tool:
        """Retourne l'outil LangChain."""
        return Tool(
            name=self.name,
            func=self.execute,
            description=self.description
        )
        
        
    @abstractmethod
    def execute(self, *args, **kwargs): ...
    