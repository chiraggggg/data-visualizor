# Visual Intelligence Platform — Complete Technical Documentation

## 1. Introduction

Visual Intelligence is a fully local-first, multi-agent GenAI platform capable of:

- Visualizing mathematical concepts
- Generating dynamic charts
- Creating workflow/process diagrams
- Performing web-grounded reasoning
- Building intelligent graph-based explanations
- Producing executable visualization code
- Running autonomous multi-agent pipelines
- Explaining generated outputs
- Self-healing failed visualizations

The platform uses:

- LangGraph for orchestration
- ChatLLM APIs for LLM + embeddings
- Pinecone (single-index strategy)
- FastAPI backend
- Next.js frontend
- Plotly + Mermaid visual rendering
- SQLite memory
- Local-first architecture

The system is designed to work without external cloud services except:

- ChatLLM APIs
- Pinecone

Everything else runs locally.

---

# 2. Core Features

## 2.1 Mathematical Visualization

Examples:

- Function plotting
- Symbolic algebra visualization
- Trigonometric graphs
- Fourier transforms
- Statistical distributions
- Matrix visualizations
- Differential equations
- 3D surface plots
- Vector field rendering

Technologies:

- SymPy
- NumPy
- Plotly
- ChatLLM

---

## 2.2 Process & Workflow Visualization

Examples:

- Authentication flowcharts
- AI pipelines
- DevOps workflows
- Distributed systems
- Business logic diagrams
- Multi-agent execution maps

Technologies:

- Mermaid.js
- LangGraph
- LLM-generated node-edge structures

---

## 2.3 Web-Grounded Intelligence

The system dynamically gathers internet data.

Flow:

1. Search web
2. Crawl pages
3. Extract clean content
4. Chunk documents
5. Generate embeddings
6. Store in Pinecone
7. Retrieve relevant context
8. Generate reasoning
9. Produce visualization

Technologies:

- DDGS
- Crawl4AI
- Trafilatura
- Pinecone

---

## 2.4 Self-Healing Code Generation

The system automatically:

1. Generates Plotly code
2. Executes safely
3. Detects errors
4. Sends traceback to DebuggerAgent
5. Repairs code
6. Re-runs visualization

This enables autonomous visualization correction.

---

## 2.5 Explainability Engine

The ExplainabilityAgent:

- Narrates visualizations
- Explains trends
- Detects anomalies
- Describes generated charts
- Converts technical outputs into human-readable explanations

---

# 3. System Architecture

## 3.1 High-Level Architecture

```text
Frontend (Next.js)
    ↓
FastAPI Gateway
    ↓
LangGraph Supervisor
    ↓
┌────────────────────────────┐
│ Multi-Agent System         │
├────────────────────────────┤
│ WebResearchAgent           │
│ EmbeddingAgent             │
│ RetrievalAgent             │
│ MathAgent                  │
│ ProcessAgent               │
│ ChartSelectorAgent         │
│ CoderAgent                 │
│ DebuggerAgent              │
│ ExplainabilityAgent        │
└────────────────────────────┘
    ↓
Pinecone + SQLite + Local Runtime
```

---

# 4. Complete Technology Stack

## 4.1 Frontend

| Technology | Purpose |
|---|---|
| Next.js 16 | Frontend framework |
| React 19 | UI rendering |
| TailwindCSS 4 | Styling |
| Plotly.js | Dynamic charts |
| Mermaid.js | Flow diagrams |
| Zustand | State management |
| Framer Motion | Animations |
| Axios | API requests |
| WebSockets | Real-time updates |
| Sonner | Notifications |

---

## 4.2 Backend

| Technology | Purpose |
|---|---|
| Python 3.12 | Core runtime |
| FastAPI | API server |
| LangGraph | Multi-agent orchestration |
| LangChain | Agent tooling |
| Uvicorn | ASGI server |
| Pydantic v2 | Validation |
| AsyncIO | Concurrency |

---

## 4.3 AI Layer

| Technology | Purpose |
|---|---|
| ChatLLM APIs | LLM access |
| ChatLLM Embeddings | Vector embeddings |
| GPT / Claude / DeepSeek models | Reasoning |

---

## 4.4 Data Layer

| Technology | Purpose |
|---|---|
| Pinecone | Vector storage |
| SQLite | Local memory |
| JSON cache | Intermediate storage |

---

## 4.5 Web Intelligence Layer

| Technology | Purpose |
|---|---|
| DDGS | Web search |
| Crawl4AI | Crawling |
| Trafilatura | Text extraction |

---

# 5. Folder Structure

```text
project-root/
│
├── backend/
│   ├── agents/
│   ├── api/
│   ├── llm/
│   ├── retrieval/
│   ├── memory/
│   ├── sandbox/
│   ├── utils/
│   ├── main.py
│   ├── config.py
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── store/
│   │   ├── lib/
│   │   └── styles/
│   ├── package.json
│   └── .env.local
│
├── docker-compose.yml
└── README.md
```

---

# 6. Required Software Installation

## 6.1 Install Node.js

Required:

- Node.js 22 LTS

Download:

https://nodejs.org/

Verify:

```bash
node -v
npm -v
```

---

## 6.2 Install Python

Required:

- Python 3.12

Download:

https://www.python.org/downloads/

Verify:

```bash
python --version
```

---

## 6.3 Install Git

Download:

https://git-scm.com/downloads

Verify:

```bash
git --version
```

---

## 6.4 Install Docker (Optional)

Required for containerized deployment.

Download:

https://www.docker.com/products/docker-desktop/

Verify:

```bash
docker --version
docker compose version
```

---

# 7. API Keys & Accounts

## 7.1 ChatLLM API

Required for:

- LLM generation
- Embeddings

Get key from:

https://apps.abacus.ai

Required values:

```env
CHATLLM_API_KEY=
CHATLLM_BASE_URL=
CHATLLM_MODEL=
CHATLLM_EMBEDDING_MODEL=
```

---

## 7.2 Pinecone

Required for vector storage.

Create:

- Single index only (free tier)

Recommended:

```text
Dimension: 1536
Metric: cosine
```

Required values:

```env
PINECONE_API_KEY=
PINECONE_INDEX_NAME=
```

---

# 8. Environment Configuration

## 8.1 Backend `.env`

```env
CHATLLM_API_KEY=your_key
CHATLLM_BASE_URL=https://api.chatllm.ai/v1
CHATLLM_MODEL=gpt-4o-mini
CHATLLM_EMBEDDING_MODEL=text-embedding-3-small

PINECONE_API_KEY=your_key
PINECONE_INDEX_NAME=visual-intelligence

SQLITE_DB_PATH=data/memory.db

MAX_ITERATIONS=3
DEBUG=true
```

---

## 8.2 Frontend `.env.local`

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

---

# 9. Backend Installation

## 9.1 Create Virtual Environment

Linux/macOS:

```bash
python -m venv venv
source venv/bin/activate
```

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

---

## 9.2 Install Dependencies

```bash
pip install -r requirements.txt
```

---

## 9.3 Start Backend

```bash
python main.py
```

OR:

```bash
uvicorn main:app --reload
```

Backend runs on:

```text
http://localhost:8000
```

---

# 10. Frontend Installation

## 10.1 Install Packages

```bash
npm install
```

---

## 10.2 Start Frontend

```bash
npm run dev
```

Frontend runs on:

```text
http://localhost:3000
```

---

# 11. Docker Deployment

## 11.1 Start Entire Stack

```bash
docker compose up --build
```

---

## 11.2 Stop Stack

```bash
docker compose down
```

---

# 12. Agent System Documentation

## 12.1 Supervisor Agent

Responsibilities:

- Query classification
- Agent routing
- Workflow orchestration
- State management
- Error routing
- Multi-step coordination

Powered by:

- LangGraph

---

## 12.2 WebResearchAgent

Responsibilities:

- Search internet
- Crawl pages
- Extract content
- Build source metadata

Libraries:

- DDGS
- Crawl4AI
- Trafilatura

---

## 12.3 EmbeddingAgent

Responsibilities:

- Chunk text
- Generate embeddings
- Store vectors
- Manage namespaces

Flow:

```text
Content → Chunk → Embed → Pinecone
```

---

## 12.4 RetrievalAgent

Responsibilities:

- Query Pinecone
- Retrieve semantic context
- Cache memory
- Build RAG context

---

## 12.5 MathAgent

Responsibilities:

- Solve symbolic math
- Build structured chart data
- Evaluate equations
- Generate plotting-ready datasets

Libraries:

- SymPy
- NumPy

---

## 12.6 ProcessAgent

Responsibilities:

- Build Mermaid diagrams
- Create node-edge structures
- Generate workflow visualizations

---

## 12.7 ChartSelectorAgent

Responsibilities:

- Detect best visualization type
- Match data → chart
- Infer optimal graph layouts

Supported:

- Line charts
- Scatter plots
- Heatmaps
- Sankey diagrams
- Radar charts
- Network graphs
- Mermaid diagrams
- 3D surfaces

---

## 12.8 CoderAgent

Responsibilities:

- Generate Plotly code
- Execute sandboxed code
- Return Plotly JSON

Security:

- AST validation
- Dangerous import blocking
- Restricted execution

---

## 12.9 DebuggerAgent

Responsibilities:

- Analyze traceback
- Repair code
- Retry execution
- Self-heal failures

---

## 12.10 ExplainabilityAgent

Responsibilities:

- Human-readable summaries
- Trend analysis
- Insight extraction
- Final narrative generation

---

# 13. LangGraph Workflow

## 13.1 Flow Diagram

```text
User Query
    ↓
WebResearchAgent
    ↓
EmbeddingAgent
    ↓
RetrievalAgent
    ↓
┌─────────────┬─────────────┐
│             │             │
MathAgent   ProcessAgent   General
│             │             │
└──────┬──────┴─────────────┘
       ↓
ChartSelectorAgent
       ↓
CoderAgent
       ↓
┌───────────────┐
│ Error?        │
├───────┬───────┤
│ Yes   │ No    │
↓       ↓
Debugger Explainability
│
└────→ Retry
```

---

# 14. Pinecone Strategy

## 14.1 Single Index Architecture

Because Pinecone free tier allows one index, namespaces are used.

Example:

```text
visual-intelligence
├── math
├── process
├── general
├── data
├── workflows
└── user-session-* 
```

---

## 14.2 Namespace Routing

Query type determines namespace selection.

Example:

```python
if query_type == "math":
    namespace = "math"
```

---

# 15. SQLite Memory System

## 15.1 Purpose

Stores:

- User sessions
- Previous visualizations
- Query history
- Cached results
- Intermediate reasoning

---

## 15.2 Advantages

- Fully local
- Lightweight
- Fast
- No external dependency

---

# 16. Visualization System

## 16.1 Plotly Renderer

Used for:

- Data charts
- Scientific graphs
- Interactive analytics

Features:

- Zoom
- Pan
- Export
- Hover tooltips
- 3D rendering

---

## 16.2 Mermaid Renderer

Used for:

- Flowcharts
- Sequence diagrams
- Architecture diagrams
- State diagrams

---

# 17. Frontend Architecture

## 17.1 Main Panels

### Chat Panel

Handles:

- Query input
- Chat history
- Session tracking

---

### Visualization Panel

Handles:

- Plotly rendering
- Mermaid rendering
- Dynamic graph display

---

### Reasoning Panel

Displays:

- Agent traces
- Execution path
- Real-time events

---

### Code Panel

Displays:

- Generated Plotly code
- Debugged code
- Execution output

---

# 18. Real-Time Streaming

## 18.1 WebSocket Events

Example:

```json
{
  "event": "agent_started",
  "agent": "math_agent",
  "timestamp": 171234234
}
```

---

## 18.2 Benefits

- Live updates
- Transparent execution
- Better UX
- Agent visibility

---

# 19. Security Architecture

## 19.1 Code Sandbox

Generated Python code is:

- Parsed with AST
- Validated
- Restricted
- Executed in subprocess

Blocked:

- os module
- subprocess
- filesystem access
- network access

---

## 19.2 Validation Layer

Prevents:

- Arbitrary execution
- Prompt injection
- Unsafe imports
- Malicious runtime behavior

---

# 20. Performance Optimization

## 20.1 Async Architecture

The backend uses:

- AsyncIO
- Concurrent crawling
- Parallel agent execution

---

## 20.2 Caching

SQLite caching reduces:

- Embedding duplication
- Retrieval latency
- LLM calls

---

# 21. Scaling Strategy

## 21.1 Horizontal Scaling

Possible future upgrades:

- Redis queues
- Celery workers
- Kubernetes
- Distributed LangGraph

---

## 21.2 GPU Support

Future local models:

- Ollama
- vLLM
- Local embeddings

---

# 22. Development Workflow

## 22.1 Recommended Process

1. Start backend
2. Start frontend
3. Open browser
4. Submit query
5. Observe reasoning
6. Debug if needed

---

# 23. Example Queries

## Mathematics

```text
Plot y = sin(x) * cos(2x)
```

---

## Process Diagram

```text
Visualize OAuth authentication workflow
```

---

## Statistics

```text
Show normal distribution with mean 0 and std deviation 1
```

---

## AI Architecture

```text
Create a diagram of a RAG pipeline
```

---

# 24. Troubleshooting

## Backend not starting

Check:

```bash
python --version
pip install -r requirements.txt
```

---

## Pinecone errors

Check:

- API key
- Index name
- Internet access

---

## Frontend cannot connect

Verify:

```env
NEXT_PUBLIC_API_URL
```

---

## Mermaid not rendering

Check browser console.

Usually caused by malformed Mermaid syntax.

---

## Plotly chart blank

Possible causes:

- Invalid chart JSON
- Plotly execution failure
- Missing data arrays

---

# 25. Recommended Hardware

## Minimum

- 8GB RAM
- 4-core CPU
- SSD storage

---

## Recommended

- 16GB+ RAM
- 8-core CPU
- Dedicated GPU
- NVMe SSD

---

# 26. Future Expansion Ideas

## Planned Features

- Voice interaction
- Real-time collaborative sessions
- Multi-user memory
- Local model support
- Graph neural reasoning
- Knowledge graph builder
- Browser automation agents
- Autonomous report generation
- PDF exports
- Temporal graph visualization

---

# 27. Production Recommendations

## Recommended Additions

- Nginx reverse proxy
- HTTPS certificates
- Redis cache
- Docker Swarm/Kubernetes
- Monitoring stack
- Structured logging
- Authentication system
- Rate limiting

---

# 28. Recommended Production Stack

```text
Frontend:
Next.js + Vercel/self-host

Backend:
FastAPI + Gunicorn + Uvicorn

Data:
Pinecone + SQLite/Postgres

Infrastructure:
Docker + Nginx
```

---

# 29. Final System Summary

This platform is:

- Local-first
- Agentic
- Multi-modal
- Autonomous
- Self-healing
- Web-grounded
- Explainable
- Scalable
- Real-time
- Modern

It combines:

- AI reasoning
- Autonomous retrieval
- Visualization generation
- Dynamic execution
- Human-readable explanation

into a single unified intelligent visualization engine.

---

# 30. Recommended Next Steps

## Immediate

1. Clone project
2. Configure API keys
3. Start backend
4. Start frontend
5. Test example queries

---

## After MVP

1. Add authentication
2. Add persistent user accounts
3. Add GPU acceleration
4. Add local model support
5. Add collaborative workspaces
6. Add export features
7. Add graph databases
8. Add advanced agent memory

---

# 31. Conclusion

Visual Intelligence is designed as a next-generation autonomous visualization and reasoning platform.

Unlike traditional charting applications, this system:

- Understands intent
- Researches dynamically
- Retrieves semantic knowledge
- Generates visual logic autonomously
- Repairs itself
- Explains outputs naturally

The architecture is modular and production-ready, enabling future expansion into:

- autonomous AI research systems,
- graph intelligence engines,
- enterprise visualization platforms,
- and advanced multi-agent ecosystems.