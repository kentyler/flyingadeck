"""
Parse conversation transcripts using local Ollama LLM

Usage:
    python parse_local.py < transcript.txt
    python parse_local.py --file transcript.txt
    python parse_local.py --file transcript.txt --insert --session-id "my_session"
"""

import sys
import json
import argparse
import requests
from datetime import date

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "mistral:latest"

# Event types that matter for cognitive continuity
EVENT_TYPES = [
    "intention",      # what you're trying to do
    "decision",       # what you decided
    "uncertainty",    # what you're unsure about
    "insight",        # realizations
    "concept",        # named ideas
    "observation",    # noticed something
    "user_input",     # user statement
    "user_question",  # user asking something
    "user_request",   # user requesting action
    "analysis",       # detailed breakdown
    "design",         # architectural/design choice
]

EXTRACTION_PROMPT = """You are extracting structured events from a conversation transcript.

For each meaningful unit in the conversation, extract:
- event_type: one of {event_types}
- speaker: who said it (typically "Ken" for user, "Claude"/"ChatGPT" for AI)
- content: a concise summary (1-2 sentences max)
- quote: the most relevant verbatim text (optional, only if there's a notable phrase)

Focus on:
- Intentions stated
- Decisions made
- Uncertainties expressed
- Key insights or concepts
- Important observations

Skip routine conversational filler.

Return ONLY a JSON array of events. No other text.

Example output:
[
  {{"event_type": "intention", "speaker": "Ken", "content": "Wants to build a trace store for cognitive continuity", "quote": "I want to build something that remembers what I was working on"}},
  {{"event_type": "insight", "speaker": "Claude", "content": "System doesn't need to be sophisticated - just better than human memory", "quote": "The bar isn't perfect judgment - it's better than unaided human memory"}}
]

CONVERSATION:
{transcript}

JSON EVENTS:"""


def call_ollama(prompt, model=MODEL):
    """Call local Ollama API"""
    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # Low temp for consistent extraction
                    "num_predict": 4096
                }
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json()["response"]
    except requests.exceptions.ConnectionError:
        print("ERROR: Cannot connect to Ollama. Is it running?")
        print("Start Ollama on Windows or run: ollama serve")
        sys.exit(1)


def extract_events_local(transcript, model=MODEL):
    """Use local LLM to extract structured events from transcript"""

    prompt = EXTRACTION_PROMPT.format(
        event_types=", ".join(EVENT_TYPES),
        transcript=transcript
    )

    response = call_ollama(prompt, model)

    # Try to parse JSON from response
    try:
        # Find JSON array in response (sometimes LLMs add extra text)
        start = response.find('[')
        end = response.rfind(']') + 1
        if start >= 0 and end > start:
            json_str = response[start:end]
            events = json.loads(json_str)
            return events
        else:
            print(f"Warning: No JSON array found in response")
            print(f"Raw response: {response[:500]}...")
            return []
    except json.JSONDecodeError as e:
        print(f"Warning: Failed to parse JSON: {e}")
        print(f"Raw response: {response[:500]}...")
        return []


def chunk_transcript(text, max_chars=3000):
    """Split transcript into chunks that fit in context window"""
    lines = text.strip().split('\n')
    chunks = []
    current_chunk = []
    current_len = 0

    for line in lines:
        line_len = len(line) + 1
        if current_len + line_len > max_chars and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = [line]
            current_len = line_len
        else:
            current_chunk.append(line)
            current_len += line_len

    if current_chunk:
        chunks.append('\n'.join(current_chunk))

    return chunks


def main():
    parser = argparse.ArgumentParser(description='Parse transcripts with local LLM')
    parser.add_argument('--file', '-f', help='Input file (default: stdin)')
    parser.add_argument('--insert', '-i', action='store_true', help='Insert into database')
    parser.add_argument('--session-id', '-s', help='Session ID for grouping')
    parser.add_argument('--date', '-d', help='Conversation date (YYYY-MM-DD)')
    parser.add_argument('--source', default='claude', help='Source identifier (default: claude)')
    parser.add_argument('--model', '-m', default=MODEL, help=f'Ollama model (default: {MODEL})')
    parser.add_argument('--dry-run', action='store_true', help='Show events without inserting')
    args = parser.parse_args()

    # Read input
    if args.file:
        with open(args.file) as f:
            text = f.read()
    else:
        print("Reading from stdin (paste transcript, then Ctrl+D)...")
        text = sys.stdin.read()

    print(f"Processing {len(text)} characters...")

    # Chunk and process
    chunks = chunk_transcript(text)
    print(f"Split into {len(chunks)} chunks")

    all_events = []
    for i, chunk in enumerate(chunks):
        print(f"Processing chunk {i+1}/{len(chunks)}...")
        events = extract_events_local(chunk, args.model)
        all_events.extend(events)
        print(f"  Found {len(events)} events")

    print(f"\nTotal: {len(all_events)} events extracted")

    # Show preview
    print("\nPreview:")
    for i, e in enumerate(all_events[:10]):
        event_type = e.get('event_type', 'unknown')
        speaker = e.get('speaker', '?')
        content = e.get('content', '')[:70]
        print(f"  {i+1}. [{event_type}] {speaker}: {content}...")

    if len(all_events) > 10:
        print(f"  ... and {len(all_events) - 10} more")

    # Insert if requested
    if args.insert and not args.dry_run:
        from trace_utils import insert_events

        conv_date = args.date or str(date.today())
        session_id = args.session_id or f"{args.source}_{conv_date}"

        print(f"\nInserting with session_id='{session_id}', date={conv_date}")
        ids = insert_events(all_events, source=args.source, session_id=session_id,
                           conversation_date=conv_date)
        print(f"Inserted {len(ids)} events")
    elif args.dry_run:
        print("\n[Dry run - not inserting]")

    # Output JSON for piping
    if not args.insert and not args.dry_run:
        print("\n--- JSON Output ---")
        print(json.dumps(all_events, indent=2))


if __name__ == "__main__":
    main()
