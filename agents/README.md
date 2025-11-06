<h1 align="center">Trending CPU Search Agent</h1>

# 1. Overview
This directory contains a simple, beginner-friendly agent workflow that fetches trending CPUs live from free web sources, ranks them by a combined score, and formats the results as an HTML table.

# 2. Contents
- **trending_cpu_agent.py**: Implements the `CPU` entity, `fetchTrendingCPUs` (live-only), `rankCPUs`, `formatHTML`, and a `run_workflow` function that ties them together in a linear pipeline.
 - **web_sources.py**: Free live-data pipeline (PassMark listings, Google Trends via pytrends, Reddit RSS) with a `live_call_api` adapter to feed real CPUs into the workflow.

# 3. CPU Entity
The `CPU` dataclass defines:
- model, manufacturer, cores, threads
- base_clock (GHz), max_turbo_clock (GHz), cache
- tdp (W), memory_support, process_node
- performance_score, trend_score

# 4. Actions
## 4.1. fetchTrendingCPUs
- Parameters: `limit` (default 10), `sort_by` (default [performance_score, trend_score]), `date_range` (default "last_6_months")
- Accepts an optional `call_api` function to integrate a real data source. Falls back to sample data if not provided.

## 4.2. rankCPUs
- Sorts CPUs by combined score: 0.7 × performance_score + 0.3 × trend_score (descending).

## 4.3. formatHTML
- Outputs a clean HTML table with rank and key CPU specs.

# 5. Workflow
Linear execution:
`fetchTrendingCPUs()` → `rankCPUs()` → `formatHTML()`

# 6. Usage
## 6.1. Install dependencies
```bash
pip install -r requirements.txt
```

## 6.2. Run with live data (live-only)
```bash
# Option A: run as a module (recommended)
python -m agents.trending_cpu_agent --out agents_output/trending_cpus.html --open

# Option B: run the script from this folder
cd agents
python trending_cpu_agent.py --out agents_output/trending_cpus.html --open
```

## 6.3. Integrate another free source
Provide a function with signature `(endpoint: str, params: dict) -> list[CPU]` and pass it to `run_workflow(call_api=...)`.

# 7. Notes
- Keep it simple and readable, suitable for LangGraph/Cursor experimentation.
- Live sources used are free: PassMark public lists, Google Trends (pytrends), Reddit RSS search.
 - The script writes a complete HTML document; use `--out` to choose the path and `--open` to launch your browser.


