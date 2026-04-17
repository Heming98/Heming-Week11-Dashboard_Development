# Mini-Assignment 5: AI Agent Dashboard

## System Overview
This project provides a simple Streamlit dashboard for interacting with a local AI-style agent module.  
The dashboard collects user prompts and configuration settings, sends them to `agent.py`, and displays the response with clear feedback states.

### Problem
Build a lightweight, user-friendly interface that connects a front-end dashboard to an agent backend.

### Workflow
1. User enters a query in the main panel.
2. User adjusts settings in the sidebar (`Response mode`, `Temperature`, `Max output length`).
3. On submit, the app validates input, shows a loading spinner, calls `agent.process(...)`, and renders the result.
4. The app stores recent prompt/response entries in session history for quick review.

### Key Components
- `app.py`: Streamlit UI, interaction logic, validation, feedback, and history display.
- `agent.py`: Input checks, safe error wrapping, and either a **DeepSeek API** call or an offline preview when no API key is configured.

## How to Run
1. Create and activate a Python virtual environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure DeepSeek (recommended): copy [`.env.example`](.env.example) to `.env` in the **project root** (same folder as `app.py`) and set your key:
   ```env
   DEEPSEEK_API_KEY=your_deepseek_api_key_here
   ```
   Optional overrides:
   ```env
   # Default: deepseek-chat (see DeepSeek docs for deepseek-reasoner, etc.)
   DEEPSEEK_MODEL=deepseek-chat
   # Default: https://api.deepseek.com/chat/completions
   # DEEPSEEK_API_URL=https://api.deepseek.com/chat/completions
   ```
   The app loads `.env` automatically via `python-dotenv` inside `agent.py`. **Never commit `.env`** (it is listed in `.gitignore`).
4. Start the dashboard:
   ```bash
   streamlit run app.py
   ```

## Features Implemented
- Clean dashboard structure with page title, sidebar configuration, and main content area
- Query input and configuration controls with safe defaults
- Input validation for empty queries and invalid ranges
- Submit flow with loading spinner and structured success/error feedback
- Recent history panel for the latest interactions
- Optional debug panel to inspect current runtime settings

## Design Decisions
- `agent.py` uses DeepSeek when `DEEPSEEK_API_KEY` is present; otherwise it returns a deterministic offline preview so the UI still runs without credentials.
- Prioritized robust validation and user feedback because these are heavily weighted in the rubric.
- Used Streamlit session state for lightweight persistence without adding backend complexity.

## Notes on Security
- API keys are loaded via `.env` using `python-dotenv`.
- Do not commit `.env` or real credentials to the repository.

## Screenshot
- `screenshot.png` is a capture of this dashboard running locally (`streamlit run app.py`).

## Optional testing hook
- To manually verify error handling in the UI, you can run with `AGENT_FORCE_ERROR=1` in the environment so `agent.process` raises a controlled failure (remove afterward for normal use).
