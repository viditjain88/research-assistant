from dotenv import load_dotenv
load_dotenv()

import uuid
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from graph import build_graph

graph = build_graph()


def run():
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    print("\n=== Company Research Assistant ===")
    print("Ask about Apple or Tesla. Type 'quit' to exit.\n")

    while True:
        user_input = input("You: ").strip()
        if not user_input or user_input.lower() in ("quit", "exit"):
            print("Goodbye.")
            break

        initial_state = {
            "query": user_input,
            "messages": [HumanMessage(content=user_input)],
            "research_attempts": 0,
        }

        result = graph.invoke(initial_state, config)

        # handle interrupt loop (clarity needs clarification)
        while result is not None and "__interrupt__" in result:
            interrupt_val = result["__interrupt__"]
            question = interrupt_val[0].value if interrupt_val else "Which company are you asking about?"
            print(f"\nAgent: {question}")
            clarification = input("You: ").strip()
            result = graph.invoke(Command(resume=clarification), config)

        answer = result.get("final_response", "")
        if answer:
            print(f"\nAssistant: {answer}\n")
        else:
            print("\nAssistant: [No response generated]\n")


if __name__ == "__main__":
    run()
