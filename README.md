# Document archival flow

Runs a document processing agent and renders the result as an HTML conversation view.

## Requirements

Environment variables need to be stored in `.env` in this module folder. Run terminal with current folder as root.

## Usage

### 1. Run the agent

Process a document file using a guideline:

```bash
python agent.py --file incoming/document.pdf --guideline skills/guidelines.md
```

This writes the agent state to `./output/state.json` by default.

**Arguments:**

| Argument      | Required | Description                                                     |
|---------------|----------|-----------------------------------------------------------------|
| `--file`      | yes      | Path to the document file to process                            |
| `--guideline` | yes      | Path to the guideline `.md` file                                |
| `--output`    | no       | Output path for the state JSON (default: `./output/state.json`) |


### 2. Render the pipeline view

```bash
python render_pipeline.py
```

Reads `state.json` and writes `./output/pipeline.html`.

### 3. Render the conversation view

```bash
python render_chat.py
```

Reads `state.json` and writes `./output/conversation.html`.

### 4. Generate the landing page

```bash
python create_landing.py
```

Scans `./output/` for `*_conversation.html` files and writes `./output/index.html` — a table linking each document to its conversation and pipeline views.

**Arguments:**

| Argument        | Required | Description                                                              |
|-----------------|----------|--------------------------------------------------------------------------|
| `directory`     | no       | Directory to scan for documents (default: `./output`)                    |
| `-o` / `--output` | no     | Output path for the landing page (default: `<directory>/index.html`)     |

## File overview

| File                 | Description                                          |
|----------------------|------------------------------------------------------|
| `agent.py`           | Agent loop and CLI entry point                       |
| `tools.py`           | Tool implementations and schemas                     |
| `llm.py`             | Shared Azure OpenAI client                           |
| `render_pipeline.py` | Renders the turn pipeline as HTML                    |
| `render_chat.py`     | Renders the full conversation as HTML                |
| `create_landing.py`  | Generates an HTML index page linking all agent runs  |
