# render_chat.py — renders agent state dict to a standalone HTML conversation view

import argparse
import json
import re
from html import escape
from pathlib import Path
from string import Template

import markdown as md

_TEMPLATE_PATH = Path(__file__).parent / "chat_template.html"

# -----------------------------------------------------------------------------
# Markdown
# -----------------------------------------------------------------------------


def render_markdown(text: str) -> str:
    # Escape < so placeholder tokens like <name> are not swallowed as HTML tags
    text = text.replace("<", "&lt;")
    # Render # headers as normal-sized bold text instead of <h1>–<h6>
    text = re.sub(r"^#{1,6}\s+(.+)$", r"**\1**", text, flags=re.MULTILINE)
    return md.markdown(text, extensions=["nl2br"])


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------


def pretty_json(value):
    return escape(json.dumps(value, indent=2, ensure_ascii=False))


def state_to_events(state: dict) -> list[dict]:
    user_prompt = state.get("user_prompt")

    if state.get("conversation"):
        events = list(state["conversation"])

        # The conversation array often stores a short plain-text user message.
        # Replace it with user_prompt when available so markdown is preserved.
        if user_prompt:
            for i, event in enumerate(events):
                if event.get("role") == "user":
                    events[i] = {**event, "content": user_prompt}
                    break

        return events

    events = []

    if user_prompt:
        events.append({"role": "user", "content": user_prompt})

    for turn in state.get("turns", []):
        if turn.get("assistant_summary"):
            events.append({"role": "assistant", "content": turn["assistant_summary"]})

        for item in turn.get("items", []):
            item_type = item.get("type")

            if item_type == "file":
                events.append(
                    {
                        "role": "file",
                        "label": item.get("label", "File"),
                        "name": item.get("name", ""),
                    }
                )
            elif item_type == "tool":
                events.append(
                    {
                        "role": "tool",
                        "name": item.get("name", ""),
                        "status": item.get("status", "success"),
                        "arguments": item.get("arguments", {}),
                        "result": item.get("result", {}),
                    }
                )
            elif item_type == "validation":
                events.append(
                    {
                        "role": "validation",
                        "label": item.get("label", "Validation"),
                        "checks": item.get("checks", []),
                    }
                )
            elif item_type == "classification":
                events.append(
                    {
                        "role": "classification",
                        "label": item.get("label", "Classification"),
                        "document_class": item.get("document_class", ""),
                    }
                )

    if state.get("final_answer"):
        events.append({"role": "assistant", "content": state["final_answer"]})

    return events


# -----------------------------------------------------------------------------
# Event renderers
# -----------------------------------------------------------------------------


def render_text_message(message: dict) -> str:
    role = message["role"]
    content = render_markdown(message.get("content", ""))

    role_class = {"user": "user", "assistant": "assistant", "system": "system"}.get(
        role, "assistant"
    )
    label = role.capitalize()

    return f"""
    <div class="message-row {role_class}">
      <div class="message-bubble text-bubble {role_class}">
        <div class="message-label">{label}</div>
        <div class="message-content markdown-body">{content}</div>
      </div>
    </div>
    """


def render_file_message(message: dict) -> str:
    label = escape(message.get("label", "File"))
    name = escape(message.get("name", ""))

    return f"""
    <div class="message-row assistant">
      <div class="message-bubble file-bubble">
        <div class="message-label">{label}</div>
        <div class="message-content">{name}</div>
      </div>
    </div>
    """


def render_tool_message(message: dict) -> str:
    name = escape(message.get("name", "tool"))
    status = message.get("status", "success")
    status_label = "Success" if status == "success" else "Failed"
    open_attr = " open" if status == "failed" else ""

    return f"""
    <div class="message-row assistant">
      <details class="message-bubble tool-bubble {status}"{open_attr}>
        <summary class="tool-summary">
          <div class="tool-summary-left">
            <div class="message-label">Tool</div>
            <div class="tool-name">{name}</div>
          </div>

          <div class="tool-summary-right">
            <div class="status {status}">{status_label}</div>
            <div class="chevron">▶</div>
          </div>
        </summary>

        <div class="tool-body">
          <div class="tool-section-title">Arguments</div>
          <pre>{pretty_json(message.get("arguments", {}))}</pre>

          <div class="tool-section-title">Result</div>
          <pre>{pretty_json(message.get("result", {}))}</pre>
        </div>
      </details>
    </div>
    """


def render_validation_message(message: dict) -> str:
    label = escape(message.get("label", "Validation"))
    rows = []

    for check in message.get("checks", []):
        name = escape(check.get("name", ""))
        status = check.get("status", "success")
        mark = "✓" if status == "success" else "✕"
        rows.append(
            f"""
        <div class="validation-row">
          <div>{name}</div>
          <div class="validation-mark {status}">{mark}</div>
        </div>
        """
        )

    return f"""
    <div class="message-row assistant">
      <div class="message-bubble validation-bubble">
        <div class="message-label">{label}</div>
        {''.join(rows)}
      </div>
    </div>
    """


def render_classification_message(message: dict) -> str:
    label = escape(message.get("label", "Classification"))
    document_class = escape(message.get("document_class", ""))

    return f"""
    <div class="message-row assistant">
      <div class="message-bubble classification-bubble">
        <div class="message-label">{label}</div>
        <div class="classification-line">
          <span class="classification-key">Document class:</span>
          <span class="classification-value">{document_class}</span>
        </div>
      </div>
    </div>
    """


def render_event(message: dict) -> str:
    role = message.get("role")

    if role in {"user", "assistant", "system"}:
        return render_text_message(message)
    if role == "file":
        return render_file_message(message)
    if role == "tool":
        return render_tool_message(message)
    if role == "validation":
        return render_validation_message(message)
    if role == "classification":
        return render_classification_message(message)

    return ""


# -----------------------------------------------------------------------------
# Overview
# -----------------------------------------------------------------------------


def render_available_tool(tool) -> str:
    if isinstance(tool, str):
        return f"""
        <div class="tool-chip">
          <span class="tool-chip-name">{escape(tool)}</span>
        </div>
        """

    if isinstance(tool, dict):
        name = escape(tool.get("name", "tool"))
        description = escape(tool.get("description", ""))
        if description:
            return f"""
            <div class="tool-card">
              <div class="tool-card-name">{name}</div>
              <div class="tool-card-description">{description}</div>
            </div>
            """
        return f"""
        <div class="tool-chip">
          <span class="tool-chip-name">{name}</span>
        </div>
        """

    return ""


def render_overview(state: dict) -> str:
    system_prompt_raw = state.get("system_prompt", "")
    available_tools = state.get("available_tools", [])

    tools_html = "".join(render_available_tool(tool) for tool in available_tools)

    system_prompt_html = (
        f'<div class="system-prompt-block markdown-body">{render_markdown(system_prompt_raw)}</div>'
        if system_prompt_raw
        else '<div class="empty-note">No system prompt provided.</div>'
    )

    tools_section_html = (
        f'<div class="tools-grid">{tools_html}</div>'
        if tools_html
        else '<div class="empty-note">No tools provided.</div>'
    )

    return f"""
    <section class="overview">
      <div class="overview-card">
        <div class="overview-title">Conversation info</div>

        <div class="overview-section">
          <div class="overview-label">System prompt</div>
          {system_prompt_html}
        </div>

        <div class="overview-section">
          <div class="overview-label">Available tools</div>
          {tools_section_html}
        </div>
      </div>
    </section>
    """


# -----------------------------------------------------------------------------
# Full page
# -----------------------------------------------------------------------------


def render_chat_html(state: dict) -> str:
    title = escape(state.get("title", "Conversation"))
    overview_html = render_overview(state)
    events = state_to_events(state)
    body = "".join(render_event(event) for event in events)

    template = Template(_TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.substitute(title=title, overview_html=overview_html, body=body)


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render an agent state JSON file to a standalone HTML conversation view.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default="output/state.json",
        metavar="INPUT",
        help="Path to the JSON state file (default: output/state.json)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="OUTPUT",
        help=(
            "Path for the rendered HTML file. "
            "Defaults to the input file's directory with a .html extension "
            "(e.g. output/state.json → output/state.html)"
        ),
    )
    return parser


def resolve_output_path(input_path: str, output_arg: str | None) -> Path:
    if output_arg is not None:
        return Path(output_arg)
    p = Path(input_path)
    return p.with_suffix(".html")


if __name__ == "__main__":
    parser = build_arg_parser()
    args = parser.parse_args()

    input_path = args.input
    output_path = resolve_output_path(input_path, args.output)

    with open(input_path, "r", encoding="utf-8") as f:
        state = json.load(f)

    html = render_chat_html(state)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Wrote {output_path}")
