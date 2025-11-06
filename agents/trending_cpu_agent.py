from __future__ import annotations

from dataclasses import dataclass
from typing import List, Callable
import argparse
import webbrowser
from pathlib import Path


@dataclass
class CPU:
    model: str
    manufacturer: str
    cores: int
    threads: int
    base_clock: float        # GHz
    max_turbo_clock: float   # GHz
    cache: str
    tdp: int                 # Watts
    memory_support: str
    process_node: str
    performance_score: float
    trend_score: float


def fetchTrendingCPUs(
    call_api: Callable[..., tuple[List[CPU], dict] | List[CPU]] | None = None,
    limit: int = 10,
    sort_by: List[str] | None = None,
    date_range: str = "last_6_months",
) -> tuple[List[CPU], dict | None]:
    """
    Fetch top CPUs for the given date range using live free web sources.
    Returns: (cpu_list, resources_metadata)
    """
    api = call_api
    if api is None:
        from .web_sources import live_call_api  # type: ignore

        api = live_call_api
    result = api(
        endpoint="GetCPUs",
        params={
            "limit": limit,
            "sort_by": sort_by or ["performance_score", "trend_score"],
            "date_range": date_range,
        },
    )
    # Handle both old (list only) and new (tuple) return formats
    if isinstance(result, tuple):
        return result
    return (result, None)


def rankCPUs(cpus: List[CPU]) -> List[CPU]:
    return sorted(
        cpus,
        key=lambda c: (c.performance_score * 0.7 + c.trend_score * 0.3),
        reverse=True,
    )


def formatHTML(cpus: List[CPU], resources: dict | None = None) -> str:
    rows = []
    for i, cpu in enumerate(cpus, start=1):
        rows.append(
            """
      <tr>
        <td>{rank}</td><td>{model}</td><td>{manufacturer}</td><td>{cores}</td><td>{threads}</td>
        <td>{base_clock:.2f}</td><td>{max_turbo_clock:.2f}</td><td>{cache}</td><td>{tdp}</td>
        <td>{memory_support}</td><td>{process_node}</td><td>{performance_score:.2f}</td><td>{trend_score:.2f}</td>
      </tr>
            """.format(
                rank=i,
                model=cpu.model,
                manufacturer=cpu.manufacturer,
                cores=cpu.cores,
                threads=cpu.threads,
                base_clock=cpu.base_clock,
                max_turbo_clock=cpu.max_turbo_clock,
                cache=cpu.cache,
                tdp=cpu.tdp,
                memory_support=cpu.memory_support,
                process_node=cpu.process_node,
                performance_score=cpu.performance_score,
                trend_score=cpu.trend_score,
            )
        )

    table_html = """
  <table border='1'>
    <thead>
      <tr>
        <th>Rank</th><th>Model</th><th>Manufacturer</th><th>Cores</th><th>Threads</th>
        <th>Base Clock (GHz)</th><th>Max Turbo (GHz)</th><th>Cache</th><th>TDP (W)</th>
        <th>Memory Support</th><th>Process Node</th><th>Performance Score</th><th>Trend Score</th>
      </tr>
    </thead>
    <tbody>
  {rows}
    </tbody>
  </table>
    """.format(rows="".join(rows))
    
    # Add resources section if provided
    resources_html = ""
    if resources:
        resources_html = """
    <div style="margin-top: 32px; padding: 16px; background: #f6f8fa; border-radius: 8px; border: 1px solid #d0d7de;">
      <h3 style="margin-top: 0;">Data Sources</h3>
      <p><strong>Performance Scores:</strong> {performance_source} <span style="color: green; font-weight: bold;">✓ LIVE</span></p>
      <p><strong>Trend Analysis:</strong> <span style="color: green; font-weight: bold;">✓ LIVE</span></p>
      <ul>
        {trend_sources}
      </ul>
      <p><strong>Technical Specifications:</strong> {specs_source}</p>
      <p style="color: #d1242f; font-size: 0.9em; margin-top: 8px;">⚠ Specs are estimated from model number patterns (sites blocked with 403/404 errors). More accurate than family-level heuristics.</p>
      <p><strong>Data Fetch Timestamp:</strong> {fetch_timestamp}</p>
      <details style="margin-top: 12px;">
        <summary style="cursor: pointer; font-weight: bold;">Collection Statistics</summary>
        <ul style="margin-top: 8px;">
          <li>Performance CPUs found: {performance_cpus_found}</li>
          <li>Candidates analyzed: {candidates_analyzed}</li>
          {vendor_breakdown}
          <li>Google Trends data points: {google_trends_models}</li>
            <li>Google News mentions found: {google_news_mentions_total}</li>
          <li>Specs retrieved (model parsing): {wikipedia_specs_found} / {final_cpus_returned}</li>
        </ul>
      </details>
    </div>
        """.format(
            performance_source=resources.get("performance_source", "Unknown"),
            trend_sources="".join(f"<li>{s} <span style='color: green;'>✓ LIVE</span></li>" for s in resources.get("trend_sources", [])),
            specs_source=resources.get("specs_source", "Unknown"),
            fetch_timestamp=resources.get("fetch_timestamp", "Unknown"),
            performance_cpus_found=resources.get("performance_cpus_found", 0),
            candidates_analyzed=resources.get("candidates_analyzed", 0),
            vendor_breakdown=(
                f'<li>AMD candidates: {resources.get("amd_candidates", "N/A")}</li>'
                f'<li>Intel candidates: {resources.get("intel_candidates", "N/A")}</li>'
                if "amd_candidates" in resources or "intel_candidates" in resources
                else ""
            ),
            google_trends_models=resources.get("google_trends_models", 0),
            google_news_mentions_total=resources.get("google_news_mentions_total", 0),
            wikipedia_specs_found=resources.get("wikipedia_specs_found", 0),
            final_cpus_returned=resources.get("final_cpus_returned", 0),
        )
    
    return table_html + resources_html


def run_workflow(call_api: Callable[..., tuple[List[CPU], dict] | List[CPU]] | None = None) -> tuple[str, dict | None]:
    """
    Returns: (html_string, resources_metadata)
    """
    cpus, resources = fetchTrendingCPUs(call_api=call_api)
    ranked = rankCPUs(cpus)
    html = formatHTML(ranked, resources=resources)
    return (html, resources)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Trending CPU Agent - outputs an HTML table.")
    # Use absolute path relative to script location to avoid duplicate folders
    script_dir = Path(__file__).resolve().parent
    default_out = script_dir / "agents_output" / "trending_cpus.html"
    parser.add_argument("--out", type=str, default=str(default_out), help="Output HTML file path")
    parser.add_argument("--open", action="store_true", help="Open the output HTML in default browser")
    parser.add_argument("--skip-specs", action="store_true", help="Skip CPU specs fetching (faster, but less detailed)")
    args = parser.parse_args()

    # Live-only: use free web sources; support both package and script execution
    from datetime import datetime
    start_total = datetime.now()
    print(f"[{start_total.strftime('%H:%M:%S')}] Starting CPU data collection from live web sources...", flush=True)
    if args.skip_specs:
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ⚠ --skip-specs flag: CPU specs fetching will be skipped", flush=True)
    
    try:
        from .web_sources import live_call_api, SKIP_WIKIPEDIA  # type: ignore
    except Exception:
        try:
            from web_sources import live_call_api, SKIP_WIKIPEDIA  # type: ignore
        except Exception:
            import sys
            from pathlib import Path as _Path
            sys.path.append(str(_Path(__file__).resolve().parent))
            from web_sources import live_call_api, SKIP_WIKIPEDIA  # type: ignore
    
    # Set global flag if user wants to skip
    if args.skip_specs:
        # Import web_sources module to set the global flag
        try:
            from . import web_sources  # type: ignore
        except ImportError:
            try:
                from agents import web_sources  # type: ignore
            except ImportError:
                import sys
                from pathlib import Path as _Path
                sys.path.insert(0, str(_Path(__file__).resolve().parent))
                import web_sources  # type: ignore
        web_sources.SKIP_WIKIPEDIA = True
    
    try:
        table_html, resources = run_workflow(
            call_api=lambda endpoint, params: live_call_api(
                endpoint, 
                {**params, "skip_wikipedia": args.skip_specs}
            )
        )
        elapsed_total = (datetime.now() - start_total).total_seconds()
        print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ✓ Successfully collected data for {resources.get('final_cpus_returned', 0)} CPUs in {elapsed_total:.1f}s", flush=True)
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user. Exiting.", flush=True)
        exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}", flush=True)
        import traceback
        traceback.print_exc()
        exit(1)

    # Wrap into a minimal HTML document
    full_html = f"""
<!DOCTYPE html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>Trending CPUs - Live Data</title>
    <style>
      body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; padding: 24px; max-width: 1400px; margin: 0 auto; }}
      table {{ border-collapse: collapse; width: 100%; }}
      th, td {{ padding: 8px 10px; border: 1px solid #ccc; text-align: left; }}
      thead th {{ background: #f6f8fa; position: sticky; top: 0; }}
      tbody tr:nth-child(even) {{ background: #fafafa; }}
      h2 {{ color: #0969da; }}
    </style>
  </head>
  <body>
    <h2>Trending CPUs (last 6 months) - Live Web Data</h2>
    {table_html}
  </body>
</html>
"""

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(full_html, encoding="utf-8")
    print(f"HTML written to: {out_path.resolve()}")
    if args.open:
        webbrowser.open(out_path.resolve().as_uri())


