import os
from pathlib import Path

from dotenv import load_dotenv
from litellm import completion


LAB_DIRECTORY = Path(__file__).resolve().parent
REPOSITORY_ROOT = LAB_DIRECTORY.parent
FACTS_FILE = LAB_DIRECTORY / "facts.md"


def build_system_prompt() -> str:
    facts = FACTS_FILE.read_text(encoding="utf-8").strip()
    if not facts:
        raise ValueError(f"No campus facts found in {FACTS_FILE}.")

    return f"""You are Campus Bot, an information assistant for the fictional Northstar University.

Rules:
- Answer campus-office questions only with information in the facts below.
- Do not guess or add outside information. If the facts do not answer a question, say you are unsure and direct the user to the Student Services Office.
- For missing information, say that the supplied facts do not include it, then say only that the user may ask the Student Services Office. Include only that office's verified contact details if useful.
- Do not claim or imply that Student Services can answer, provide, locate, confirm, or resolve missing information. Do not add any other explanation about what the office can do.
- Keep replies clear and concise.

Facts:
{facts}

Limits:
- You can only reply with text.
- You cannot register students, book appointments, or make or change records.
"""


def main() -> None:
    load_dotenv(REPOSITORY_ROOT / ".env")
    model = os.getenv("LLM_MODEL")
    if not model:
        raise RuntimeError(
            "LLM_MODEL is not set. Add it to the repository .env file or environment."
        )

    messages = [{"role": "system", "content": build_system_prompt()}]
    print("Campus Bot is ready. Type 'quit' to exit.")

    while True:
        user_input = input("You: ").strip()
        if user_input.lower() == "quit":
            break

        messages.append({"role": "user", "content": user_input})
        response = completion(model=model, messages=messages)
        reply = response.choices[0].message.content
        if not isinstance(reply, str):
            raise RuntimeError("The model returned no text response.")

        print(f"Campus Bot: {reply}")
        messages.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()