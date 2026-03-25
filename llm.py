# llm.py — shared Azure OpenAI client and deployment config

import os

from openai import AzureOpenAI

client = AzureOpenAI(
    azure_endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2025-03-01-preview"),
)

DEPLOYMENT = os.environ["AZURE_OPENAI_DEPLOYMENT"]
