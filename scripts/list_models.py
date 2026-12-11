"""List the models available to the configured Groq API key."""

import os

from dotenv import load_dotenv
from groq import Groq


def main() -> None:
    load_dotenv()

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise SystemExit("GROQ_API_KEY is not set. Add it to your .env file.")

    client = Groq(api_key=api_key, timeout=30.0, max_retries=0)
    for model in client.models.list().data:
        print(model.id)


if __name__ == "__main__":
    main()
