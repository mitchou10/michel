from langchain_community.utilities import DuckDuckGoSearchAPIWrapper
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_community.tools import DuckDuckGoSearchResults

rate_limiter = InMemoryRateLimiter(
    requests_per_second=0.1,  # 1 requête toutes les 10 secondes
    check_every_n_seconds=0.1,
    max_bucket_size=10,
)

wrapper = DuckDuckGoSearchAPIWrapper(time="d", max_results=2)
search = DuckDuckGoSearchResults(api_wrapper=wrapper, output_format="list")
