from tools.date import DateTool
from tools.search import ArxivSearchTool
from tools.wiki import WikipediaTool

DEFAULT_TOOLS = [DateTool().tool, WikipediaTool().tool, ArxivSearchTool().tool]
