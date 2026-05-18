from dotenv import load_dotenv
load_dotenv()

import json
from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage
from state import ResearchState

llm = ChatOllama(model="llama3.1:8b", temperature=0)

mock_research = {
    "Apple Inc.": {
        "recent_news": "Launched Vision Pro, expanding services revenue",
        "stock_info": "Trading at $195, up 45% YTD",
        "key_developments": "AI integration across product line",
    },
    "Tesla": {
        "recent_news": "Cybertruck deliveries ramping up",
        "stock_info": "Trading at $242, volatile quarter",
        "key_developments": "FSD v12 rollout, energy storage growth",
    },
}


def _format_history(messages: list) -> str:
    parts = []
    for m in messages[-6:]:  # last 3 turns
        if isinstance(m, HumanMessage):
            parts.append(f"User: {m.content}")
        elif isinstance(m, AIMessage):
            parts.append(f"Assistant: {m.content}")
    return "\n".join(parts) if parts else "No prior conversation."


# ---------------------------------------------------------------------------
# Clarity Agent
# ---------------------------------------------------------------------------
def clarity_agent(state: ResearchState) -> dict:
    history = _format_history(state.get("messages", []))
    query = state["query"]

    prompt = f"""You are a query clarity checker for a company research assistant.

Conversation history:
{history}

Current query: "{query}"

Decide if this query is clear enough to research. A clear query:
- Mentions a specific company name (directly or via context from history), OR
- Is a clear follow-up that can be answered using the conversation history above.

Reply with ONLY one word: "clear" or "needs_clarification".
Do not explain. Do not add punctuation."""

    response = llm.invoke(prompt)
    raw = response.content.strip().lower()
    status = "clear" if "clear" in raw else "needs_clarification"

    return {
        "clarity_status": status,
        "messages": [AIMessage(content=f"[Clarity Agent] Status: {status}")],
    }


# ---------------------------------------------------------------------------
# Research Agent
# ---------------------------------------------------------------------------
def research_agent(state: ResearchState) -> dict:
    query = state["query"]
    history = _format_history(state.get("messages", []))
    attempts = state.get("research_attempts", 0) + 1

    # Step 1: extract company name
    extract_prompt = f"""You are extracting a company name from a user query.

Conversation history (for context):
{history}

User query: "{query}"

Available companies: {list(mock_research.keys())}

Reply with ONLY the exact company name from the list above that the user is asking about, or "unknown" if none match.
Do not add any explanation."""

    company_response = llm.invoke(extract_prompt)
    extracted = company_response.content.strip()

    # fuzzy match to mock keys
    matched_key = None
    for key in mock_research:
        if key.lower() in extracted.lower() or extracted.lower() in key.lower():
            matched_key = key
            break

    if not matched_key:
        return {
            "research_findings": "No data found: the company is not in our database.",
            "confidence_score": 2,
            "research_attempts": attempts,
            "messages": [AIMessage(content=f"[Research Agent] No company match for '{extracted}'. Attempt {attempts}.")],
        }

    data = mock_research[matched_key]
    data_summary = json.dumps(data, indent=2)

    # Step 2: analyze intent and coverage
    intent_prompt = f"""You are evaluating research coverage for a user query.

User query: "{query}"
Conversation history: {history}

Available data for {matched_key}:
{data_summary}

Tasks:
1. Identify what aspect the user is asking about (e.g. stock price, news, CEO, strategy, competitors, etc.)
2. Assess how well the available data covers that aspect.

Reply in this exact JSON format (no markdown, no extra text):
{{"intent": "<what user wants>", "coverage": "<full|partial|none>", "confidence": <integer 1-10>}}"""

    intent_response = llm.invoke(intent_prompt)
    raw_json = intent_response.content.strip()

    try:
        parsed = json.loads(raw_json)
        confidence = int(parsed.get("confidence", 5))
        intent = parsed.get("intent", "general information")
        coverage = parsed.get("coverage", "partial")
    except (json.JSONDecodeError, ValueError):
        confidence = 5
        intent = "general information"
        coverage = "partial"

    findings = (
        f"Company: {matched_key}\n"
        f"User intent: {intent}\n"
        f"Coverage: {coverage}\n\n"
        f"Recent News: {data['recent_news']}\n"
        f"Stock Info: {data['stock_info']}\n"
        f"Key Developments: {data['key_developments']}"
    )

    return {
        "research_findings": findings,
        "confidence_score": confidence,
        "research_attempts": attempts,
        "messages": [
            AIMessage(
                content=f"[Research Agent] {matched_key} | intent: {intent} | confidence: {confidence}/10 | attempt {attempts}"
            )
        ],
    }


# ---------------------------------------------------------------------------
# Validator Agent
# ---------------------------------------------------------------------------
def validator_agent(state: ResearchState) -> dict:
    query = state["query"]
    findings = state.get("research_findings", "")
    attempts = state.get("research_attempts", 0)

    prompt = f"""You are validating whether research findings sufficiently answer a user query.

User query: "{query}"

Research findings:
{findings}

Is the information above sufficient to give the user a meaningful, accurate answer?
Reply with ONLY one word: "sufficient" or "insufficient".
Do not explain. Do not add punctuation."""

    response = llm.invoke(prompt)
    raw = response.content.strip().lower()
    result = "sufficient" if "sufficient" in raw else "insufficient"

    # increment attempts when routing back to research
    new_attempts = attempts + 1 if result == "insufficient" else attempts

    return {
        "validation_result": result,
        "research_attempts": new_attempts,
        "messages": [
            AIMessage(
                content=f"[Validator Agent] Result: {result} | total attempts: {new_attempts}"
            )
        ],
    }


# ---------------------------------------------------------------------------
# Synthesis Agent
# ---------------------------------------------------------------------------
def synthesis_agent(state: ResearchState) -> dict:
    query = state["query"]
    findings = state.get("research_findings", "No research data available.")
    history = _format_history(state.get("messages", []))

    prompt = f"""You are a research assistant providing a helpful, well-structured answer.

Conversation history:
{history}

User query: "{query}"

Research findings:
{findings}

Write a clear, concise, user-friendly response. Use bullet points where helpful.
If data is limited, be honest about it. Do not fabricate information."""

    response = llm.invoke(prompt)
    answer = response.content.strip()

    return {
        "final_response": answer,
        "messages": [AIMessage(content=answer)],
    }
