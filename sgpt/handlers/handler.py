import json
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional

from google import genai
from google.genai import types

from ..cache import Cache
from ..config import cfg
from ..function import get_function
from ..printer import MarkdownPrinter, Printer, TextPrinter
from ..role import DefaultRoles, SystemRole

client = genai.Client(api_key=cfg.get("GEMINI_API_KEY"))

class Handler:
    cache = Cache(int(cfg.get("CACHE_LENGTH")), Path(cfg.get("CACHE_PATH")))

    def __init__(self, role: SystemRole, markdown: bool) -> None:
        self.role = role
        self.timeout = int(cfg.get("REQUEST_TIMEOUT"))

        self.markdown = "APPLY MARKDOWN" in self.role.role and markdown
        self.code_theme, self.color = cfg.get("CODE_THEME"), cfg.get("DEFAULT_COLOR")

    @property
    def printer(self) -> Printer:
        return (
            MarkdownPrinter(self.code_theme)
            if self.markdown
            else TextPrinter(self.color)
        )

    def make_messages(self, prompt: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def handle_function_call(
        self,
        messages: List[Dict[str, Any]],
        name: str,
        arguments: Dict[str, Any],
    ) -> Generator[str, None, None]:
        # Add assistant message with tool call
        messages.append(
            {
                "role": "model",
                "tool_calls": [{"name": name, "arguments": arguments}],
            }
        )

        if messages and messages[-1].get("role") in ("model", "assistant"):
            yield "\n"

        joined_args = ", ".join(f'{k}="{v}"' for k, v in arguments.items())
        yield f"> @FunctionCall `{name}({joined_args})` \n\n"

        result = get_function(name)(**arguments)
        if cfg.get("SHOW_FUNCTIONS_OUTPUT") == "true":
            yield f"```text\n{result}\n```\n"

        # Add tool response message
        messages.append(
            {
                "role": "tool",
                "name": name,
                "content": result
            }
        )

    def _convert_messages_to_contents(self, messages: List[Dict[str, Any]]) -> List[types.Content]:
        contents = []
        for msg in messages:
            role = msg.get("role")
            if role == "system":
                continue
            elif role == "user":
                contents.append(types.Content(role="user", parts=[types.Part.from_text(text=msg["content"])]))
            elif role in ("assistant", "model"):
                if "tool_calls" in msg:
                    parts = []
                    for tc in msg["tool_calls"]:
                        parts.append(types.Part.from_function_call(name=tc["name"], args=tc["arguments"]))
                    contents.append(types.Content(role="model", parts=parts))
                else:
                    contents.append(types.Content(role="model", parts=[types.Part.from_text(text=msg["content"])]))
            elif role == "tool":
                contents.append(types.Content(
                    role="user",
                    parts=[types.Part.from_function_response(name=msg["name"], response={"result": msg["content"]})]
                ))
        return contents

    def _extract_system_instruction(self, messages: List[Dict[str, Any]]) -> Optional[str]:
        for msg in messages:
            if msg.get("role") == "system":
                return msg["content"]
        return None

    @cache
    def get_completion(
        self,
        model: str,
        temperature: float,
        top_p: float,
        messages: List[Dict[str, Any]],
        functions: Optional[List[Dict[str, Any]]],
    ) -> Generator[str, None, None]:
        is_shell_role = self.role.name == DefaultRoles.SHELL.value
        is_code_role = self.role.name == DefaultRoles.CODE.value
        is_dsc_shell_role = self.role.name == DefaultRoles.DESCRIBE_SHELL.value
        if is_shell_role or is_code_role or is_dsc_shell_role:
            functions = None

        tools = None
        if functions:
            tools = [types.Tool(function_declarations=[
                types.FunctionDeclaration(**func) for func in functions
            ])]

        system_instruction = self._extract_system_instruction(messages)
        contents = self._convert_messages_to_contents(messages)

        config = types.GenerateContentConfig(
            temperature=temperature,
            top_p=top_p,
            tools=tools,
            system_instruction=system_instruction,
        )

        response_stream = client.models.generate_content_stream(
            model=model,
            contents=contents,
            config=config,
        )

        try:
            for chunk in response_stream:
                if chunk.function_calls:
                    for function_call in chunk.function_calls:
                        yield from self.handle_function_call(
                            messages,
                            function_call.name,
                            function_call.args
                        )
                    yield from self.get_completion(
                        model=model,
                        temperature=temperature,
                        top_p=top_p,
                        messages=messages,
                        functions=functions,
                        caching=False,
                    )
                    return
                if chunk.text:
                    yield chunk.text
        except KeyboardInterrupt:
            pass

    def handle(
        self,
        prompt: str,
        model: str,
        temperature: float,
        top_p: float,
        caching: bool,
        functions: Optional[List[Dict[str, Any]]] = None,
        **kwargs: Any,
    ) -> str:
        disable_stream = cfg.get("DISABLE_STREAMING") == "true"
        messages = self.make_messages(prompt.strip())
        generator = self.get_completion(
            model=model,
            temperature=temperature,
            top_p=top_p,
            messages=messages,
            functions=functions,
            caching=caching,
            **kwargs,
        )
        return self.printer(generator, not disable_stream)
