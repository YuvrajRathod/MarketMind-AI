# MarketMind AI — Interview Guide

## Project Introduction

I developed MarketMind AI, a multi-agent financial
intelligence platform for Indian IPOs, equities
and financial news research.

The platform uses Agno and Groq-powered LLMs for
agent orchestration and advanced RAG for prospectus
document analysis.

I implemented financial data integration, deterministic
calculations, persistent memory, REST APIs, automation
and a Streamlit dashboard.

## End-to-End Workflow

1. User submits a financial research query.
2. Intent router selects specialized agents.
3. Supported user preferences personalize presentation.
4. Agents execute concurrently.
5. Financial services normalize and validate data.
6. Supervisor synthesizes available research.
7. Research history is persisted.
8. Streamlit displays the response.

## Interview Questions

### Why multi-agent architecture?

Specialized agents separate IPO, stock and news
responsibilities. Independent execution improves
modularity and supports concurrent processing.

### Why hybrid RAG?

Vector search captures semantic similarity.
BM25 captures exact financial terminology.
Reciprocal Rank Fusion combines their rankings.

### Why reranking?

A cross-encoder evaluates query-document relevance
more directly than initial retrieval scores.

### How do you reduce hallucinations?

Structured schemas, bounded evidence context,
citation validation, claim verification, missing-data
handling and deterministic financial calculations.

These techniques reduce hallucination risk but
cannot eliminate it completely.

### How do you implement persistent memory?

PostgreSQL stores preferences, watchlists,
research history and financial alerts.

Supported preferences are retrieved during research
execution to personalize presentation.

### How do you optimize performance?

Parallel agent execution, concurrent provider
requests, TTL caching, batched embeddings
and persistent vector indexes.

### How do you handle failures?

Capture worker failures independently, return partial
results and preserve available worker responses
when supervisor synthesis fails.

### How do you evaluate RAG?

Compare semantic retrieval, hybrid retrieval and
reranked retrieval using page-level Precision@K,
Recall@K, Hit Rate and Mean Reciprocal Rank.

The initial evaluation dataset is small and does
not establish production-level accuracy.

### What were the main challenges?

- Inconsistent financial provider data
- Missing and outdated GMP information
- Prospectus discovery and PDF validation
- LLM rate limits and context constraints
- Financial arithmetic hallucinations
- Structured output validation
- Agent execution failures

### Is the project production-ready?

It is a working local MVP.

Production deployment requires authentication,
authorization, stronger freshness controls,
scalable background processing and broader evaluation.

## Demonstrated Results

- 24 REST endpoints registered
- 11 of 11 frontend smoke tests passed
- Live stock and news multi-agent synthesis
- Observed multi-agent execution time: 75.16 seconds
- Prospectus answer with PDF page 123 citation
- One of one generated claims passed verification

These are observed test results, not guaranteed
performance or overall accuracy benchmarks.

## Resume Bullet Points

- Developed a multi-agent financial research platform
  with parallel execution, intent-based routing
  and supervisor-driven synthesis.

- Implemented advanced RAG using hybrid BM25 and
  vector retrieval, Reciprocal Rank Fusion,
  cross-encoder reranking and evidence verification.

- Engineered deterministic financial pipelines,
  risk screening, persistent memory, TTL caching
  and automated financial alerts.

- Built 24 REST endpoints and 11 frontend modules
  with PostgreSQL persistence, request tracing
  and graceful failure handling.
