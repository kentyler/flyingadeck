# Flying a Deck - Cognitive Continuity System

A trace store for capturing and querying cognitive events from AI conversations.

## Core Idea

Humans have limited working memory (4-7 items). This system captures intentions, decisions, uncertainties, and insights from conversations so they can be surfaced later. The bar isn't "perfect judgment" - it's "better than unaided human memory."

## Database

PostgreSQL `trace_store` database (password: 7297)

```sql
PGPASSWORD='7297' psql -U postgres -d trace_store
```

**events table:**
- `id` (uuid), `created_at` (timestamptz)
- `source` - "chatgpt", "claude", etc.
- `event_type` - intention, decision, uncertainty, insight, concept, observation, user_input, user_question, etc.
- `speaker` - "Ken" or AI name
- `content` - concise summary
- `quote` - verbatim excerpt (optional)
- `embedding` - vector(1536) for semantic search
- `conversation_date`, `session_id`

**salience table:** tracks importance weights per event

## Scripts

- `trace_utils.py` - DB operations, embeddings (uses OpenAI), semantic search
- `parse_chatgpt.py` - Simple regex parser for ChatGPT exports
- `parse_local.py` - Uses local Ollama/Mistral for extraction (WIP)
- `search.py` - Semantic search CLI
- `secrets.json` - API keys and DB creds (do not commit)

## Local LLM Setup

Ollama installed on Windows with `mistral:latest` and `llama3:latest`.

From Windows PowerShell (Ollama binds to Windows localhost):
```powershell
cd C:\Users\Ken\Desktop\flyingadeck
python parse_local.py --file transcript.txt --dry-run
```

## Next: Hook-based Capture

Plan to use Claude Code's `Stop` hook to capture each prompt/response pair with timestamps.

Design considerations:
- Escape word (e.g., "!nocapture") to skip a turn
- Session toggle ("!pause" / "!resume")
- Filter trivial exchanges
- Minimum length threshold

## Venv

```bash
cd /mnt/c/Users/Ken/Desktop/flyingadeck
source venv/bin/activate  # Linux/WSL
# or from Windows: venv\Scripts\activate
```

Packages: psycopg2-binary, requests, openai
