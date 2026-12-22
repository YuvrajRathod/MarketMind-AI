# MarketMind AI

Multi-Agent Financial Intelligence & IPO Research Platform

MarketMind AI is an agentic financial research platform for Indian IPOs,
equities, financial news and prospectus document analysis.

## Key Features

- Multi-agent IPO, stock and financial news research
- Parallel agent execution and supervisor synthesis
- Mainboard, SME and InvIT research
- GMP, subscription and estimated listing gain analysis
- Deterministic financial calculations and risk screening
- Automated prospectus document ingestion
- Hybrid vector and BM25 retrieval
- Cross-encoder reranking and page-level citations
- Evidence-based financial claim verification
- Persistent user memory and personalization
- Watchlist and research history management
- Condition-based financial alerts
- Scheduled daily IPO reports
- SQLite caching, rate limiting and retry infrastructure
- Structured logging and request tracing
- FastAPI backend with 24 REST endpoints
- Streamlit frontend with 11 modules

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Package Management | uv |
| Agent Framework | Agno |
| LLM Provider | Groq |
| Supervisor Model | GPT-OSS-120B |
| Worker Model | GPT-OSS-20B |
| Embeddings | BAAI/bge-small-en-v1.5 |
| Vector Database | ChromaDB |
| Keyword Retrieval | BM25 |
| Reranking | MS MARCO MiniLM Cross-Encoder |
| PDF Processing | PyMuPDF |
| Validation | Pydantic |
| Backend | FastAPI |
| Frontend | Streamlit |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Cache | SQLite |
| Scheduling | APScheduler |
| HTTP Client | HTTPX |

## Architecture

```mermaid
flowchart TD
    UI[Streamlit Frontend] --> API[FastAPI]
    CLI[CLI] --> SERVICES[Application Services]
    API --> SERVICES
    SERVICES --> ROUTER[Intent Router]
    ROUTER --> SUP[Supervisor]
    SUP --> IPO[IPO Agent]
    SUP --> STOCK[Stock Agent]
    SUP --> NEWS[News Agent]
    IPO --> DATA[Financial Data Providers]
    STOCK --> DATA
    NEWS --> DATA
    IPO --> RAG[Prospectus RAG]
    SERVICES --> RAG
    RAG --> HYBRID[Hybrid Retrieval]
    HYBRID --> VECTOR[ChromaDB]
    HYBRID --> BM25[BM25 Index]
    HYBRID --> RERANK[Cross Encoder]
    RERANK --> VERIFY[Claim Verification]
    SERVICES --> MEMORY[Personalization Services]
    MEMORY --> PG[PostgreSQL]
    DATA --> CACHE[SQLite Cache]
    SCHEDULER[APScheduler] --> REPORTS[Reports and Alerts]
```

## Frontend Modules

1. Dashboard
2. AI Research
3. IPO Research
4. Stock Research
5. Financial News
6. Prospectus RAG
7. Watchlist
8. Alerts
9. Daily Reports
10. Research History
11. Settings

## Application Screenshots

### Dashboard
![Dashboard](docs/screenshots/dashboard.png)

### Multi-Agent AI Research
![AI Research](docs/screenshots/ai-research.png)

### IPO Research
![IPO Research](docs/screenshots/ipo-research.png)

### Advanced Prospectus RAG
![Prospectus RAG](docs/screenshots/prospectus-rag.png)

### Watchlist Management
![Watchlist](docs/screenshots/watchlist.png)

### FastAPI Swagger Documentation
![Swagger API](docs/screenshots/swagger-api.png)

## Local Setup

See [LOCAL_SETUP.md](LOCAL_SETUP.md).

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Interview Guide](docs/INTERVIEW_GUIDE.md)

## Validation Results

- 24 REST endpoints registered
- 11 of 11 frontend smoke tests passed
- PostgreSQL readiness verified
- Live multi-agent research execution verified
- Live prospectus RAG execution verified
- Page-level document citations demonstrated
- Worker and supervisor failure handling tested
- Financial calculation guardrails tested

## Limitations

- Local single-user MVP without production authentication
- Financial data may be delayed, incomplete or outdated
- GMP is unofficial and listing returns are not guaranteed
- Direct BSE provider integration remains unavailable
- Automatic ingestion of new prospectuses is partially validated
- Risk scores are heuristic and not backtested
- Claim verification does not guarantee factual accuracy
- Scheduler requires a continuously running local process
- Free-tier LLM usage is subject to provider limits
- Not all interactive UI actions have live end-to-end tests

## Disclaimer

MarketMind AI is an educational and research project.
It does not provide guaranteed investment recommendations
or professional financial advice.
