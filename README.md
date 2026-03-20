# MatClaw — Autonomous Agentic OS for MATLAB

[![pipeline status](https://gitlab.com/matclaw1/matclaw/badges/main/pipeline.svg)](https://gitlab.com/matclaw1/matclaw/-/pipelines)
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![NVIDIA Nemotron](https://img.shields.io/badge/LLM-NVIDIA%20Nemotron-76b900?logo=nvidia)](https://developer.nvidia.com/nemotron)
[![GitLab AI Hackathon](https://img.shields.io/badge/GitLab%20AI%20Hackathon-2026-fc6d26?logo=gitlab)](https://gitlab.devpost.com)
[![MCP Protocol](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-blueviolet)](https://modelcontextprotocol.io)
[![GitLab Duo](https://img.shields.io/badge/GitLab%20Duo-AI%20Powered-fc6d26?logo=gitlab)](GITLAB_DUO.md)

**MatClaw is the first Autonomous Agentic OS for MATLAB engineers.** It runs a persistent **Research–Plan–Implement (RPI)** loop: research context from long-term memory → plan actions → execute against a live MATLAB kernel — with self-correction, GitLab-native integration, and autonomous bug filing.

---

## 🏗️ Architecture

```mermaid
graph TD
    User["👤 User / Streamlit UI"] -->|Natural language| NL["NL Router\n(NVIDIA Nemotron)"]
    NL -->|intent| RPI["RPIExecutor\n(Research → Plan → Implement)"]

    RPI -->|Research| KB[("ChromaDB\nKnowledge Base")]
    RPI -->|Execute skill| Bridge["MatlabBridge\n(thread-safe engine)"]
    Bridge -->|live kernel| MATLAB["🔬 MATLAB R2025b"]

    RPI -->|lessons learned| KB
    RPI -->|on bug fix| GitLab["🦊 GitLab Issues\n(auto-filed)"]

    Debug["Debug Agent\n(autonomous fix)"] -->|patches .m file| Bridge
    Debug -->|stores fix| KB
    Debug -->|files issue| GitLab

    MCP["MCP Server\n(port 9901)"] -->|tools| RPI
    NAT["NVIDIA NAT\n(ReAct agent)"] -->|calls| MCP

    CI["GitLab CI/CD\n(.gitlab-ci.yml)"] -->|lint + test + smoke| RPI
    CI -->|artifacts| Artifacts["📊 Plots + Lab Journal"]
```

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| **RPI Loop** | Research (ChromaDB + lessons) → Plan → Execute against live MATLAB kernel |
| **7 Skills** | PID optimizer, workspace auditor, signal analyzer, code reviewer, report generator, GitLab reporter, Simulink runner |
| **Autonomous Debug** | Detects MATLAB errors, applies heuristic + LLM fix, sandboxes, applies with `.bak` backup |
| **GitLab Integration** | Auto-files Issues on bug fixes; posts code review as MR comments; CI pipeline with artifact publishing |
| **Long-Term Memory** | ChromaDB semantic store + SQLite experiments + LLM-powered consolidation of lessons |
| **MCP Protocol** | 20+ tools exposed via Model Context Protocol — drive MATLAB from any LLM client |
| **NVIDIA Nemotron** | Powers the NL router for intent classification (run_skill / execute_code / analyze_file) |

---

## 🛠️ Skills

| Skill | Trigger | What it does |
|-------|---------|-------------|
| `pid_optimizer` | "run pid optimizer" | Tune Kp/Ki/Kd via observation loop; reaches target rise time & overshoot |
| `workspace_auditor` | "audit workspace" | Scan MATLAB workspace: variable sizes, OOM risk, license status |
| `signal_analyzer` | "analyze signal X" | FFT + spectral analysis: dominant frequency, harmonics, SNR, power spectrum plot |
| `code_reviewer` | "review matclaw_demo.m" | Static analysis + LLM review: quality score (0–100), issues by line, MR comment |
| `report_generator` | "generate report" | Compile lessons learned + plots into Markdown report |
| `gitlab_reporter` | "file issue" / auto | Auto-file GitLab Issues on bug fixes; post MR review comments |
| `simulink_runner` | "simulate my_model" | Load-compile-run a `.slx` Simulink model |

---

## 🦊 GitLab Integration

MatClaw is deeply integrated with GitLab — it doesn't just *live* on GitLab, it *uses* GitLab as part of the engineering workflow:

### Auto-File Issues on Bug Fixes
When the debug agent autonomously fixes a MATLAB bug, it immediately files a GitLab Issue:

```
🐛 [MatClaw Auto-Fix] undefined_function in `test.m`

**File:** /matlab/test.m
**Error type:** `undefined_function`

### Original Error
Undefined variable 'EvolvedData' on line 7.

### Fix Applied
Added variable declaration with nargin guard.
```

### MR Code Review Comments
Running `code_reviewer` on a `.m` file posts findings directly to the active Merge Request:

```markdown
## 🔍 MatClaw Code Review — `pid_controller.m`
**Score:** 82/100 (Grade B) | Lines: 45 | Functions: 2 | Comments: 22%

| Line | Severity | Message |
|------|----------|---------|
| 12   | 🟡 warning | Magic number 9.81 — consider named constant GRAVITY |
| 27   | 🔴 error   | Undeclared variable 'output_buffer' |
```

### CI/CD Pipeline
Every push triggers: **lint → test → build → smoke**

- Tests run with mocked MATLAB bridge — no engine required in CI
- Artifacts: `data/plots/`, `LAB_JOURNAL.md`, built wheel
- Green pipeline badge at top of this README

Set environment variables in GitLab CI/CD settings:
```ini
GITLAB_TOKEN=glpat-...
GITLAB_PROJECT_ID=matclaw1/matclaw
GITLAB_MR_IID=42
NVIDIA_API_KEY=nvapi-...
```

---

## 🚀 Quick Start

### Requirements
- Python 3.12+
- MATLAB R2023a+ with Python engine installed
- `NVIDIA_API_KEY` for Nemotron NL routing

### Install
```bash
git clone https://gitlab.com/matclaw1/matclaw.git
cd matclaw
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

### Configure `.env`
```ini
NVIDIA_API_KEY=nvapi-...
GITLAB_TOKEN=glpat-...
GITLAB_PROJECT_ID=matclaw1/matclaw
MATCLAW_MATLAB__SESSION_NAME=MatClawShared
```

### Install MATLAB Engine (one-time)
In your **MATLAB Command Window**:
```matlab
cd(fullfile(matlabroot,'extern','engines','python'))
system('pip install .')
```

### Launch
```bash
# Streamlit UI
streamlit run src/matclaw/ui/app.py

# MCP server (for NVIDIA NAT or other LLM clients)
python -m src.matclaw.mcp.server --http
# → http://127.0.0.1:9901/mcp
```

### Try in the UI
```
"run pid optimizer"          → PID tuning with conversational results
"audit workspace"            → workspace variable analysis
"analyze signal wave_sin"    → FFT spectral analysis
"review matclaw_demo.m"      → code quality score + issues
"check test.m"               → autonomous analyze → fix → run pipeline
"file issue"                 → file a GitLab Issue manually
```

---

## 🧩 Adding a New Skill

MatClaw auto-discovers skills — **no core code changes needed**:

```
src/matclaw/skills/my_skill/
├── SKILL.md        ← Instructions for the agent (when/how to use)
├── logic.py        ← research() + plan() + execute() + run()
└── templates/
    └── my_code.m   ← MATLAB template (optional)
```

`logic.py` contract:
```python
def research(matlab_bridge, **kwargs) -> dict: ...
def plan(research_data, **kwargs) -> dict: ...
def execute(matlab_bridge, plan_data, **kwargs) -> SkillResult: ...
def run(matlab_bridge, **kwargs) -> SkillResult:
    return execute(matlab_bridge, plan(research(matlab_bridge, **kwargs), **kwargs), **kwargs)
```

Restart → skill is auto-discovered by `list_skills()` and immediately available in Streamlit, MCP server, NL router, and CI smoke tests.

---

## 🧠 Long-Term Memory

MatClaw remembers across sessions:

```
"what PID gains worked best last month?"
→ ChromaDB semantic search
→ "Kp=1.2, Ki=0.3, Kd=0.05 gave settling_time=2.1s on 2026-02-15"

"consolidate memory"
→ LLM analyzes last 20 PID experiments
→ Stores: "When Kp > 1.5, system oscillates. Optimal Kd range: 0.03–0.07."
```

Storage layers:
- **ChromaDB** (`matclaw_knowledge`) — typed semantic entries: `result / lesson / strategy / failure / debug_fix`
- **SQLite** (`.matclaw_experiments.sqlite3`) — timestamped runs with metrics, trends, best-experiment queries
- **LAB_JOURNAL.md** — append-only human-readable audit log of every autonomous action

---

## 🤖 NVIDIA Nemotron + NeMo Agent Toolkit

MatClaw uses **NVIDIA Nemotron** for NL routing and supports **NVIDIA NeMo Agent Toolkit (NAT)**:

```bash
# Start MCP server
python -m src.matclaw.mcp.server --http

# Run NAT ReAct agent
nat run --config workflows/nat_matclaw_mcp.yml \
  --input "Analyze my signal and optimize the PID controller"
```

NAT autonomously chains:
1. `run_signal_analyzer()` → finds 60 Hz interference
2. `run_workspace_auditor()` → checks memory before heavy run
3. `run_pid_optimizer()` → tunes gains, returns conversational result

Configure: `MATCLAW_LLM__PROVIDER=nvidia`, `MATCLAW_LLM__MODEL=nvidia/nvidia-nemotron-nano-9b-v2`

---

## 📁 Project Structure

```
matclaw/
├── .gitlab-ci.yml              ← CI: lint + test + build + smoke
├── src/matclaw/
│   ├── skills/
│   │   ├── pid_optimizer/      ← PID tuning
│   │   ├── workspace_auditor/  ← Memory/license audit
│   │   ├── signal_analyzer/    ← FFT spectral analysis ✨
│   │   ├── code_reviewer/      ← Static + LLM code review ✨
│   │   ├── gitlab_reporter/    ← GitLab Issues + MR comments ✨
│   │   ├── report_generator/   ← Markdown report compilation
│   │   └── simulink_runner/    ← Simulink model simulation
│   ├── core/rpi_executor.py    ← Research → Plan → Execute orchestrator
│   ├── debug/debug_agent.py    ← Autonomous MATLAB error recovery
│   ├── memory/knowledge_base.py← Typed semantic knowledge (ChromaDB)
│   ├── gateways/nl_router.py   ← NVIDIA Nemotron intent classification
│   ├── mcp/server.py           ← 20+ MCP tools for LLM clients
│   └── ui/app.py               ← Streamlit control plane
├── tests/                      ← pytest suite (24 tests, no MATLAB required)
├── matlab/                     ← Demo .m files (matclaw_demo.m, etc.)
└── LAB_JOURNAL.md              ← Autonomous run audit log
```

---

## 🏆 GitLab AI Hackathon 2026

Submitted to [gitlab.devpost.com](https://gitlab.devpost.com)

**What makes MatClaw stand out:**
- 🦊 **GitLab-first** — CI pipeline, auto-issues, MR comments are core features, not add-ons
- 🤖 **Truly autonomous** — the agent fixes bugs AND files the ticket, no human required
- 🧠 **Gets smarter** — long-term memory means every run makes the next one better
- 🔌 **Extensible** — new engineering domain in one folder, zero core changes
- 📡 **NVIDIA-powered** — Nemotron NL routing + NAT ReAct orchestration
