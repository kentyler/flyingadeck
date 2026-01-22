# Flying Adeck - Cognitive Trace Store

A system for capturing, embedding, and semantically searching cognitive traces from LLM conversations.

## Overview

This project stores conversation events (concepts, insights, questions, decisions) in PostgreSQL with vector embeddings for semantic retrieval. Designed to support Critical Chain Orchestration (CCO) by making past reasoning accessible to future judgment.

## Setup

### Prerequisites

- PostgreSQL with pgvector extension
- Python 3.10+ with venv

### Database Setup

```bash
createdb trace_store
psql -d trace_store -f schema.sql
```

### Python Environment

```bash
python3 -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install psycopg2-binary openai
```

### Configuration

Edit `secrets.json` with your credentials:
- OpenAI API key
- PostgreSQL connection details

## Usage

### Search the trace store

```bash
python search.py "how does judgment relate to constraints"
python search.py "orchestration" --limit 20
python search.py --stats
```

### Insert events programmatically

```python
from trace_utils import insert_events, semantic_search

events = [
    {
        'event_type': 'concept',
        'speaker': 'ChatGPT',
        'content': 'Orchestration optimizes flows, not objects',
        'quote': 'Objects get replaced. Flows accumulate advantage.'
    },
    # ... more events
]

insert_events(events, source='chatgpt', session_id='my_session',
              conversation_date='2025-01-21')
```

### Parse ChatGPT transcripts

```bash
python parse_chatgpt.py --file transcript.txt --insert --session-id "cco_discussion"
```

## Schema

### events table

| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| source | VARCHAR | 'chatgpt', 'claude_code', etc. |
| event_type | VARCHAR | 'concept', 'insight', 'user_request', etc. |
| speaker | VARCHAR | Who said it |
| content | TEXT | Main content |
| quote | TEXT | Verbatim quote if applicable |
| context_ref | TEXT | Reference to source location |
| embedding | vector(1536) | OpenAI embedding |
| conversation_date | DATE | Original conversation date |
| session_id | VARCHAR | Group events from same session |

### salience table

| Column | Type | Description |
|--------|------|-------------|
| event_id | UUID | FK to events |
| base_weight | FLOAT | Inherent importance (0-1) |
| retrieval_boost | FLOAT | Boost from recent retrieval |
| marker_boost | FLOAT | Boost from notable speaker |
| manually_forgotten | BOOLEAN | Soft delete flag |

## Event Types

| Type | Weight | Description |
|------|--------|-------------|
| definition | 0.9 | Formal definitions |
| insight | 0.85 | Key realizations |
| principle | 0.85 | Operating principles |
| concept | 0.8 | Named concepts |
| design | 0.75 | Design decisions |
| analysis | 0.75 | Extended analysis |
| user_request | 0.7 | User asks for something |
| user_feedback | 0.7 | User provides feedback |
| error | 0.6 | Errors encountered |
| tool_action | 0.5 | Tool operations |
| observation | 0.5 | Observations |

## Files

```
flyingadeck/
├── secrets.json       # API keys and DB credentials (DO NOT COMMIT)
├── schema.sql         # Database schema
├── trace_utils.py     # Core utilities
├── search.py          # CLI search tool
├── parse_chatgpt.py   # ChatGPT transcript parser
└── README.md          # This file
```

## Theory

This system supports the Critical Chain Orchestration (CCO) framework by:

1. **Capturing judgment traces** - Recording the concepts, insights, and decisions from conversations
2. **Enabling semantic retrieval** - Finding related past reasoning by meaning, not keywords
3. **Preserving context** - Keeping quotes and references to original sources
4. **Weighting salience** - Different event types have different inherent importance
5. **Supporting forgetting** - Events can be soft-deleted when no longer relevant

The goal is to extend human judgment capacity by making past reasoning accessible when making new decisions.
