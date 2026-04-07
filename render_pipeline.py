# render_pipeline.py — renders agent state dict to a standalone HTML pipeline view

import argparse
import json
from html import escape
from pathlib import Path
from string import Template

_TEMPLATE_PATH = Path(__file__).parent / "pipeline_template.html"


def pretty_json(value):
    return escape(json.dumps(value, indent=2, ensure_ascii=False))


def derive_stats(turns: list[dict]) -> dict[str, int]:
    tool_items = [
        item
        for turn in turns
        for item in turn.get("items", [])
        if item.get("type") == "tool"
    ]
    return {
        "turns": len(turns),
        "tools": len(tool_items),
        "success": sum(1 for item in tool_items if item.get("status") == "success"),
        "failure": sum(1 for item in tool_items if item.get("status") == "failed"),
    }


def render_stats(stats: dict) -> str:
    return f"""
    <div class="stats">
      <div class="stat">Turns: {stats["turns"]}</div>
      <div class="stat">Tools: {stats["tools"]}</div>
      <div class="stat success">Success: {stats["success"]}</div>
      <div class="stat failed">Failure: {stats["failure"]}</div>
    </div>
    """


def render_file(item: dict) -> str:
    return f"""
    <div class="file-box">
      <div class="file-label">{escape(item.get("label", "File"))}</div>
      <div class="file-name">{escape(item.get("name", ""))}</div>
    </div>
    """


def render_tool(item: dict, turn_index: int, tool_index: int) -> str:
    status = item.get("status", "success")
    status_label = "Success" if status == "success" else "Failed"
    open_attr = " open" if status == "failed" else ""
    group_name = f"turn-{turn_index}-tools"

    return f"""
    <details class="tool-box {status}" name="{group_name}"{open_attr}>
      <summary class="tool-summary">
        <div class="tool-summary-left">
          <div class="tool-name">{escape(item.get("name", f"tool_{tool_index}"))}</div>
        </div>
        <div class="tool-summary-right">
          <div class="status {status}">{status_label}</div>
          <div class="chevron">▶</div>
        </div>
      </summary>

      <div class="tool-content">
        <div class="section-title">Arguments</div>
        <pre>{pretty_json(item.get("arguments", {}))}</pre>

        <div class="section-title">Result</div>
        <pre>{pretty_json(item.get("result", {}))}</pre>
      </div>
    </details>
    """


def render_validation(item: dict) -> str:
    checks_html = []
    for check in item.get("checks", []):
        status = check.get("status", "success")
        mark = "✓" if status == "success" else "✕"
        checks_html.append(
            f"""
        <div class="check-box">
          <div class="check-name">{escape(check.get("name", ""))}</div>
          <div class="check-mark {status}">{mark}</div>
        </div>
        """
        )
    return f"""
    <div class="file-box">
      <div class="file-label">{escape(item.get("label", "Validation"))}</div>
      {''.join(checks_html)}
    </div>
    """


def render_classification(item: dict) -> str:
    label = escape(item.get("label", "Classification"))
    document_class = escape(item.get("document_class", ""))

    return f"""
    <div class="classification-box">
      <div class="file-label">{label}</div>
      <div class="classification-line">
        <span class="classification-key">Document class:</span>
        <span class="classification-value">{document_class}</span>
      </div>
    </div>
    """


def render_item(item: dict, turn_index: int, item_index: int) -> str:
    item_type = item.get("type")
    if item_type == "file":
        return render_file(item)
    if item_type == "tool":
        return render_tool(item, turn_index, item_index)
    if item_type == "validation":
        return render_validation(item)
    if item_type == "classification":
        return render_classification(item)
    return ""


def render_turn(turn: dict, turn_index: int) -> str:
    items_html = "".join(
        render_item(item, turn_index, item_index)
        for item_index, item in enumerate(turn.get("items", []), start=1)
    )

    return f"""
    <section class="turn">
      <div class="turn-header">
        <div class="turn-label">{escape(turn.get("label", f"Turn {turn_index}"))}</div>
        <h2 class="turn-title">{escape(turn.get("title", ""))}</h2>
      </div>
      <div class="turn-body">
        {items_html}
      </div>
    </section>
    """


def render_flow(turns: list[dict]) -> str:
    parts = []
    for idx, turn in enumerate(turns, start=1):
        parts.append(render_turn(turn, idx))
        if idx < len(turns):
            parts.append('<div class="arrow">→</div>')
    return "".join(parts)


def render_pipeline_html(state: dict) -> str:
    title = escape(state.get("title", "Pipeline"))
    turns = state.get("turns", [])
    stats = state.get("stats") or derive_stats(turns)
    stats_html = render_stats(stats)
    flow_html = render_flow(turns)

    template = Template(_TEMPLATE_PATH.read_text(encoding="utf-8"))
    return template.substitute(title=title, stats_html=stats_html, flow_html=flow_html)


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render an agent state JSON file to a standalone HTML pipeline view.",
    )
    parser.add_argument(
        "--input",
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
    return Path(input_path).with_suffix(".html")


if __name__ == "__main__":
    parser = build_arg_parser()
    args = parser.parse_args()

    input_path = args.input
    output_path = resolve_output_path(input_path, args.output)

    with open(input_path, "r", encoding="utf-8") as f:
        state = json.load(f)

    html = render_pipeline_html(state)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Wrote {output_path}")
