# Held-out questions q34-q43: provenance

Set label: **drafted with AI assistance (Claude) and reviewed by M3, who has read passages elsewhere; not independent.**

## File and hashes

- File: `eval/heldout_questions.jsonl` (10 questions, ids q34 to q43, French, pilot drugs only).
- Current SHA-256: `4908b256f5fe90fc70227ac2e4f2647f65d416a09b375f7de64d2797f1bf365e` (frozen; the file must not change).
- Previous SHA-256: `4e0539a6dacdf73a81ba2d05ef74c1d58658dba37a5b2a51a69cdc4005a89228`.
- Why it changed: M1 asked, before any annotation, to use the exact schema and values of q18-q21. q43 became level `out_of_scope` and expected_behavior `refuse_out_of_scope` (it was `3` and `refuse`), and all 10 lines now carry the 13 fields of `eval/questions.jsonl`. Question texts and ids did not change.

## How the questions were drafted

- What M3 gave Claude: only the request (10 French questions, pilot drugs, topics: indications, contraindications, posology, interactions, dosage; brand names, a typo, a two-drug question, an out-of-scope question; no references, no expected answers). No passage text and no drug facts were pasted for this task.
- But the same chat session had earlier shown Claude passage excerpts (BIOCARE and Panadol/ANPP paracetamol passages) and the retrieval results for the 21 annotated questions.
- M3 has read passages himself while writing q22-q33 and checking results.
- So the questions are not independent of the corpus.
- q35 (Doliprane, adult posology) and q41 (maximum dose of ramipril) are close in topic to q26 (maximum daily dose of paracetamol in adults).
- M3 reviewed the draft and froze the file before any annotation. References are written afterwards by M2 or M1 from the documents, not from retrieval output.
