# Lab 1: Agents Then and Now: PEAS and Your First LLM Call

**Topic:** Agent definitions, PEAS, environment types, the LLM as reasoning engine

**Style:** Standalone, code

Instructions are in the DCIT 403 Laboratory Manual (version 2), Lab 1.

## Deliverables

- `hello_llm.py`, `peas.md`, `facts.md`, `campus_bot.py`, `tests.md`
- `concept_check.md`
- `evidence/` with at least one screenshot of a conversation
- `diagnostic/` (Wednesday)

Put outputs, traces, logs and screenshots in `evidence/`. Answer `concept_check.md` before the Wednesday session. Steps marked Independent in the manual are done on your own between the Thursday and Wednesday labs.

Run the campus bot from the repository root with `python lab01/campus_bot.py`. It reads `LLM_MODEL` from the repository's `.env` file and loads its campus-office facts from `lab01/facts.md`. Type `quit` to end the conversation.
