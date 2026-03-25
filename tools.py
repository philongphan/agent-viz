# tools.py — tool definitions, schemas, registry, and execution helpers

import json
import shutil
from functools import lru_cache
from pathlib import Path
from typing import Any

from azure_ocr_client import get_azure_ocr_data  # assumed external module

from llm import DEPLOYMENT, client


# -----------------------------------------------------------------------------
# Tool implementations
# -----------------------------------------------------------------------------


def list_files(path: str) -> list[str]:
    return [
        str(entry)
        for entry in sorted(Path(path).iterdir(), key=lambda p: p.name.lower())
    ]


def read_file(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def archive_file(file: str, new_file_name: str, document_type: str) -> str:
    dest = Path(document_type) / new_file_name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(file, str(dest))
    return str(dest)


def upload_document(file: str, document_type: str) -> None:
    pass  # TODO: replace with real upload logic


@lru_cache()
def azure_ocr(file_path: str, model: str = "prebuilt-read") -> str:
    result, _ = get_azure_ocr_data(file_path)
    return result.content


@lru_cache()
def extract_data(file_path: str) -> dict:
    "Assume that there is already an implementation"
    return {"first_name": "Max", "last_name": "Mustermann"}


def image_analyzer(file_path: str, prompt: str) -> str:
    return "TODO: replace with image-capable model call"


def enter_data(data: str, platform: str) -> str:
    "Mocked function"
    return "Data successful entered."


def validate_data(data: str, platform: str) -> str:
    "Mocked function"
    return "Data successfully validated."


def get_data(first_name: str, last_name: str, platform: str) -> dict:
    "Mocked function for data request"
    return {}


def classify_document(document_types: list[str], text: str) -> str:
    """
    Runs an LLM call to classify `text` into one of the provided `document_types`.
    Returns the matched document type as a plain string.
    """
    types_str = ", ".join(document_types)
    response = client.chat.completions.create(
        model=DEPLOYMENT,
        temperature=0,
        messages=[
            {
                "role": "system",
                "content": (
                    f"You are a document classifier. "
                    f"Classify the document into exactly one of the following types: {types_str}. "
                    f"Respond with only the document type, nothing else."
                ),
            },
            {"role": "user", "content": text},
        ],
    )
    return response.choices[0].message.content.strip()


def validate_document(ruleset: str, text: str, ground_truth: dict) -> list[dict]:
    """
    Runs an LLM call to validate `text` against `ruleset` and `ground_truth`.

    - For each field in `ground_truth`, the LLM checks whether the value found in
      the document matches the expected value.
    - For any other rules in `ruleset` (e.g. language check), the LLM validates
      them independently from the document content.

    Returns a list of {"name": str, "status": "success" | "failed"} dicts.
    """
    ground_truth_str = json.dumps(ground_truth, indent=2, ensure_ascii=False)

    response = client.chat.completions.create(
        model=DEPLOYMENT,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a document validation assistant. "
                    "You will be given a ruleset, a document text, and a ground truth dictionary. "
                    "Your task:\n"
                    "1. For each field in the ground truth, check whether the document contains "
                    "a matching value. Report the field name and whether it matches.\n"
                    "2. For any additional rules in the ruleset not covered by ground truth fields "
                    "(e.g. language, format), validate them against the document independently.\n"
                    'Respond with a JSON object: {"checks": [{"name": "<check name>", "status": "success" | "failed"}, ...]}'
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Ruleset:\n{ruleset}\n\n"
                    f"Document text:\n{text}\n\n"
                    f"Ground truth:\n{ground_truth_str}"
                ),
            },
        ],
    )

    data = json.loads(response.choices[0].message.content)
    return data.get("checks", [])


TOOL_REGISTRY = {
    "list_files": list_files,
    "read_file": read_file,
    "archive_file": archive_file,
    "upload_document": upload_document,
    "azure_ocr": azure_ocr,
    "extract_data": extract_data,
    "image_analyzer": image_analyzer,
    "enter_data": enter_data,
    "validate_data": validate_data,
    "get_data": get_data,
    "classify_document": classify_document,
    "validate_document": validate_document,
}


# -----------------------------------------------------------------------------
# Tool schemas
# -----------------------------------------------------------------------------


def tool_schema(
    name: str, description: str, properties: dict[str, Any], required: list[str]
) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    tool_schema(
        "list_files",
        "List all files inside a directory.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    tool_schema(
        "read_file",
        "Read a UTF-8 text file and return its content.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    tool_schema(
        "archive_file",
        "Move a file into an archive directory under the given document type.",
        {
            "file": {"type": "string"},
            "new_file_name": {"type": "string"},
            "document_type": {"type": "string"},
        },
        ["file", "new_file_name", "document_type"],
    ),
    tool_schema(
        "upload_document",
        "Upload a document to a target system.",
        {
            "file": {"type": "string"},
            "document_type": {"type": "string"},
        },
        ["file", "document_type"],
    ),
    tool_schema(
        "azure_ocr",
        "Run OCR on a file and return extracted text.",
        {
            "file_path": {"type": "string"},
            "model": {"type": "string"},
        },
        ["file_path"],
    ),
    tool_schema(
        "extract_data",
        "Extract structured data from a file.",
        {"file_path": {"type": "string"}},
        ["file_path"],
    ),
    tool_schema(
        "image_analyzer",
        "Analyze an image with a prompt.",
        {
            "file_path": {"type": "string"},
            "prompt": {"type": "string"},
        },
        ["file_path", "prompt"],
    ),
    tool_schema(
        "enter_data",
        "Submit data to a platform.",
        {
            "data": {"type": "string"},
            "platform": {"type": "string"},
        },
        ["data", "platform"],
    ),
    tool_schema(
        "validate_data",
        "Validate data against a platform.",
        {
            "data": {"type": "string"},
            "platform": {"type": "string"},
        },
        ["data", "platform"],
    ),
    tool_schema(
        "get_data",
        "Look up data by first name and last name in a platform.",
        {
            "first_name": {"type": "string"},
            "last_name": {"type": "string"},
            "platform": {"type": "string"},
        },
        ["first_name", "last_name", "platform"],
    ),
    tool_schema(
        "classify_document",
        "Classify a document into one of the provided document types using an LLM.",
        {
            "document_types": {
                "type": "array",
                "items": {"type": "string"},
                "description": "List of valid document type strings to classify into.",
            },
            "text": {
                "type": "string",
                "description": "The extracted text content of the document.",
            },
        },
        ["document_types", "text"],
    ),
    tool_schema(
        "validate_document",
        (
            "Validate a document's content against a ruleset and a ground truth dictionary. "
            "Returns a list of named checks, each marked as success or failed."
        ),
        {
            "ruleset": {
                "type": "string",
                "description": "Text describing the validation rules to apply.",
            },
            "text": {
                "type": "string",
                "description": "The extracted text content of the document.",
            },
            "ground_truth": {
                "type": "object",
                "description": "Field-value pairs used as the expected reference (e.g. from a platform lookup).",
            },
        },
        ["ruleset", "text", "ground_truth"],
    ),
]


# -----------------------------------------------------------------------------
# Tool execution helpers
# -----------------------------------------------------------------------------


def execute_tool_call(tool_call) -> tuple[Any, dict[str, Any]]:
    tool_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments or "{}")

    try:
        result = TOOL_REGISTRY[tool_name](**arguments)
        status = "success"
    except Exception as exc:
        result = {"error": str(exc)}
        status = "failed"

    if tool_name == "classify_document" and status == "success":
        item = {
            "type": "classification",
            "label": "Classification",
            "document_class": result,
        }
    elif tool_name == "validate_document" and status == "success":
        item = {
            "type": "validation",
            "label": "Data validation",
            "checks": result,
        }
    else:
        item = {
            "type": "tool",
            "name": tool_name,
            "status": status,
            "arguments": arguments,
            "result": result,
        }

    return result, item


def run_tool_calls(tool_calls) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    items, tool_messages = [], []

    for tool_call in tool_calls:
        result, item = execute_tool_call(tool_call)
        items.append(item)
        tool_messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": tool_call.function.name,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )

    return items, tool_messages
