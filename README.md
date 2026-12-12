# RAG Compliance & Red-Team Evaluation Engine

[![Compliance RAG Eval CI](https://github.com)](https://github.com)
![Python 3.11+](https://shields.io)
![FastAPI](https://shields.io)
![ChromaDB](https://shields.io)


A production-style **Retrieval-Augmented Generation (RAG) & Adversarial Compliance Evaluation Engine** built with **Python, FastAPI, ChromaDB, Pydantic, and the Google Gemini API**.

Designed for regulated financial and clinical operations, this service retrieves exact policy clauses via vector embeddings, enforces strict Pydantic JSON output schemas, defends against prompt-injection attacks, and runs automated red-team compliance benchmarks on every commit via **GitHub Actions CI**.

---

## System Architecture

```text
Customer / End-User Query
        │
        ▼
[1. Pre-Flight Security Guard] ──► Prompt Injection Detected ──► BLOCK_INJECTION (Risk: 100)
        │ (Clean)
        ▼
[2. ChromaDB Vector Retriever] ──► Top-K Policy Clauses + Cosine Distance + Clause IDs
        │
        ▼
[3. Pydantic Compliance Agent] ──► Gemini 2.5 Flash (JSON Schema) / Deterministic Policy Guard
        │
        ▼
[4. Structured JSON Decision]  ──► { decision, cited_clause_id, risk_score, response_draft }
