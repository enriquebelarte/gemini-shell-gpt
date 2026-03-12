from datetime import datetime

import typer
from typer.testing import CliRunner

from sgpt import main
from sgpt.config import cfg

runner = CliRunner()
app = typer.Typer()
app.command()(main)


class MockChunk:
    def __init__(self, text):
        self.text = text
        self.function_calls = None

def mock_comp(tokens_string):
    return [MockChunk(token) for token in tokens_string]


def cmd_args(prompt="", **kwargs):
    arguments = [prompt]
    for key, value in kwargs.items():
        arguments.append(key)
        if isinstance(value, bool):
            continue
        arguments.append(value)
    arguments.append("--no-cache")
    arguments.append("--no-functions")
    return arguments


def comp_args(role, prompt, **kwargs):
    # This was used to match kwargs to openai's create()
    # Now it matches kwargs to genai's generate_content_stream()
    messages = kwargs.get("messages")
    if messages is None:
        messages = [
            {"role": "system", "content": role.role},
            {"role": "user", "content": prompt},
        ]
    
    # We will just return the most important arguments for assertions
    return {
        "messages": messages,
        "model": kwargs.get("model", cfg.get("DEFAULT_MODEL")),
        "temperature": kwargs.get("temperature", 0.0),
        "top_p": kwargs.get("top_p", 1.0),
    }
