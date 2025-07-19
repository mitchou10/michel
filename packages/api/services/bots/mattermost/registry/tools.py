from tools.date import DateTool
from tools.wiki import WikipediaTool
from tools.search import ArxivSearchTool


DEFAULT_TOOLS = [DateTool().tool, WikipediaTool().tool, ArxivSearchTool().tool]
