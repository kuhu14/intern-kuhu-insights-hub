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

| Chunking | Chunks | k   | Hit rate (document) | Every section | Multi-hop, every section | Context (tokens) | Sections missed |
| -------- | ------ | --- | ------------------- | ------------- | ------------------------ | ---------------- | --------------- |
| heading  | 42     | 2   | 22/23 (96%)         | 22/23 (96%)   | 2/3 (67%)                | 150              | R23             |
| heading  | 42     | 4   | 22/23 (96%)         | 22/23 (96%)   | 2/3 (67%)                | 298              | R23             |
| heading  | 42     | 8   | 23/23 (100%)        | 23/23 (100%)  | 3/3 (100%)               | 582              | none            |
| fixed    | 12     | 2   | 22/23 (96%)         | 22/23 (96%)   | 2/3 (67%)                | 499              | R23             |
| fixed    | 12     | 4   | 23/23 (100%)        | 23/23 (100%)  | 3/3 (100%)               | 990              | none            |
| fixed    | 12     | 8   | 23/23 (100%)        | 23/23 (100%)  | 3/3 (100%)               | 1919             | none            |

<!-- retrieval:end -->

## Answers

<!-- answers:start -->

Three settings were run through the full chat with `scripts/eval_rag.py`
(runs 3, 4 and 5 of [`week10-rag-eval-report.md`](week10-rag-eval-report.md),
same grader, same day). Accuracy is on R01 to R23; abstention on R24 to R26.

| Chunking | k   | Retrieval hit | Accuracy (own) | Accuracy (judge) | Citations correct | Abstention | Median time per question | Run |
| -------- | --- | ------------- | -------------- | ---------------- | ----------------- | ---------- | ------------------------ | --- |
| heading  | 4   | 22/23 (96%)   | 20/23 (87%)    | 20/23 (87%)      | 20/23 (87%)       | 3/3        | 66 s                     | 3   |
| heading  | 8   | 23/23 (100%)  | 20/23 (87%)    | 19/23 (83%)      | 20/23 (87%)       | 3/3        | 98 s                     | 5   |
| fixed    | 4   | 23/23 (100%)  | 19/23 (83%)    | 16/23 (70%)      | 2/23 (9%)         | 2/3        | 117 s                    | 4   |

Heading k = 2 and fixed k = 2 and 8 were measured for retrieval only (the
table above): each full run takes 45 to 95 minutes on this laptop.

What the runs show:

- **More passages did not give better answers.** Heading k = 8 retrieves
  R23's third section, but the answers are no better than at k = 4 (R23 was
  already answered correctly from the sections k = 4 finds). The model reads
  twice as much text and each answer takes about half as long again.
- **Fixed-300 retrieves everything because each chunk is large**: 12 chunks
  in all, so k = 4 is a third of the documents (990 tokens). The model then
  has to pick the right sentence out of several sections. On R24 it gave the
  100 ml price, Rs 75, as the price of a 1 litre pack that does not exist; on
  R16 it said it could not find the festive scheme that was in its passages.
- **Fixed-300 breaks the citations.** A fixed chunk only carries the heading
  it starts in, so the model cites `[product_catalogue, Introduction]` for a
  fact from the Navratna section: 2 of 23 citations correct, and the citation
  chips would open text that starts somewhere else.
- The same three questions are wrong in both heading runs: R09 gives the 2%
  cap but not the 90 days, R19 says "could not find" although the passage
  was found, and R21 gives both reasons but writes "50 days overdue" rather
  than "more than 45 days" (the LLM judge accepts R21; the rule grading does
  not).

<!-- answers:end -->

## Conclusion

<!-- conclusion:start -->

**Keep heading chunking with k = 4, the app's default.**

- Heading chunks give the best answers (20/23 by both graders), the only
  usable citations (87%) and the fastest replies. A section is one rule, so
  the passage the model reads, cites and the user opens in a chip is that
  rule and nothing else.
- k = 4 already finds the source document for 22 of 23 questions (96%,
  target 90%); k = 8 finds the last missing section but gives no better
  answers, for twice the text and about 50% more time per question.
- Fixed-300 looks best on retrieval (100%) only because its chunks are big.
  It gives worse answers (16/23 by the judge), one invented price, citations
  that do not match the facts (9%), and the slowest replies.
- k = 2 finds the same documents as k = 4 with half the text, but leaves no
  room for a question that needs two or three sections (R21 to R23), so it
  is not worth the risk for a saving of about 150 tokens.

The remaining errors are in reading, not retrieval: in all three heading runs
the right passage was found for R09, R19 and R21. A larger chat model, not
more or bigger chunks, is the next step for accuracy.

<!-- conclusion:end -->
