from langgraph.prebuilt import create_react_agent
from langchain.agents import AgentExecutor
from langchain_openai.chat_models import ChatOpenAI
from langchain.tools import Tool


def react_agent_creator(llm: ChatOpenAI, tools: list[Tool], prompt: str) -> AgentExecutor   :
    """
    Create a REACT agent with the given LLM and tools.

    Args:
        llm (ChatOpenAI): The language model to use.
        tools (list[Tool]): List of tools that the agent can use.
        prompt (str): The prompt to use for the agent.

    Returns:
        AgentExecutor: An agent executor that can handle tasks using the provided tools.
    """
    
    agent_executor = create_react_agent(
        model=llm,
        tools=tools,
        prompt=prompt,
    )

    return agent_executor
