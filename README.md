# AI Telegram RAG Agent with Voice

A production-ready AI assistant for a dental clinic, built as a Telegram bot. Accepts both text and voice messages, transcribes speech with Whisper, retrieves relevant knowledge from a vector database, and generates context-aware answers using Claude (Anthropic). Features a secure admin panel for live knowledge base management — no redeployment required.

## Architecture

```
User (text / voice)
        │
        ▼
  Telegram Bot  (aiogram 3)
        │
        ├── Voice → Whisper (OpenAI) → transcribed text
        │
        ▼
  RAG Pipeline
        │
        ├── Embed query  →  OpenAI text-embedding-3-small
        ├── Vector search → PostgreSQL + pgvector (cosine similarity)
        └── Answer        → Claude Haiku (Anthropic)
        │
        ▼
    Response to user
```

## Key Features

- **Voice input** — users send voice messages; Whisper transcribes them before RAG lookup
- **RAG over pgvector** — documents are chunked, embedded with OpenAI, and stored in PostgreSQL with the `pgvector` extension for semantic search
- **Claude-powered answers** — Claude Haiku generates concise, context-grounded replies based on the retrieved chunks
- **Admin panel inside Telegram** — password-protected FSM-based admin commands to add text, upload `.txt` files, list chunks, delete by ID, or wipe the knowledge base entirely
- **Async throughout** — built with `asyncio`, `asyncpg`, and `aiogram` for non-blocking I/O

## Tech Stack

| Layer | Technology |
|---|---|
| Bot framework | [aiogram 3](https://docs.aiogram.dev/) |
| Speech-to-text | OpenAI Whisper (`whisper-1`) |
| Embeddings | OpenAI `text-embedding-3-small` |
| Vector store | PostgreSQL + [pgvector](https://github.com/pgvector/pgvector) |
| LLM | Anthropic Claude Haiku |
| Runtime | Python 3.12, asyncio, asyncpg |
| Dependency manager | [uv](https://docs.astral.sh/uv/) |

## Project Structure

```
.
├── bot.py          # Entry point — aiogram dispatcher, voice & text handlers
├── rag.py          # RAG pipeline — retrieves chunks, builds prompt, calls Claude
├── retriever.py    # Semantic search — embeds query, queries pgvector
├── ingester.py     # Ingestion — chunks text, embeds with OpenAI, saves to DB
├── admin.py        # Admin router — FSM-based password-protected KB management
├── pyproject.toml  # Dependencies (uv)
└── .env.example    # Required environment variables
```

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL with `pgvector` extension enabled
- API keys: OpenAI, Anthropic, Telegram Bot Token

### 1. Clone & install

```bash
git clone https://github.com/elijahvasylchenko/ai-tg-rag-agent-with-voice.git
cd ai-tg-rag-agent-with-voice
uv sync
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```env
OPENAI_API_KEY=sk-...
ANTROPIC_API_KEY=sk-ant-...
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
BOT_TOKEN=...
ADMIN_PASSWORD=your_secret
ADMIN_IDS=123456789        # comma-separated Telegram user IDs
```

### 3. Set up the database

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE documents (
    id        SERIAL PRIMARY KEY,
    content   TEXT NOT NULL,
    embedding VECTOR(1536),
    metadata  JSONB
);
```

### 4. Seed the knowledge base

```bash
uv run python ingester.py
```

### 5. Run the bot

```bash
uv run python bot.py
```

## Admin Commands

All commands require the bot to be triggered by a Telegram user whose ID is in `ADMIN_IDS`, followed by a password prompt.

| Command | Action |
|---|---|
| `/add` | Add plain text to the knowledge base |
| `/upload` | Upload a `.txt` file to ingest |
| `/list` | List all stored chunks with their IDs |
| `/delete` | Delete a chunk by ID |
| `/clear` | Wipe the entire knowledge base |

## How RAG Works

1. User sends a question (text or voice)
2. The query is embedded via `text-embedding-3-small`
3. pgvector finds the top-3 most similar chunks (cosine similarity)
4. The chunks are injected into a structured prompt
5. Claude Haiku generates a grounded, concise answer in the target language

## Skills Demonstrated

- Building production Telegram bots with aiogram 3 FSM
- Designing and implementing a full RAG pipeline from scratch
- Vector similarity search with PostgreSQL / pgvector
- Multimodal input handling (voice → STT → LLM)
- Prompt engineering for domain-specific assistants
- Secure, stateful admin tooling inside a chat interface
- Async Python — asyncio, asyncpg, non-blocking LLM calls

## License

MIT
