# Company Research Assistant

A multi-agent AI system built with **LangGraph** that helps users research companies through a pipeline of specialized agents. The system supports multi-turn conversations, detects ambiguous queries and asks for clarification, and validates research quality before generating a response.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Agent Orchestration | LangGraph >= 0.2 |
| LLM | llama3.1:8b via Ollama (local) |
| LLM Integration | langchain-ollama + langchain-core |
| Memory / Checkpointing | MemorySaver (in-memory, per session) |
| Observability | LangSmith — project `research-assistant` |
| Environment | python-dotenv |
| Interface | CLI (interactive terminal loop) |
| Data Source | Mock research database (Apple Inc., Tesla) |

---

## Project Structure

```
research_assistant/
├── state.py        # ResearchState TypedDict — shared data for all agents
├── agents.py       # 4 specialized agent functions + mock data
├── graph.py        # LangGraph graph construction, nodes, conditional routing
├── main.py         # CLI conversation loop with interrupt/resume handling
├── requirements.txt
├── .env            # LangSmith API key + tracing config
└── .gitignore
```

---

## System Design

### Agent Flow

```
START
  |
  v
[Clarity Agent]
  - "clear"               --> [Research Agent]
  - "needs_clarification" --> [Human Clarification] --> [Clarity Agent]

[Research Agent]
  - confidence >= 6 --> [Synthesis Agent]
  - confidence <  6 --> [Validator Agent]

[Validator Agent]
  - "sufficient"                     --> [Synthesis Agent]
  - "insufficient" AND attempts < 3  --> [Research Agent]  (loop)
  - "insufficient" AND attempts >= 3 --> [Synthesis Agent]

[Synthesis Agent] --> END
```

### State Schema

All agents share a single `ResearchState`:

```python
class ResearchState(TypedDict):
    messages: Annotated[list, add_messages]  # conversation history (last 3 turns)
    query: str                               # current user query
    clarity_status: str                      # "clear" | "needs_clarification"
    research_findings: str                   # structured output from Research Agent
    confidence_score: int                    # 0-10: intent coverage score
    validation_result: str                   # "sufficient" | "insufficient"
    research_attempts: int                   # loop counter, max 3
    final_response: str                      # final answer from Synthesis Agent
```

### Routing Logic Table

| From Agent | Condition | Next Agent |
|---|---|---|
| Clarity | `clarity_status == "needs_clarification"` | Human Clarification (interrupt) |
| Clarity | `clarity_status == "clear"` | Research |
| Human Clarification | always (after user resumes) | Clarity |
| Research | `confidence_score >= 6` | Synthesis |
| Research | `confidence_score < 6` | Validator |
| Validator | `"insufficient"` AND `attempts < 3` | Research (loop) |
| Validator | `"sufficient"` OR `attempts >= 3` | Synthesis |
| Synthesis | always | END |

---

## Agent Details

### 1. Clarity Agent
Checks whether the query is specific enough to research. Uses conversation history so follow-up questions ("What about their CEO?") are classified as clear if context exists.

**Output:** sets `clarity_status` to `"clear"` or `"needs_clarification"`

### 2. Research Agent
Two-stage LLM pipeline per call:

**Stage 1 — Company Extraction**
The LLM extracts a company name from the query (using conversation history for follow-ups), then fuzzy-matches to mock database keys.

**Stage 2 — Intent Analysis + Confidence Scoring**
The LLM identifies the user's intent (stock price, news, CEO, competitors, strategy, etc.) and scores how well the mock data covers it:

| Coverage | Confidence Score |
|---|---|
| Full — data directly answers the intent | 7–9 |
| Partial — data is related but incomplete | 4–6 |
| None — company unknown or intent not covered | 1–3 |

### 3. Validator Agent
Reviews research findings against the original query. On "insufficient", increments `research_attempts` and sends back to Research Agent. Hard cap at 3 total attempts — after that, routes to Synthesis regardless.

### 4. Synthesis Agent
Produces a structured, readable answer using the full research findings and conversation history. Honest about data gaps — never fabricates information.

---

## Running the Project

### Prerequisites
- Python 3.10+
- Ollama running locally with llama3.1:8b:
  ```bash
  ollama pull llama3.1:8b
  ```

### Setup
```bash
cd research_assistant
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### Run
```bash
python3 main.py
```

---

## Example Conversations

### Example 1 — Clear Query, High Confidence
Route: Clarity (clear) → Research (confidence 8) → Synthesis

```
You: Tell me about Apple's stock performance

[Clarity Agent]  Status: clear
[Research Agent] Apple Inc. | intent: stock performance | confidence: 8/10 | attempt 1
Assistant: **Apple Inc. Stock Performance**

- Current Price: $195 per share
- Year-to-Date Growth: up 45%
- Recent News: Launched Vision Pro, expanding services revenue
- Key Developments: AI integration across the product line

### Example 2 — Ambiguous Query (Human-in-the-Loop Interrupt)
Route: Clarity (needs_clarification) → Interrupt → User types clarification → Clarity (clear) → Research → Synthesis

    You: Tell me more

    Agent: Which company are you asking about? Please clarify.
    You: Tesla

    [Clarity Agent]  Status: clear
    [Research Agent] Tesla | intent: general company info | confidence: 8/10 | attempt 1

    Assistant: **Tesla — Company Overview**

    - Recent News: Cybertruck deliveries are ramping up
    - Stock: Trading at $242 — a volatile quarter
    - Key Developments: FSD v12 rollout and growing energy storage business


### Example 3 — Unknown Company (Validator Loop, 3 Attempts)
Route: Clarity → Research (confidence 2) → Validator (insufficient) → Research → Validator (insufficient) → Research → Synthesis

    You: What is Microsoft's revenue this quarter?

    [Clarity Agent]  Status: clear
    [Research Agent] No company match for 'Microsoft'. Attempt 1. confidence: 2/10
    [Validator Agent] Result: insufficient | total attempts: 2
    [Research Agent] No company match for 'Microsoft'. Attempt 2. confidence: 2/10
    [Validator Agent] Result: insufficient | total attempts: 3
    [Research Agent] No company match for 'Microsoft'. Attempt 3. confidence: 2/10
    → max attempts reached, routing to Synthesis

    Assistant: Unfortunately, Microsoft is not in our current database.
    We only have data for Apple Inc. and Tesla at this time.
    For Microsoft's financials, check their investor relations page or Yahoo Finance.


### Example 4 — Multi-Turn Follow-Up
Shows conversation history used by Research and Synthesis agents.

    You: Tell me about Tesla

    Assistant: Tesla is currently trading at $242 (volatile quarter).
    Cybertruck deliveries are ramping up and FSD v12 is rolling out.

    You: What about their energy business?

    [Clarity Agent]  Status: clear  ← knows "their" = Tesla from history
    [Research Agent] Tesla | intent: energy storage business | confidence: 7/10

    Assistant: Tesla's energy business is growing significantly.
    The energy storage segment is expanding alongside FSD v12 rollout.

---
```
## Traceability — LangSmith

Every LLM call across all 4 agents is automatically traced to LangSmith because
`load_dotenv()` runs before any LangChain import, activating these env vars:

    LANGCHAIN_TRACING_V2=true
    LANGCHAIN_API_KEY=****************
    LANGCHAIN_PROJECT=research-assistant

### Viewing Traces

Open: https://smith.langchain.com → Projects → research-assistant

Each run produces one trace showing:
- All 4 agent LLM calls as named spans
- Input prompt and output per agent
- Latency breakdown per node
- Routing path taken (which conditional edge fired)
- Full conversation history passed to each agent

### What a Trace Looks Like

    Run: "Tell me about Apple's stock performance"
    ├── clarity_node           [llm] 340ms   → "clear"
    ├── research_node
    │   ├── company_extraction [llm] 290ms   → "Apple Inc."
    │   └── intent_analysis    [llm] 410ms   → confidence: 8
    └── synthesis_node         [llm] 850ms   → final answer

    Total latency: ~1.9s | Tokens: ~1,200

### Traceability Data from Development Runs

The following runs were captured during development and are visible in the LangSmith project:

| Query | Route Taken | Confidence | Attempts | Result |
|---|---|---|---|---|
| "Tell me about Apple's stock performance" | Clarity → Research → Synthesis | 8 | 1 | Full answer |
| "What is Microsoft's revenue?" | Clarity → Research → Validator → Synthesis | 2 | 1 (validator: sufficient) | Honest no-data reply |
| "Tell me more" (vague) | Clarity → Interrupt → (Apple) → Research → Synthesis | 8 | 1 | Full Apple answer |

To view all traces for this project:
https://smith.langchain.com/o/default/projects

Filter by project name: **research-assistant**

---

## Limitations

- **Mock data only** — only Apple Inc. and Tesla are in the database. Other companies return a "no data" response.
- **Local LLM** — `llama3.1:8b` via Ollama is less reliable than hosted models for structured output (JSON parsing). Fallback values are used when parsing fails.
- **In-memory state** — conversation history resets when the process exits. Each `python3 main.py` run starts a fresh session.
