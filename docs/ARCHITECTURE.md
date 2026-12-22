# MarketMind AI — System Architecture

## 1. Presentation Layer

- Streamlit dashboard with 11 modules
- Command-line interface
- Structured research reports and citations

## 2. API Layer

- FastAPI with 24 REST endpoints
- Pydantic request validation
- Request tracing and error handling

## 3. Multi-Agent Workflow

1. Accept the natural-language query.
2. Identify IPO, stock and news intent.
3. Retrieve supported user preferences.
4. Execute selected worker agents concurrently.
5. Collect available research and errors.
6. Generate supervisor synthesis.
7. Preserve worker results if synthesis fails.
8. Persist available research history.

## 4. IPO Research Pipeline

1. Fetch exchange and supplementary provider data.
2. Normalize financial records.
3. Match and merge company information.
4. Classify IPO lifecycle and category.
5. Enrich GMP, subscription and fundamental data.
6. Calculate financial metrics deterministically.
7. Validate financial calculations.
8. Generate preliminary risk assessments.
9. Render reports with sources and limitations.

## 5. Prospectus Ingestion

1. Discover documents from trusted regulatory domains.
2. Validate URLs and redirects.
3. Download and validate PDF documents.
4. Check company identity and document type.
5. Generate SHA-256 document identifiers.
6. Extract page-level text using PyMuPDF.
7. Create overlapping page-aware chunks.
8. Generate BGE embeddings.
9. Persist embeddings and metadata in ChromaDB.

## 6. Advanced RAG

1. Resolve the indexed company and document.
2. Generate query embeddings.
3. Execute vector and BM25 retrieval.
4. Combine rankings using Reciprocal Rank Fusion.
5. Rerank candidates using a cross-encoder.
6. Construct bounded evidence context.
7. Generate structured financial claims.
8. Validate citation references.
9. Verify claims against retrieved evidence.
10. Reject unsupported claims.
11. Return supported claims with page-level citations.

## 7. Persistent Memory

PostgreSQL stores:

- Users
- Watchlists
- User preferences
- Research history
- Financial alerts

SQLAlchemy handles persistence.
Alembic handles schema migrations.

## 8. Financial Automation

APScheduler manages daily IPO reports and periodic
financial alert monitoring.

Alerts use deterministic threshold comparisons
and are deactivated after triggering.

## 9. Performance and Reliability

- Concurrent agent execution
- Parallel provider requests
- SQLite TTL caching
- Process-local duplicate request protection
- Rate limiting and retry infrastructure
- Batched embeddings
- Persistent vector indexes
- Partial-result handling

## 10. Observability

Structured JSON logs contain request IDs,
operation names, execution duration and status.

Logs are stored in data/logs.

## 11. Design Trade-offs

- Rule-based routing provides predictable agent selection
  but has limited natural-language coverage.
- Local embeddings reduce external API costs.
- Hybrid retrieval combines semantic and lexical search.
- Cross-encoder reranking introduces additional latency.
- Deterministic calculations reduce arithmetic errors.
- LLM claim verification is not independent fact-checking.
- Synchronous APIs simplify local development.
- Local execution avoids mandatory hosting costs.

## 12. Future Improvements

- Authentication and multi-user authorization
- Background task queues
- Stronger financial freshness enforcement
- Independent financial verification
- Official exchange data integration
- Document version and completeness management
- Expanded RAG evaluation datasets
- Persistent scheduling and reliable alert delivery
- Production deployment and monitoring
