# DCKAP Autonomous Support Investigation Agent

A locally runnable, Dockerized LangGraph agent that investigates customer-support tickets using ~28K historical cases, maintains short- and long-term memory, calls tools autonomously, and grows its knowledge base as new cases are resolved.

---

## Installation & Setup

### Prerequisites

| Requirement | Version |
|---|---|
| Docker | 24+ |
| Docker Compose | v2 (bundled with Docker Desktop) |
| Anthropic API key | Required — get one free at [console.anthropic.com](https://console.anthropic.com) |
| LangSmith API key | Optional (for cloud evaluation tracing) |

---

### Step 1 — Clone the repository

```bash
git clone https://github.com/farook911/langchain-project.git
cd langchain-project
```

### Step 2 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and choose your LLM provider — **pick one, set its key**:

```env
# --- Choose provider: groq | anthropic | google ---
LLM_PROVIDER=groq

# Groq (FREE) — https://console.groq.com
GROQ_API_KEY=gsk_...

# Anthropic Claude — https://console.anthropic.com
# ANTHROPIC_API_KEY=sk-ant-...

# Google Gemini (FREE tier) — https://aistudio.google.com
# GOOGLE_API_KEY=AIza...
```

You only need the key for the provider you selected. Everything else has working defaults.

### Step 3 — Build the Docker image

```bash
docker compose build agent
```

> This bakes the `all-MiniLM-L6-v2` embedding model into the image (~400 MB download, one-time only).

### Step 4 — Start ChromaDB

```bash
docker compose up -d chromadb
```

Wait for the healthcheck to pass (a few seconds):

```bash
docker compose ps   # chromadb should show status "healthy"
```

### Step 5 — Ingest the dataset

This downloads the [Tobi-Bueck/customer-support-tickets](https://huggingface.co/datasets/Tobi-Bueck/customer-support-tickets) dataset from Hugging Face and indexes it into ChromaDB.

```bash
# Full dataset (~28 000 tickets) — takes 15–25 min on first run
docker compose --profile ingest run ingest

# Quick start: ingest only 500 tickets for testing
docker compose --profile ingest run --entrypoint "" ingest \
  python scripts/ingest.py --limit 500

# Skip re-ingestion if already done
docker compose --profile ingest run --entrypoint "" ingest \
  python scripts/ingest.py --skip-existing
```

### Step 6 — Run the agent

```bash
# Investigate a new support ticket
docker compose run agent investigate \
  --subject "Cannot log in to my account" \
  --body "I keep getting Invalid credentials error since yesterday." \
  --customer "customer_42"

# Run the full demo (covers all 4 agent flows)
docker compose run agent demo

# Resume a ticket paused for clarification
docker compose run agent resume \
  --thread-id "thread_abc123" \
  --answer "My order number is 98765, placed on Dec 1st."

# Look up a stored case by ID
docker compose run agent show TICKET_ID

# Output structured JSON instead of rich terminal output
docker compose run agent investigate \
  --subject "Billing issue" \
  --body "I was double-charged this month." \
  --json
```

---

### Local (non-Docker) Setup

If you prefer to run without Docker:

```bash
# 1. Create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start ChromaDB locally
chroma run --port 8000 &

# 4. Configure environment
cp .env.example .env
# Set CHROMA_HOST=localhost in .env

# 5. Ingest the dataset
python scripts/ingest.py --limit 1000

# 6. Run the agent
python cli.py demo
python cli.py investigate --subject "Login issue" --body "Can't log in"
```

> **Python version:** 3.11+ recommended. 3.10 works but is untested.

---

## Architecture

### Graph Topology

```
intake → load_memory → retrieve → triage → investigate
                                              │
                              ┌───────────────┼──────────────────┐
                              ▼               ▼                  ▼
                           clarify         resolve         resolve
                           (interrupt)       │
                              │            evaluate
                              │              │
                              └─→ retrieve   ├─ passed → persist → END
                                            │
                                            └─ retry → retrieve → triage → investigate
                                               (max MAX_RETRIES times)
```

**Key properties:**
- `interrupt_before=["clarify"]`: graph pauses for human input; resumed via `Command(resume=answer)`.
- Retry loop: evaluator loops back to `retrieve → triage → investigate` up to `MAX_RETRIES` times.
- Retriever queries both `historical_tickets` and `resolved_cases` collections simultaneously.

### Agent Design Pattern

**ReAct + Plan-and-Execute hybrid.** The investigator node runs a tool-calling loop (up to 5 iterations) where the LLM autonomously selects tools. Skills are dynamically loaded as system-prompt modules — only the relevant skill is injected per node invocation.

---

## Stack

| Component | Technology |
|---|---|
| Orchestration | LangGraph 0.2+ |
| LLM | Claude Sonnet 5.5 (`claude-sonnet-5-5`) |
| Embeddings | `all-MiniLM-L6-v2` (local, via sentence-transformers) |
| Vector DB | ChromaDB (HTTP server in Docker) |
| Structured DB | SQLite via SQLAlchemy |
| Evaluation | LangSmith (optional) + local scoring |
| CLI | Typer + Rich |

---

## Tools (5 total)

| Tool | Purpose |
|---|---|
| `search_similar_tickets` | Semantic search across historical + resolved collections |
| `get_ticket_by_id` | Fetch a specific case from SQLite by ID |
| `get_customer_history` | Load customer profile + past cases |
| `compute_queue_stats` | Queue-level statistics (total, resolved rate, avg confidence) |
| `escalate_ticket` | Flag ticket as escalated with reason and priority routing |

The LLM decides when and which tools to invoke — no fixed sequence is hard-coded.

---

## Skills (4 dynamically loaded modules)

| Skill | Loaded when |
|---|---|
| `triage` | First pass — before classification exists |
| `investigation` | Medium/low priority tickets with enough evidence |
| `escalation` | Critical/high priority or when escalation_required=True |
| `customer_response` | Final response drafting |

---

## Minimum Output (per completed case)

```json
{
  "ticket_id": "...",
  "classification": { "queue": "technical", "type": "bug", "priority": "high", "tags": ["login"] },
  "evidence": ["hist_1234", "hist_5678"],
  "analysis": "Two historical cases match this login failure pattern...",
  "resolution": "Dear Customer, ...",
  "escalation": { "required": false, "reason": "" },
  "confidence": 0.82,
  "evaluation_scores": { "retrieval_relevance": 0.78, "overall": 0.815 }
}
```

---

## Project Structure

```
.
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── requirements.txt
├── cli.py                   # CLI: investigate / resume / show / demo
├── scripts/
│   └── ingest.py            # Dataset ingestion + ChromaDB indexing
└── src/
    ├── config.py
    ├── state.py             # LangGraph AgentState TypedDict
    ├── graph.py             # Graph builder, routing, compile
    ├── nodes/               # 9 graph nodes (intake → persist)
    ├── tools/               # 5 LangChain tools
    ├── skills/              # 4 dynamically loaded skill modules
    ├── memory/              # Short-term + long-term memory helpers
    ├── rag/                 # ChromaDB vectorstore wrapper
    └── evaluation/          # LangSmith-compatible evaluators
```