"""
Parse ChatGPT conversation transcripts into trace events

Usage:
    python parse_chatgpt.py < transcript.txt
    python parse_chatgpt.py --file transcript.txt
    python parse_chatgpt.py --file transcript.txt --insert --session-id "my_session"
"""

import sys
import argparse
import re
from datetime import date
from trace_utils import insert_events, get_event_stats

def parse_chatgpt_transcript(text):
    """
    Parse a ChatGPT transcript into structured events.

    This is a semi-automated process - the parser extracts structure,
    but human review/editing of the events list is recommended.

    Returns list of event dicts ready for insert_events()
    """
    events = []

    # Split into rough turns (this is heuristic - adjust as needed)
    # ChatGPT exports vary in format

    lines = text.strip().split('\n')
    current_speaker = None
    current_content = []

    for line in lines:
        line = line.strip()
        if not line:
            continue

        # Detect speaker changes (adjust patterns for your export format)
        if line.startswith('You:') or line.startswith('User:'):
            if current_content and current_speaker:
                events.append({
                    'event_type': 'user_input' if current_speaker == 'Ken' else 'response',
                    'speaker': current_speaker,
                    'content': ' '.join(current_content)
                })
            current_speaker = 'Ken'
            current_content = [line.split(':', 1)[1].strip()] if ':' in line else []

        elif line.startswith('ChatGPT:') or line.startswith('Assistant:'):
            if current_content and current_speaker:
                events.append({
                    'event_type': 'user_input' if current_speaker == 'Ken' else 'response',
                    'speaker': current_speaker,
                    'content': ' '.join(current_content)
                })
            current_speaker = 'ChatGPT'
            current_content = [line.split(':', 1)[1].strip()] if ':' in line else []

        else:
            current_content.append(line)

    # Don't forget the last turn
    if current_content and current_speaker:
        events.append({
            'event_type': 'user_input' if current_speaker == 'Ken' else 'response',
            'speaker': current_speaker,
            'content': ' '.join(current_content)
        })

    return events


def extract_concepts(events):
    """
    Further process events to extract concepts, insights, etc.

    This is where you'd add more sophisticated extraction logic,
    potentially using an LLM to identify key concepts.
    """
    refined = []

    for event in events:
        # For now, just pass through with basic classification
        content = event['content']

        # Simple heuristics for event type refinement
        if event['speaker'] == 'Ken':
            if '?' in content:
                event['event_type'] = 'user_question'
            elif content.lower().startswith(('let', 'can we', 'how about')):
                event['event_type'] = 'user_request'
            else:
                event['event_type'] = 'user_input'
        else:
            # ChatGPT responses - could be further classified
            if len(content) > 500:
                event['event_type'] = 'analysis'
            else:
                event['event_type'] = 'response'

        refined.append(event)

    return refined


def main():
    parser = argparse.ArgumentParser(description='Parse ChatGPT transcripts')
    parser.add_argument('--file', '-f', help='Input file (default: stdin)')
    parser.add_argument('--insert', '-i', action='store_true', help='Insert into database')
    parser.add_argument('--session-id', '-s', help='Session ID for grouping')
    parser.add_argument('--date', '-d', help='Conversation date (YYYY-MM-DD)')
    args = parser.parse_args()

    # Read input
    if args.file:
        with open(args.file) as f:
            text = f.read()
    else:
        text = sys.stdin.read()

    # Parse
    events = parse_chatgpt_transcript(text)
    events = extract_concepts(events)

    print(f"Parsed {len(events)} events")

    # Show preview
    for i, e in enumerate(events[:5]):
        print(f"  {i+1}. [{e['event_type']}] {e['speaker']}: {e['content'][:60]}...")

    if len(events) > 5:
        print(f"  ... and {len(events) - 5} more")

    # Insert if requested
    if args.insert:
        conv_date = args.date or str(date.today())
        session_id = args.session_id or f"chatgpt_{conv_date}"

        print(f"\nInserting with session_id='{session_id}', date={conv_date}")
        ids = insert_events(events, source='chatgpt', session_id=session_id,
                           conversation_date=conv_date)
        print(f"Inserted {len(ids)} events")

        stats = get_event_stats()
        print(f"Total events in store: {stats['total']}")


if __name__ == "__main__":
    main()
