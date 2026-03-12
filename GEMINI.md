# ShellGPT

## Project Overview
ShellGPT is a command-line productivity tool powered by large language models (LLMs). It brings AI capabilities directly into the terminal, allowing users to streamline the generation of shell commands, code snippets, and documentation without leaving their workspace. 

**Key Features:**
* **Shell Commands:** Generates OS-aware and shell-aware commands and can execute them interactively or via shell integration.
* **Code Generation:** Capable of outputting pure code, which can be easily redirected or piped.
* **Chat & REPL Modes:** Supports maintaining conversational context across multiple turns, including an interactive Read-Eval-Print Loop (REPL).
* **Function Calling:** Supports LLM function execution (e.g., running shell commands autonomously when permitted) via customizable Python functions.
* **Roles:** Users can define custom system roles for the GPT model to tailor its behavior.
* **Backend Flexibility:** Defaults to OpenAI API (`gpt-4o`) but can be configured to use local or alternative models (e.g., via Ollama and `litellm`).

**Architecture & Technologies:**
* Written in Python (>=3.10).
* Core dependencies include `openai`, `typer` (for CLI structure), `rich` (for terminal formatting), `prompt_toolkit` (for REPL and interactions).
* Managed with `hatchling` as the build system.

## Building and Running

**Installation:**
The project uses `pyproject.toml` for dependency management. For local development, it is recommended to install the project in an editable mode along with development and test dependencies.
```shell
pip install -e .[dev,test,litellm]
```

**Running the Application:**
Once installed, the CLI tool is available via the `sgpt` command.
```shell
sgpt "Hello, World!"
```

**Testing:**
Tests are written using `pytest`. A helper script is available:
```shell
./scripts/test.sh
```

## Development Conventions

**Code Style & Linting:**
The project strictly enforces code quality and formatting. Before submitting changes or pull requests, ensure your code adheres to these standards:
* **Formatting:** Managed by `black` and `isort` (with the `black` profile).
* **Linting:** Checked by `ruff` and `codespell`.
* **Type Checking:** Strict type checking is enforced via `mypy` (excluding the `llm_functions` directory).

You can automatically format the codebase and run linters using the provided scripts:
* **Format code:** `./scripts/format.sh`
* **Run linters:** `./scripts/lint.sh`

**Contribution Guidelines:**
* Always ensure that your code passes all linting, formatting, and tests by running `./scripts/lint.sh` and `./scripts/test.sh` before committing.
* Follow the existing modular structure, particularly when extending `sgpt` handlers or `llm_functions`.
