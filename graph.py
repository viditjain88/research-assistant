from dotenv import load_dotenv
load_dotenv()

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

from state import ResearchState
from agents import clarity_agent, research_agent, validator_agent, synthesis_agent


def human_clarification_node(state: ResearchState) -> Command:
    clarification = interrupt("Which company are you asking about? Please clarify.")
    updated_query = f"{state['query']} (clarification: {clarification})"
    return Command(
        goto="clarity_node",
        update={"query": updated_query},
    )


def route_after_clarity(state: ResearchState) -> str:
    if state.get("clarity_status") == "needs_clarification":
        return "human_clarification"
    return "research_node"


def route_after_research(state: ResearchState) -> str:
    if state.get("confidence_score", 0) >= 6:
        return "synthesis_node"
    return "validator_node"


def route_after_validation(state: ResearchState) -> str:
    attempts = state.get("research_attempts", 0)
    result = state.get("validation_result", "insufficient")
    if result == "insufficient" and attempts < 3:
        return "research_node"
    return "synthesis_node"


def build_graph():
    builder = StateGraph(ResearchState)

    builder.add_node("clarity_node", clarity_agent)
    builder.add_node("human_clarification", human_clarification_node)
    builder.add_node("research_node", research_agent)
    builder.add_node("validator_node", validator_agent)
    builder.add_node("synthesis_node", synthesis_agent)

    builder.add_edge(START, "clarity_node")

    builder.add_conditional_edges(
        "clarity_node",
        route_after_clarity,
        {"human_clarification": "human_clarification", "research_node": "research_node"},
    )

    builder.add_conditional_edges(
        "research_node",
        route_after_research,
        {"validator_node": "validator_node", "synthesis_node": "synthesis_node"},
    )

    builder.add_conditional_edges(
        "validator_node",
        route_after_validation,
        {"research_node": "research_node", "synthesis_node": "synthesis_node"},
    )

    builder.add_edge("synthesis_node", END)

    memory = MemorySaver()
    return builder.compile(checkpointer=memory)
