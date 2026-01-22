"""
Trace Store Utilities
For inserting events with embeddings and semantic search
"""

import json
import psycopg2
from pathlib import Path
from openai import OpenAI

# Load secrets
SECRETS_PATH = Path(__file__).parent / "secrets.json"

def load_secrets():
    with open(SECRETS_PATH) as f:
        return json.load(f)

def get_openai_client():
    secrets = load_secrets()
    return OpenAI(api_key=secrets["openai"]["api_key"])

def get_db_connection():
    secrets = load_secrets()
    return psycopg2.connect(**secrets["postgres"])

def generate_embeddings(texts, client=None):
    """Generate embeddings for a list of texts"""
    if client is None:
        client = get_openai_client()

    secrets = load_secrets()
    model = secrets["openai"]["embedding_model"]

    response = client.embeddings.create(model=model, input=texts)
    return [d.embedding for d in response.data]

def insert_events(events, source, session_id=None, conversation_date=None, batch_size=20):
    """
    Insert events with embeddings in batches

    events: list of dicts with keys:
        - event_type (required)
        - speaker (optional)
        - content (required)
        - quote (optional)
        - context_ref (optional)
    """
    client = get_openai_client()
    conn = get_db_connection()
    cur = conn.cursor()

    inserted_ids = []

    for i in range(0, len(events), batch_size):
        batch = events[i:i+batch_size]

        # Generate embeddings
        texts = [f"{e['content']} {e.get('quote', '') or ''}" for e in batch]
        embeddings = generate_embeddings(texts, client)

        # Insert each event
        for j, event in enumerate(batch):
            cur.execute("""
                INSERT INTO events (source, event_type, speaker, content, quote,
                                   context_ref, embedding, conversation_date, session_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
            """, (
                source,
                event['event_type'],
                event.get('speaker'),
                event['content'],
                event.get('quote'),
                event.get('context_ref'),
                embeddings[j],
                conversation_date,
                session_id
            ))

            event_id = cur.fetchone()[0]
            inserted_ids.append(event_id)

            # Insert salience with default weights based on event_type
            base_weight = {
                'concept': 0.8,
                'insight': 0.85,
                'design': 0.75,
                'definition': 0.9,
                'principle': 0.85,
                'analysis': 0.75,
                'user_request': 0.7,
                'user_feedback': 0.7,
                'error': 0.6,
            }.get(event['event_type'], 0.5)

            cur.execute("""
                INSERT INTO salience (event_id, base_weight)
                VALUES (%s, %s)
            """, (event_id, base_weight))

        print(f"  Inserted {min(i+batch_size, len(events))}/{len(events)}")

    conn.commit()
    cur.close()
    conn.close()

    return inserted_ids

def semantic_search(query, limit=10, source_filter=None):
    """
    Search events by semantic similarity

    Returns list of dicts with event data and similarity score
    """
    client = get_openai_client()
    conn = get_db_connection()
    cur = conn.cursor()

    # Generate query embedding
    query_embedding = generate_embeddings([query], client)[0]

    # Build query
    sql = """
        SELECT e.id, e.source, e.event_type, e.speaker, e.content, e.quote,
               e.context_ref, e.conversation_date, e.session_id,
               s.base_weight, 1 - (e.embedding <=> %s::vector) as similarity
        FROM events e
        JOIN salience s ON e.id = s.event_id
        WHERE NOT s.manually_forgotten
    """
    params = [query_embedding]

    if source_filter:
        sql += " AND e.source = %s"
        params.append(source_filter)

    sql += " ORDER BY e.embedding <=> %s::vector LIMIT %s"
    params.extend([query_embedding, limit])

    cur.execute(sql, params)

    results = []
    for row in cur.fetchall():
        results.append({
            'id': row[0],
            'source': row[1],
            'event_type': row[2],
            'speaker': row[3],
            'content': row[4],
            'quote': row[5],
            'context_ref': row[6],
            'conversation_date': row[7],
            'session_id': row[8],
            'base_weight': row[9],
            'similarity': row[10]
        })

    cur.close()
    conn.close()

    return results

def get_event_stats():
    """Get summary statistics about the trace store"""
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT source, COUNT(*) FROM events GROUP BY source
    """)
    by_source = dict(cur.fetchall())

    cur.execute("""
        SELECT event_type, COUNT(*) FROM events GROUP BY event_type ORDER BY COUNT(*) DESC
    """)
    by_type = dict(cur.fetchall())

    cur.execute("SELECT COUNT(*) FROM events WHERE embedding IS NOT NULL")
    with_embeddings = cur.fetchone()[0]

    cur.close()
    conn.close()

    return {
        'by_source': by_source,
        'by_type': by_type,
        'with_embeddings': with_embeddings,
        'total': sum(by_source.values())
    }


if __name__ == "__main__":
    # Quick test
    print("Trace Store Stats:")
    stats = get_event_stats()
    print(f"  Total events: {stats['total']}")
    print(f"  With embeddings: {stats['with_embeddings']}")
    print(f"  By source: {stats['by_source']}")

    print("\nTest semantic search: 'judgment and constraints'")
    results = semantic_search("judgment and constraints", limit=5)
    for r in results:
        print(f"  [{r['similarity']:.3f}] {r['source']}/{r['speaker']}: {r['content'][:60]}...")
