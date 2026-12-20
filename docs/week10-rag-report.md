# Week 10: RAG experiments (chunking and k)

Two choices shape what the model reads before it answers a policy or product
question:

- **Chunking**: by heading (each `##` section is a chunk, and a section over
  300 tokens is split: 42 chunks) or fixed-300 (each document cut into pieces
  of 300 tokens, headings ignored: 12 chunks).
- **k**: how many chunks `search_docs` returns: 2, 4 (the app's default,
  `RAG_TOP_K`) or 8.

Everything else is the same in every experiment: hybrid search (cosine plus
keywords, Task 4), the embedding model `snowflake-arctic-embed:33m`, the chat
model `llama3.1:8b` with prompt `chat_system_v10`, and the 26 questions of
`datasets/week10/week10_rag_eval_set.xlsx`.

## Retrieval

Made with `python scripts/rag_experiments.py --write` on the 23 answerable
questions (R01 to R23). "Hit rate" counts the source document in the top k;
"every section" counts every expected section (for a fixed chunk: its text
holds the section's first words). "Context" is the average number of tokens
the k passages give the model.

<!-- retrieval:start -->
| Chunking | Chunks | k | Hit rate (document) | Every section | Multi-hop, every section | Context (tokens) | Sections missed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| heading | 42 | 2 | 22/23 (96%) | 22/23 (96%) | 2/3 (67%) | 150 | R23 |
| heading | 42 | 4 | 22/23 (96%) | 22/23 (96%) | 2/3 (67%) | 298 | R23 |
| heading | 42 | 8 | 23/23 (100%) | 23/23 (100%) | 3/3 (100%) | 582 | none |
| fixed | 12 | 2 | 22/23 (96%) | 22/23 (96%) | 2/3 (67%) | 499 | R23 |
| fixed | 12 | 4 | 23/23 (100%) | 23/23 (100%) | 3/3 (100%) | 990 | none |
| fixed | 12 | 8 | 23/23 (100%) | 23/23 (100%) | 3/3 (100%) | 1919 | none |
<!-- retrieval:end -->

## Answers

<!-- answers:start -->
<!-- answers:end -->

## Conclusion

<!-- conclusion:start -->
<!-- conclusion:end -->
