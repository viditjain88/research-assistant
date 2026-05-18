# Prompt Log — Grill Me Session

A Q&A interview log used to design and build the Company Research Assistant. Claude asked one question at a time with a recommended answer; the user confirmed or redirected.

---

**Q: What is the primary goal of this system? Should it answer general questions or focus on a specific domain?**
> Recommendation: Focus on a specific domain — company research — so agents can be specialized and the system stays scoped.

**A:** Company research. Users should be able to ask about companies and get structured, reliable answers.

---

**Q: Should this use a real data source (web scraping, APIs) or mock data to start?**
> Recommendation: Mock data first — it lets you validate the agent pipeline without external dependencies, then swap in real APIs later.

**A:** Mock data for now. Include Apple and Tesla.

---

**Q: What LLM should power the agents? Hosted (OpenAI, Anthropic) or local?**
> Recommendation: Local via Ollama with `llama3.1:8b` — no API costs, works offline, and `llama3.1:8b` supports tool calling which may be useful.

**A:** Local with Ollama. Use `llama3.1:8b`.

---

**Q: How many agents do you need, and what should each one do?**
> Recommendation: Four specialized agents — one to check query clarity, one to do research, one to validate the findings, and one to synthesize the final answer. This keeps each agent focused on a single responsibility.

**A:** Yes, four agents. Clarity, Research, Validator, Synthesis — in that order.

---

**Q: What should the Clarity Agent do when a query is too vague? Block the pipeline or ask the user?**
> Recommendation: Ask the user — use LangGraph's `interrupt()` to pause execution, collect clarification, then resume. This keeps the conversation natural.

**A:** Ask the user for clarification. Use interrupt so it's part of the conversation flow.

---

**Q: Should the Clarity Agent have access to conversation history so it can resolve follow-up questions like "What about their CEO?"**
> Recommendation: Yes — pass the last few messages so "their" or "it" can be resolved from context, avoiding unnecessary clarification prompts.

**A:** Yes, give it conversation history. Follow-ups should be treated as clear if context exists.

---

**Q: How should the Research Agent decide if its findings are good enough to skip validation?**
> Recommendation: Use a confidence score (0–10) based on how well the mock data covers the user's intent. High confidence (≥ 6) goes straight to Synthesis; low confidence goes to Validator first.

**A:** Confidence score. Threshold at 6 — below that, send to Validator.

---

**Q: Should the Research Agent do company extraction and intent analysis in one LLM call or two?**
> Recommendation: Two separate calls — one to extract the company name (simpler, faster), one to analyze intent and score confidence (more structured). Splitting them reduces hallucination risk.

**A:** Two calls. Keep extraction separate from intent analysis.

---

**Q: What should the Validator do when findings are insufficient — retry research or go straight to Synthesis?**
> Recommendation: Retry research, but cap it at 3 total attempts to avoid infinite loops. After 3 attempts, route to Synthesis regardless and let it be honest about the data gap.

**A:** Retry with a hard cap of 3. After that, go to Synthesis anyway.

---

**Q: Should the Synthesis Agent fabricate information when data is incomplete, or be honest about gaps?**
> Recommendation: Always be honest — tell the user what's missing and suggest where they could find it. Fabrication breaks trust.

**A:** Honest about gaps. Never make things up.

---

**Q: Should conversation history persist across multiple user turns in the same session?**
> Recommendation: Yes — use `MemorySaver` as the LangGraph checkpointer with a fixed `thread_id` per session. This lets each agent see prior exchanges without managing history manually.

**A:** Yes, persist history within a session using MemorySaver.

---

**Q: What interface should this expose — CLI, API, or web UI?**
> Recommendation: CLI for now — it's the fastest to build, easy to test, and sufficient for validating the agent pipeline. The graph can be wrapped in an API or UI later.

**A:** CLI. Keep it simple.

---

**Q: Should LangSmith tracing be enabled from the start?**
> Recommendation: Yes — set `LANGCHAIN_TRACING_V2=true` in `.env` and load dotenv before all LangChain imports. It's free and gives visibility into every LLM call across all agents.

**A:** Yes, enable LangSmith from the beginning. Project name: `research-assistant`.

---

**Q: What should the README cover?**
> Recommendation: Tech stack, project structure, full agent flow diagram, state schema, routing logic table, agent details, setup instructions, example conversations (clear query, ambiguous query, unknown company, multi-turn), LangSmith traceability, and limitations.

**A:** All of that. Include real example outputs from test runs and a sample LangSmith trace tree.
