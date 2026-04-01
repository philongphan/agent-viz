# render_pipeline.py — renders agent state dict to a standalone HTML pipeline view

import argparse
import json
from html import escape
from pathlib import Path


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
    flow_html = render_flow(turns)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <style>
    * {{
      box-sizing: border-box;
    }}

    body {{
      margin: 0;
      font-family: Arial, sans-serif;
      background: #ffffff;
      color: #222;
    }}

    .page {{
      padding: 24px;
    }}

    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 20px;
      gap: 16px;
      flex-wrap: wrap;
    }}

    .topbar h1 {{
      margin: 0;
      font-size: 24px;
      font-weight: 600;
    }}

    .stats {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .stat {{
      padding: 6px 12px;
      border: 1px solid #ddd;
      border-radius: 999px;
      background: #fff;
      font-size: 13px;
    }}

    .stat.success {{
      background: #eaf8ee;
      color: #1f8f46;
      border-color: #bfe7cb;
    }}

    .stat.failed {{
      background: #fdecec;
      color: #c63b3b;
      border-color: #efc2c2;
    }}

    .flow {{
      display: flex;
      gap: 16px;
      overflow-x: auto;
      padding-bottom: 10px;
      align-items: flex-start;
    }}

    .turn {{
      min-width: 340px;
      background: #fff;
      border: 1px solid #e3e3e3;
      border-radius: 16px;
      overflow: hidden;
      flex-shrink: 0;
    }}

    .turn-header {{
      padding: 16px 18px 12px;
      border-bottom: 1px solid #eee;
    }}

    .turn-label {{
      font-size: 12px;
      color: #777;
      font-weight: 700;
      letter-spacing: 0.04em;
      text-transform: uppercase;
      margin-bottom: 6px;
    }}

    .turn-title {{
      font-size: 16px;
      font-weight: 600;
      margin: 0;
    }}

    .turn-body {{
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}

    .file-box,
    .classification-box {{
      border: 1px solid #e5e5e5;
      border-radius: 14px;
      background: #fff;
      padding: 16px;
    }}

    .classification-box {{
      border-color: #e7e2f8;
      background: #fbfaff;
    }}

    .file-label {{
      font-size: 12px;
      color: #777;
      font-weight: 700;
      text-transform: uppercase;
      margin-bottom: 8px;
    }}

    .file-name {{
      font-size: 15px;
      line-height: 1.4;
      word-break: break-word;
    }}

    .classification-line {{
      line-height: 1.5;
      word-break: break-word;
    }}

    .classification-key {{
      color: #666;
      font-weight: 700;
      margin-right: 6px;
    }}

    .classification-value {{
      color: #222;
    }}

    .tool-box {{
      border: 1px solid #e5e5e5;
      border-radius: 14px;
      background: #fff;
      overflow: hidden;
    }}

    .tool-box.success {{
      border-color: #cfead7;
      background: #fcfffd;
    }}

    .tool-box.failed {{
      border-color: #efcaca;
      background: #fffdfd;
    }}

    .tool-summary {{
      list-style: none;
      cursor: pointer;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      padding: 14px;
    }}

    .tool-summary::-webkit-details-marker {{
      display: none;
    }}

    .tool-summary-left {{
      min-width: 0;
    }}

    .tool-summary-right {{
      display: flex;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
    }}

    .tool-name {{
      font-size: 15px;
      font-weight: 600;
      word-break: break-word;
    }}

    .status {{
      font-size: 12px;
      font-weight: 700;
      border-radius: 999px;
      padding: 6px 10px;
      white-space: nowrap;
      border: 1px solid transparent;
    }}

    .status.success {{
      color: #1f8f46;
      background: #eaf8ee;
      border-color: #bfe7cb;
    }}

    .status.failed {{
      color: #c63b3b;
      background: #fdecec;
      border-color: #efc2c2;
    }}

    .chevron {{
      color: #888;
      font-size: 12px;
      transition: transform 0.18s ease;
    }}

    .tool-box[open] .chevron {{
      transform: rotate(90deg);
    }}

    .tool-box[open] .tool-summary {{
      border-bottom: 1px solid #ececec;
    }}

    .tool-content {{
      padding: 14px;
    }}

    .section-title {{
      font-size: 12px;
      font-weight: 700;
      color: #666;
      text-transform: uppercase;
      margin: 12px 0 6px;
    }}

    .section-title:first-child {{
      margin-top: 0;
    }}

    pre {{
      margin: 0;
      padding: 12px;
      border: 1px solid #ececec;
      border-radius: 10px;
      background: #fafafa;
      font-size: 12px;
      line-height: 1.45;
      overflow: auto;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    }}

    .check-box {{
      border: 1px solid #e5e5e5;
      border-radius: 12px;
      background: #fff;
      padding: 12px 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      margin-top: 8px;
    }}

    .check-box:first-of-type {{
      margin-top: 0;
    }}

    .check-name {{
      font-size: 14px;
    }}

    .check-mark {{
      width: 22px;
      height: 22px;
      border-radius: 50%;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      font-size: 12px;
      font-weight: 700;
      flex-shrink: 0;
    }}

    .check-mark.success {{
      background: #eaf8ee;
      color: #1f8f46;
      border: 1px solid #bfe7cb;
    }}

    .check-mark.failed {{
      background: #fdecec;
      color: #c63b3b;
      border: 1px solid #efc2c2;
    }}

    .arrow {{
      align-self: flex-start;
      color: #999;
      font-size: 22px;
      padding-top: 90px;
      flex-shrink: 0;
    }}

    @media (max-width: 900px) {{
      .turn {{
        min-width: 300px;
      }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <div class="topbar">
      <h1>{title}</h1>
      {render_stats(stats)}
    </div>

    <div class="flow">
      {flow_html}
    </div>
  </div>
</body>
</html>
"""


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
