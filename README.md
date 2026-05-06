# Bigdata Agents API - Developer Workshop

Build intelligent financial research agents with the Bigdata Agents API.

**Resources:** [API Docs](https://docs.bigdata.com/api-reference/research-agent/research-agent) | [Developer Platform](https://platform.bigdata.com) | [Workshop Slides](slides/building_bigdata_slides.pdf)

## Quick Start

### 1. Install uv (Python Package Manager)

This project uses [uv](https://docs.astral.sh/uv/) for fast, reliable dependency management.

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Or with Homebrew
brew install uv
```

### 2. Set Up the Environment

```bash
# Clone the repository
git clone <repository-url>
cd bigdata-workshop

# Create virtual environment and install dependencies
uv sync
```

This will create a `.venv` directory and install all dependencies from `pyproject.toml`.

**Alternative:** Use Google Colab

### 3. Run Your First Query

Open any notebook and paste your API key in the setup cell:

```python
import httpx

API_KEY = "your-api-key-here"  # Paste your API key here

client = httpx.Client(
    base_url="https://agents.bigdata.com",
    headers={"X-API-Key": API_KEY},
    timeout=300.0,
)

# Execute a research query
with client.stream("POST", "/v1/research-agent", json={
    "message": "What are the latest AI chip developments from NVIDIA?",
    "research_effort": "standard",
    "model_name": "base",
}) as response:
    for line in response.iter_lines():
        if line.startswith("data: "):
            print(line[6:])
```

---

## Workshop Notebooks

| # | Notebook | Focus | Core Features |
|---|----------|-------|---------------|
| 1 | [01_getting_started](notebooks/01_getting_started.ipynb) | API fundamentals | SSE streaming, message types |
| 2 | [02_financial_research](notebooks/02_financial_research.ipynb) | Financial agent use cases | Grounding, follow-ups, filtering |
| 3 | [03_workflow_templates](notebooks/03_workflow_templates.ipynb) | Automation & scale | Research plans, multi-agent, map-reduce |
| 4 | [04_code_execution_charts](notebooks/04_code_execution_charts.ipynb) | **Bonus**: Charts | Python execution, Vega-Lite charts |
| 5 | [05_data_analysis](notebooks/05_data_analysis.ipynb) | **Bonus**: Data analysis | `bigdata_data` library, screening, multi-period statistics |

### Workshop Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│  01 - Getting Started                                                   │
│  Learn the fundamentals: API setup, SSE streaming, message types        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  02 - Financial Research Use Cases                                      │
│  Build your financial agent harness with core features:                 │
│  • Grounding: Inline source citations for every claim                   │
│  • Follow-ups: Multi-turn conversations with chat_id                    │
│  • Filtering: Entity, time, document type filtering                     │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  03 - Workflow Templates & Multi-Agent Architecture                     │
│  Scale and automate your research:                                      │
│  • Templates: Reusable, parameterized research prompts                  │
│  • Research Plans: Steerability and reproducibility                     │
│  • Max Mode: Multi-agent orchestration with subagents                   │
│  • Map-Reduce: Portfolio-scale parallel analysis                        │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  04 - Code Execution & Charts (Bonus)                                   │
│  Visualize results from the sandbox:                                    │
│  • Python code execution in sandboxed environment                       │
│  • Vega-Lite chart generation and rendering                             │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  05 - Financial Data Analysis (Bonus)                                   │
│  Analyze data programmatically inside the sandbox:                      │
│  • bigdata_data: fetch DataFrames directly in Python                    │
│  • Screening, batched metric pulls, multi-period statistics             │
└─────────────────────────────────────────────────────────────────────────┘
```

### Shared Utilities

The `notebooks/utils/` module provides reusable helpers:

| Module | Purpose |
|--------|---------|
| `client.py` | API client setup with environment configuration |
| `entities.py` | Entity ID reference (NVIDIA, Apple, etc.) |
| `research.py` | Research agent execution with result parsing |
| `workflows.py` | Workflow/template execution and map-reduce |
| `charts.py` | Vega-Lite chart rendering with Altair |
| `stream.py` | SSE stream parsing utilities |
| `summary.py` | Result formatting and display helpers |

---

## API Reference

### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/v1/research-agent` | POST | Execute research queries with streaming |
| `/v1/workflow/templates` | GET/POST | List/create workflow templates |
| `/v1/workflow/templates/{id}` | GET/PUT/DELETE | Manage individual templates |
| `/v1/workflow/templates/{id}/clone` | POST | Clone a template |
| `/v1/workflow/templates/community` | GET | Browse community templates |
| `/v1/workflow/execute` | POST | Execute a workflow |

### Authentication

All requests require an API key in the `X-API-Key` header. You can get an API key from the Developer Platform at [platform.bigdata.com](https://platform.bigdata.com).

```python
headers = {"X-API-Key": "your-api-key"}
```

### Research Effort Levels

| Level | Description | Use Case |
|-------|-------------|----------|
| `lite` | Quick, single-pass research | Simple questions, real-time responses |
| `standard` | Balanced depth and speed | Most research tasks |

### Message Types

Streaming responses contain these message types:

| Type | Description |
|------|-------------|
| `THINKING` | Agent's reasoning process |
| `ACTION` | Tool invocation |
| `AUDIT` | Tool execution details and results |
| `ANSWER` | Generated response text |
| `GROUNDING` | Source references with positions |
| `PLANNING` | Research plan status updates |
| `COMPLETE` | Execution finished with consumption stats |
| `ERROR` | Fatal error |
| `TOOL_ERROR` | Recoverable error from a specific tool |
| `LLM_RETRY` | Notification of a retry |
| `STRUCTURED_OUTPUT` | Structured data extraction results |
| `CHART` | Vega-Lite chart specification (preview) |

---

## Common Entity IDs

Use these entity IDs for filtering research to specific companies:

| Company | Entity ID | Ticker |
|---------|-----------|--------|
| NVIDIA | DD3BB1 | NVDA |
| Apple | D8442A | AAPL |
| Microsoft | 228D42 | MSFT |
| Alphabet | 4F0C43 | GOOGL |
| Amazon | 619D43 | AMZN |
| Meta | 12E454 | META |
| Tesla | 9F6B8C | TSLA |

---

## Data Packages

The API provides access to premium financial data sources:

| Package | Content |
|---------|---------|
| **Factset Transcripts** | Earnings calls, investor conferences |
| **SEC Filings** | 10-K, 10-Q, 8-K regulatory filings |
| **Financial Newswires** | Benzinga, The Fly, FXStreet |
| **Corporate Communications** | Press releases, presentations |
| **S&P Capital IQ** | Regulatory filings and transcripts |
| **Quartr** | Investor relations content |
| ... | ... |

