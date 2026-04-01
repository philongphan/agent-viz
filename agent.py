# agent.py — Azure OpenAI agent loop, state management, and message helpers

import argparse
import json
import logging
from pathlib import Path
from typing import Any

from llm import DEPLOYMENT, client
from tools import TOOLS, run_tool_calls

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are an agent that can inspect files, extract information, compare platform data,
submit data, archive files, and upload documents.

Rules:
- Before calling any tool, first write exactly one short sentence summarizing your intent.
- Use tools when needed.
- Ask a clarifying question if required arguments are missing.
- Avoid destructive actions unless the user clearly asked for them.
- Prefer concise answers.
""".strip()


# -----------------------------------------------------------------------------
# State helpers
# -----------------------------------------------------------------------------


def build_state(
    title: str,
    system_prompt: str,
    available_tools: list[str],
    user_prompt: str,
    input_file: str | None = None,
) -> dict[str, Any]:
    turns = []
    if input_file:
        turns.append(
            {
                "label": "Turn 1",
                "title": "Input",
                "items": [{"type": "file", "label": "Input file", "name": input_file}],
            }
        )
    return {
        "title": title,
        "system_prompt": system_prompt,
        "available_tools": available_tools,
        "user_prompt": user_prompt,
        "turns": turns,
        "conversation": [],
    }


def add_tool_turn(
    state: dict[str, Any], turn_number: int, items: list[dict[str, Any]]
) -> None:
    state["turns"].append(
        {
            "label": f"Turn {turn_number}",
            "title": "Tool execution",  # TODO: ideally need an LLM call to define the (brief) title
            "items": items,
        }
    )


def finalize_state(
    state: dict[str, Any], final_answer: str, total_tokens: int
) -> dict[str, Any]:
    tool_items = [
        i for t in state["turns"] for i in t.get("items", []) if i.get("type") == "tool"
    ]
    state["final_answer"] = final_answer
    state["stats"] = {
        "turns": len(state["turns"]),
        "tools": len(tool_items),
        "success": sum(1 for i in tool_items if i.get("status") == "success"),
        "failure": sum(1 for i in tool_items if i.get("status") == "failed"),
        "total_tokens": total_tokens,
    }
    return state


# -----------------------------------------------------------------------------
# Agent loop
# -----------------------------------------------------------------------------


def run_agent(
    input_file: str,
    guideline: str,
    title: str = "Agent run",
    max_steps: int = 8,
) -> dict[str, Any]:
    user_prompt = (
        f"Process the file {input_file} according to our guidelines:\n{guideline}"
    )

    available_tools = [t["function"]["name"] for t in TOOLS]

    state = build_state(
        title=title,
        system_prompt=SYSTEM_PROMPT,
        available_tools=available_tools,
        user_prompt=user_prompt,
        input_file=input_file,
    )
    state["conversation"].append({"role": "user", "content": user_prompt})

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    next_turn_number = len(state["turns"]) + 1
    total_tokens = 0

    for step_index in range(max_steps):
        response = client.chat.completions.create(
            model=DEPLOYMENT,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        total_tokens += response.usage.total_tokens if response.usage else 0

        assistant_message = response.choices[0].message
        messages.append(assistant_message)

        assistant_content = assistant_message.content or ""
        if assistant_content:
            state["conversation"].append(
                {"role": "assistant", "content": assistant_content.strip()}
            )

        tool_calls = assistant_message.tool_calls or []
        if not tool_calls:
            return finalize_state(state, assistant_content, total_tokens)

        turn_number = next_turn_number + step_index
        for tool_call in tool_calls:
            logger.info("Turn %d | tool: %s", turn_number, tool_call.function.name)

        items, tool_messages = run_tool_calls(tool_calls)
        add_tool_turn(state, turn_number=turn_number, items=items)

        for item in items:
            item_type = item.get("type")
            if item_type == "classification":
                state["conversation"].append(
                    {
                        "role": "classification",
                        "label": item["label"],
                        "document_class": item["document_class"],
                    }
                )
            elif item_type == "validation":
                state["conversation"].append(
                    {
                        "role": "validation",
                        "label": item["label"],
                        "checks": item["checks"],
                    }
                )
            else:
                state["conversation"].append(
                    {
                        "role": "tool",
                        "name": item["name"],
                        "status": item["status"],
                        "arguments": item["arguments"],
                        "result": item["result"],
                    }
                )

        messages.extend(tool_messages)

    return finalize_state(state, "Stopped because max_steps was reached.", total_tokens)


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )

    parser = argparse.ArgumentParser(description="Run the document processing agent.")
    parser.add_argument("--file", required=True, help="Path to the file to process.")
    parser.add_argument(
        "--guideline", required=True, help="Path to the guideline .md file."
    )
    parser.add_argument(
        "--output",
        default="./output/state.json",
        help="Path for the output state JSON (default: ./output/state.json).",
    )
    args = parser.parse_args()

    guideline_text = Path(args.guideline).read_text(encoding="utf-8")

    state = run_agent(
        input_file=args.file,
        guideline=guideline_text,
        title=Path(args.file).stem,
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    logger.info("Wrote state to %s", output_path)
