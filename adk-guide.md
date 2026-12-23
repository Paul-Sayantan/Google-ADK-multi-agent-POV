# Google ADK (Agent Development Kit) — Quickstart & Guide

A minimal Python project using **Google ADK** (`google-adk`) to build a tool-calling customer support agent.

## Project layout

```text
gcp/adk/
├── support_agent/
│   ├── __init__.py       # Exposes `agent` so the ADK CLI can discover it
│   ├── agent.py          # Defines `root_agent` and two Python function tools
│   └── .env.example      # Template for API key or Vertex AI config
├── run_agent.py          # Standalone Python runner (Runner + InMemorySessionService)
├── requirements.txt      # Dependencies for venv/pip users
└── adk-guide.md          # This guide
```

> **ADK convention:** Every agent lives in its own Python package folder (here `support_agent/`), with an `__init__.py` that imports `agent` and an `agent.py` that defines `root_agent`.

---

## 1. Setup

### Option A: Use `uv` (fastest, no manual venv needed)

From `gcp/adk`:

```powershell
$env:UV_CACHE_DIR="C:\uvc"
```

### Option B: Standard `venv` + `pip`

```powershell
cd gcp\adk
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Configure credentials

Copy `support_agent\.env.example` to `support_agent\.env`:

```powershell
Copy-Item support_agent\.env.example support_agent\.env
```

Then edit `support_agent\.env`:

- **Gemini API key (recommended to start):**
  ```env
  GOOGLE_GENAI_USE_VERTEXAI=FALSE
  GOOGLE_API_KEY=your-gemini-api-key
  ```
- **Vertex AI (uses your `gcloud` sign-in, no API key):**
  ```env
  GOOGLE_GENAI_USE_VERTEXAI=TRUE
  GOOGLE_CLOUD_PROJECT=tc-fe-train
  GOOGLE_CLOUD_LOCATION=global
  ```
  (Requires `gcloud auth application-default login` and `aiplatform.googleapis.com` enabled.)

> `run_agent.py` also falls back to `gcp/genai/.env` automatically if `support_agent/.env` is not created yet. The `adk` CLI commands (`adk run`, `adk web`) read `support_agent/.env`.

---

## 2. Four ways to run your ADK agent

Run all commands from the **`gcp\adk`** folder (the parent folder of `support_agent`).

### A. Python script (`run_agent.py`)

Best for embedding an agent inside an app, batch job, or automated test:

```powershell
uv run run_agent.py "Check order ORD-1001 and open a high priority ticket for the duplicate charge."
```

It prints every `[tool call]`, `[tool result]`, and the final `Agent:` response.

### B. Interactive terminal chat (`adk run`)

```powershell
uv run --with google-adk adk run support_agent
```

Type messages directly in the terminal. Type `exit` to quit.

### C. Local Web UI (`adk web`)

```powershell
uv run --with google-adk adk web
```

Open `http://127.0.0.1:8000` in your browser, select **support_agent** from the top-left dropdown, and chat. The UI shows:

- Every tool call and its JSON arguments/response
- Session state and event timeline
- Token usage and latency per turn

### D. Local REST API server (`adk api_server`)

```powershell
uv run --with google-adk adk api_server
```

Starts a FastAPI server (default `http://127.0.0.1:8000`) with Swagger docs at `http://127.0.0.1:8000/docs`.

---

## 3. How the agent works

In `support_agent/agent.py`:

1. **Tools are plain Python functions** (`lookup_order`, `create_support_ticket`).
   - ADK inspects the **function name**, **type hints**, and **docstring** to tell the model when and how to call each tool.
   - Always return a JSON-serializable `dict` with clear keys (for example `{"status": "found", ...}`).
2. **`root_agent = Agent(...)`** ties together:
   - `name`: identifier for the agent.
   - `model`: e.g. `"gemini-4-hydrogen"` (or `"gemini-4-neon"`).
   - `description`: short summary (used when other agents delegate to this one).
   - `instruction`: system prompt telling the agent how to behave and when to call tools.
   - `tools`: list of Python functions (or built-in ADK tools / MCP toolsets).
3. **`Runner` + `InMemorySessionService`** (in `run_agent.py`) execute turns and keep conversation history per `(app_name, user_id, session_id)`.

---

## 4. Next steps to extend this project

- **Add a new tool:** Write a Python function with type hints and a docstring in `support_agent/agent.py` and add it to `tools=[...]`.
- **Add sub-agents (multi-agent):** Create specialist `Agent(...)` instances (e.g., `billing_agent`, `shipping_agent`) and pass `sub_agents=[billing_agent, shipping_agent]` to `root_agent`.
- **Structured output:** Pass `output_schema=MyPydanticModel` to `Agent(...)` when an agent should return validated JSON.
- **Persistent sessions:** Swap `InMemorySessionService` for `DatabaseSessionService` or Vertex AI Agent Engine sessions when deploying.

---

## 5. Troubleshooting

| Symptom                                    | Cause and fix                                                                                              |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| `No agents found` in `adk web`             | Run `adk web` from `gcp\adk` (the parent of `support_agent`), not inside `support_agent`.                  |
| `Missing key inputs argument` / auth error | Create `support_agent\.env` with `GOOGLE_API_KEY=...` and `GOOGLE_GENAI_USE_VERTEXAI=FALSE`.               |
| `429 RESOURCE_EXHAUSTED` on Vertex AI      | Switch `support_agent\.env` to `GOOGLE_GENAI_USE_VERTEXAI=FALSE` with `GOOGLE_API_KEY`, or wait for quota. |
| Long-path errors from `uv` on Windows      | Run `$env:UV_CACHE_DIR="C:\uvc"` first.                                                                    |
