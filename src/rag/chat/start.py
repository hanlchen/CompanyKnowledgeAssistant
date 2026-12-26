"""Starts the chat window in the container. AWS passes the sign-in settings as one secret."""

import os
import sys
from pathlib import Path

CHAT = Path(__file__).with_name("app.py")


def main() -> None:
    secrets = Path(os.environ["RAG_SECRETS_FILE"])
    secrets.touch(mode=0o600)
    secrets.write_text(os.environ["RAG_LOGIN"])
    # The window's own process doesn't get the secret as a variable.
    rest = {name: value for name, value in os.environ.items() if name != "RAG_LOGIN"}
    options = {
        "server.address": "0.0.0.0",  # noqa: S104 - only the load balancer can reach it.
        "browser.serverAddress": os.environ["RAG_HOST"],
        "secrets.files": str(secrets),
    }
    arguments = [f"--{name}={value}" for name, value in options.items()]
    command = [sys.executable, "-m", "streamlit", "run", str(CHAT), *arguments]
    os.execve(sys.executable, command, rest)  # noqa: S606


if __name__ == "__main__":
    main()
