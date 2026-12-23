# /// script
# requires-python = ">=3.10"
# dependencies = ["google-adk", "python-dotenv"]
# ///
"""Run the ADK agent programmatically from Python (without the CLI).

Usage:
    uv run run_agent.py "Check order ORD-1001 and open a high priority ticket for a duplicate charge."
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from support_agent.agent import root_agent
# from support_agent.multiagent import root_agent


HERE = Path(__file__).resolve().parent
# Load gcp/adk/support_agent/.env first, then fall back to gcp/genai/.env if present.
load_dotenv(HERE / "support_agent" / ".env")
load_dotenv(HERE.parent / "genai" / ".env")
if not os.getenv("GOOGLE_API_KEY") and os.getenv("GEMINI_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

APP_NAME = "support_app"
USER_ID = "learner-1"
SESSION_ID = "session-1"


async def ask_agent(prompt: str) -> None:
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID
    )
    runner = Runner(
        agent=root_agent, app_name=APP_NAME, session_service=session_service
    )

    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    print(f"User: {prompt}\n")

    async for event in runner.run_async(
        user_id=USER_ID, session_id=SESSION_ID, new_message=message
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.function_call:
                    print(f"[tool call]   {part.function_call.name}({part.function_call.args})")
                elif part.function_response:
                    print(f"[tool result] {part.function_response.name} -> {part.function_response.response}")
        if event.is_final_response() and event.content and event.content.parts:
            print(f"\nAgent: {event.content.parts[0].text}")


def main() -> None:
    prompt = " ".join(sys.argv[1:]).strip() or (
        "Can you check order ORD-1001 and open a high priority ticket for the duplicate charge?"
    )
    asyncio.run(ask_agent(prompt))


if __name__ == "__main__":
    main()
