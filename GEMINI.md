# Gemini Project Configuration

## Project Overview

This project is a Python-based bot designed to operate on platforms like Mattermost and potentially Tchap. It integrates with several external services to provide its functionality, including Large Language Models (LLMs), Matomo for analytics, and Grist for data management. The bot's architecture is plugin-based, making it extensible.

## Core Technologies

- **Language:** Python
- **Bot Platforms:** Mattermost (primary), Tchap (secondary/in development)
- **Core Integrations:**
    - **LLMs:** Used for advanced reasoning and response generation, likely utilizing a Retrieval-Augmented Generation (RAG) pattern.
    - **Matomo:** Integrated for analytics tracking.
    - **Grist:** Used for data access and manipulation from Grist spreadsheets.
    - **Abrege:** A URL shortening or text summarization service.

## Directory Structure

- `services/bots/mattermost/`: Contains the main application logic for the Mattermost bot.
    - `services/bots/mattermost/plugins/`: Houses the core features as individual plugins (e.g., `matomo.py`, `grist.py`, `abrege.py`). This is the primary location for adding new, self-contained functionalities.
    - `services/bots/mattermost/registry/`: Manages the registration and loading of plugins and tools.
- `clients/`: Contains the API client libraries for interacting with external services like Matomo and Grist.
- `commands/`: Defines the bot commands that users can invoke. New commands should be registered here.
- `src/`: Appears to hold shared source code, including a more detailed Grist client and agent-related logic.
- `tools/`: Contains shared utilities and base classes for tools the bot can use, such as date functions, search, and the RAG implementation for the LLM.
- `tests/`: Contains unit and integration tests for the project.

## Development Conventions

- **New Features:** When adding a new feature that integrates with an external service, first create a client in `clients/`, then implement the core logic as a plugin in `services/bots/mattermost/plugins/`.
- **Commands:** Expose new functionality to users by adding a command in the `commands/registry/`.
- **Testing:** All new features and bug fixes should be accompanied by tests in the `tests/` directory.
- **Dependencies:** Project dependencies are managed via `pyproject.toml` and `uv.lock`.
