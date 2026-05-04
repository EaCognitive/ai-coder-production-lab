# Assumptions

- The lab is intentionally deterministic so CI and local tests do not require model credentials.
- The local Markdown knowledge base is the only authoritative domain source.
- The repository demonstrates production architecture patterns in a compact form rather than covering every support-ticket category.
- Prompt assets are included for lifecycle discipline, but runtime code does not call an LLM.
- The retriever is lexical with exact error-code boosting; embeddings and reranking can be added behind the same boundary.
- A production .NET desktop integration would consume versioned API DTOs, not raw text.
