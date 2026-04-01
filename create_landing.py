# create_landing.py — scans an output directory and generates an HTML landing page
# with a table linking each document to its conversation and pipeline HTML views.

import argparse
from html import escape
from pathlib import Path


# -----------------------------------------------------------------------------
# Discovery
# -----------------------------------------------------------------------------


def discover_documents(output_dir: Path) -> list[str]:
    """Return sorted document names found by scanning for *_conversation.html files."""
    names = []
    for f in output_dir.glob("*_conversation.html"):
        name = f.stem.removesuffix("_conversation")
        if name:
            names.append(name)
    return sorted(names)


# -----------------------------------------------------------------------------
# HTML generation
# -----------------------------------------------------------------------------


def render_landing(documents: list[str]) -> str:
    if documents:
        rows_html = "".join(_render_row(name) for name in documents)
        table_html = f"""
        <table>
          <thead>
            <tr>
              <th>Document</th>
              <th>Conversation</th>
              <th>Pipeline</th>
            </tr>
          </thead>
          <tbody>
            {rows_html}
          </tbody>
        </table>
        """
    else:
        table_html = '<div class="empty">No documents found.</div>'

    count = len(documents)
    subtitle = f"{count} document{'s' if count != 1 else ''} found"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Agent runs</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    body {{
      font-family: Arial, sans-serif;
      background: #f7f6f2;
      color: #28251d;
      min-height: 100dvh;
      padding: 40px 16px 64px;
    }}

    .page {{
      max-width: 860px;
      margin: 0 auto;
    }}

    .header {{
      margin-bottom: 32px;
    }}

    h1 {{
      font-size: 24px;
      font-weight: 700;
      margin-bottom: 4px;
    }}

    .subtitle {{
      font-size: 13px;
      color: #7a7974;
    }}

    table {{
      width: 100%;
      border-collapse: collapse;
      background: #ffffff;
      border: 1px solid #dcd9d5;
    }}

    thead {{
      background: #f3f0ec;
    }}

    th {{
      text-align: left;
      font-size: 12px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: #7a7974;
      padding: 12px 16px;
      border-bottom: 1px solid #dcd9d5;
    }}

    td {{
      padding: 12px 16px;
      font-size: 14px;
      border-bottom: 1px solid #edeae5;
      vertical-align: middle;
    }}

    tr:last-child td {{
      border-bottom: none;
    }}

    tr:hover td {{
      background: #faf9f7;
    }}

    .doc-name {{
      font-weight: 600;
      color: #28251d;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 13px;
    }}

    .link-btn {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 5px 12px;
      font-size: 13px;
      font-weight: 600;
      text-decoration: none;
      transition: background 160ms ease, color 160ms ease;
    }}

    .link-btn.conversation {{
      background: #eaf3f8;
      color: #006494;
      border: 1px solid #c6d8e4;
    }}

    .link-btn.conversation:hover {{
      background: #d4eaf5;
    }}

    .link-btn.pipeline {{
      background: #eaf8ee;
      color: #437a22;
      border: 1px solid #d4dfcc;
    }}

    .link-btn.pipeline:hover {{
      background: #d4f0db;
    }}

    .link-btn.missing {{
      background: #f5f5f5;
      color: #bab9b4;
      border: 1px solid #e5e5e5;
      cursor: default;
      pointer-events: none;
    }}

    .empty {{
      background: #fff;
      border: 1px solid #dcd9d5;
      padding: 48px 24px;
      text-align: center;
      color: #7a7974;
      font-size: 14px;
    }}

    @media (max-width: 600px) {{
      th, td {{ padding: 10px 12px; }}
      .link-btn {{ padding: 5px 10px; font-size: 12px; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <div class="header">
      <h1>Agent runs</h1>
      <div class="subtitle">{escape(subtitle)}</div>
    </div>

    {table_html}
  </div>
</body>
</html>
"""


def _render_row(name: str) -> str:
    conv_file = f"{name}_conversation.html"
    pipe_file = f"{name}_pipeline.html"

    conv_html = (
        f'<a class="link-btn conversation" href="{escape(conv_file)}">Conversation</a>'
    )
    pipe_html = f'<a class="link-btn pipeline" href="{escape(pipe_file)}">Pipeline</a>'

    return f"""
            <tr>
              <td><span class="doc-name">{escape(name)}</span></td>
              <td>{conv_html}</td>
              <td>{pipe_html}</td>
            </tr>
    """


# -----------------------------------------------------------------------------
# CLI
# -----------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate an HTML landing page listing all agent run documents."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        default="./output",
        metavar="DIR",
        help="Directory to scan for *_conversation.html files (default: ./output)",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="OUTPUT",
        help=("Path for the generated landing page " "(default: <DIR>/index.html)"),
    )
    return parser


if __name__ == "__main__":
    parser = build_arg_parser()
    args = parser.parse_args()

    output_dir = Path(args.directory)
    output_path = Path(args.output) if args.output else output_dir / "index.html"

    documents = discover_documents(output_dir)
    html = render_landing(documents)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(html, encoding="utf-8")

    print(f"Wrote {output_path} ({len(documents)} document(s))")
