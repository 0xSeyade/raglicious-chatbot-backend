# raglicious-chatbot-backend

Chatbot API, powered by AI with RAG: Backend

## Stack:

- Python
- FastAPI
- OpenAI API (can also be adapted to use Anthropic API)
- PostgreSQL

Run database container via Docker:

- `docker compose up`

Check Docker is running with database

- `docker compose ps`

To run project:

- `uv run uvicorn app.main:app --reload`

To run tests (unit, integration, etc.):

- General: `uv run pytest`
- Show all tests: `uv run pytest -v --tb=short`
- Specific file: `uv run pytest tests/integration/api/test_chat.py`
- Specific file, and show all its tests: `uv run pytest tests/integration/api/test_chat.py -v --tb=short`
