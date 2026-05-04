# RAG Strategy

The local `knowledge_base/` directory is the only authoritative source.

Documents are chunked by Markdown section heading. Each chunk receives:

- document name
- heading
- relative source path
- chunk ID
- SHA-256 checksum

Retrieval uses lexical term overlap and boosts exact error-code matches. Proposed solutions are generated only when retrieved evidence exists and confidence clears the resolution threshold.

If metadata is missing or evidence is weak, the workflow asks targeted clarification questions instead of guessing.
