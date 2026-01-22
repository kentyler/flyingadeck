"""
Semantic search CLI for the trace store

Usage:
    python search.py "your query here"
    python search.py "your query" --limit 20
    python search.py "your query" --source chatgpt
"""

import sys
import argparse
from trace_utils import semantic_search, get_event_stats


def main():
    parser = argparse.ArgumentParser(description='Semantic search over trace store')
    parser.add_argument('query', nargs='?', help='Search query')
    parser.add_argument('--limit', '-n', type=int, default=10, help='Number of results')
    parser.add_argument('--source', '-s', help='Filter by source (chatgpt, conversation)')
    parser.add_argument('--stats', action='store_true', help='Show database stats')
    args = parser.parse_args()

    if args.stats:
        stats = get_event_stats()
        print("Trace Store Statistics")
        print(f"  Total events: {stats['total']}")
        print(f"  With embeddings: {stats['with_embeddings']}")
        print("\n  By source:")
        for source, count in stats['by_source'].items():
            print(f"    {source}: {count}")
        print("\n  By type:")
        for etype, count in list(stats['by_type'].items())[:10]:
            print(f"    {etype}: {count}")
        return

    if not args.query:
        parser.print_help()
        return

    print(f"Query: '{args.query}'")
    if args.source:
        print(f"Filter: source={args.source}")
    print()

    results = semantic_search(args.query, limit=args.limit, source_filter=args.source)

    for i, r in enumerate(results, 1):
        print(f"{i}. [{r['similarity']:.3f}] {r['source']}/{r['event_type']}")
        print(f"   Speaker: {r['speaker']}")
        print(f"   {r['content'][:120]}{'...' if len(r['content']) > 120 else ''}")
        if r['quote']:
            print(f"   Quote: \"{r['quote'][:80]}{'...' if len(r['quote']) > 80 else ''}\"")
        print()


if __name__ == "__main__":
    main()
