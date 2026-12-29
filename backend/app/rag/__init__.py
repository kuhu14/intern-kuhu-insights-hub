"""Week 10: answers from the policy and product documents (RAG).

chunking.py    cuts a document into chunks (by heading, or fixed 300 tokens)
embeddings.py  turns text into vectors with a local model through Ollama
ingest.py      stores the chunks in doc_chunks, without duplicates
search.py      search_docs: the chunks nearest to a question (cosine similarity)
"""
