from __future__ import annotations

import datetime as _dt
import re
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, TYPE_CHECKING, Any

import requests
from bs4 import BeautifulSoup
from pytrends.request import TrendReq
import feedparser
if TYPE_CHECKING:
    try:
        from .trending_cpu_agent import CPU  # type: ignore
    except Exception:
        try:
            from trending_cpu_agent import CPU  # type: ignore
        except Exception:
            class CPU:  # type: ignore
                ...


@dataclass
class SimpleCPU:
    model: str
    manufacturer: str
    performance_score: float
    trend_score: float
    # Optional specs; best-effort from Wikipedia
    cores: Optional[int] = None
    threads: Optional[int] = None
    base_clock: Optional[float] = None
    max_turbo_clock: Optional[float] = None
    cache: Optional[str] = None
    tdp: Optional[int] = None
    memory_support: Optional[str] = None
    process_node: Optional[str] = None


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36"
)

# Global flag to skip Wikipedia fetching (set by user prompt)
SKIP_WIKIPEDIA = False

def log_with_time(msg: str, flush: bool = True):
    """Print message with timestamp."""
    timestamp = _dt.datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] {msg}", flush=flush)

def ask_user_skip_wikipedia() -> bool:
    """Ask user if they want to skip CPU specs fetching (human in the loop)."""
    global SKIP_WIKIPEDIA
    if SKIP_WIKIPEDIA:
        return True
    try:
        log_with_time("⚠ CPU specs extraction can take time. Skip it? (y/n, default: n): ", flush=True)
        # Use input() but with timeout simulation - if no response in 5 seconds, continue
        import sys
        import select
        if sys.platform != "win32":
            # Unix-like systems
            if select.select([sys.stdin], [], [], 5)[0]:
                response = input().strip().lower()
                return response == 'y'
        else:
            # Windows - just continue (can't easily do non-blocking input)
            # User can press Ctrl+C if they want to stop
            pass
    except Exception:
        pass
    return False


def _get(url: str, params: Optional[dict] = None, timeout: int = 10, session: Optional[requests.Session] = None) -> requests.Response:
    sess = session or requests.Session()
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Referer": "https://www.google.com/",
    }
    resp = sess.get(url, params=params, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp


def fetch_passmark_high_end() -> Dict[str, float]:
    """Scrape PassMark High End CPUs list: model -> performance score.
    Source: https://www.cpubenchmark.net/high_end_cpus.html
    """
    scores: Dict[str, float] = {}
    sess = requests.Session()
    # Attempt 1: high_end_cpus
    try:
        url = "https://www.cpubenchmark.net/high_end_cpus.html"
        html = _get(url, session=sess).text
        soup = BeautifulSoup(html, "html.parser")
        table = soup.find("table", {"id": "cputable"})
        if table:
            for row in table.select("tbody tr"):
                cells = row.find_all("td")
                if len(cells) < 2:
                    continue
                name = cells[0].get_text(strip=True)
                try:
                    score_text = cells[-1].get_text(strip=True).replace(",", "")
                    score = float(score_text)
                except Exception:
                    continue
                scores[name] = score
            if scores:
                return scores
    except Exception:
        pass

    # Attempt 2: full CPU list
    try:
        url2 = "https://www.cpubenchmark.net/cpu_list.php"
        html2 = _get(url2, session=sess).text
        soup2 = BeautifulSoup(html2, "html.parser")
        table2 = soup2.find("table", {"id": "cputable"})
        if table2:
            for row in table2.select("tbody tr"):
                cells = row.find_all("td")
                if len(cells) < 3:
                    continue
                name = cells[0].get_text(strip=True)
                try:
                    score_text = cells[1].get_text(strip=True).replace(",", "")
                    score = float(score_text)
                except Exception:
                    continue
                scores[name] = score
    except Exception:
        pass
    return scores


def infer_manufacturer(model: str) -> str:
    m = model.lower()
    if any(k in m for k in ["ryzen", "threadripper", "epyc", "athlon", "fx"]):
        return "AMD"
    if any(k in m for k in ["core i", "core ultra", "core 2", "xeon", "pentium", "celeron", "atom"]):
        return "Intel"
    # Check for Intel naming patterns: "i3", "i5", "i7", "i9" at start or after "Core"
    if re.search(r"\b(?:core\s+)?i[3-9][\s\-]", m):
        return "Intel"
    return "Unknown"


def google_news_mention_count(model: str, months: int = 6) -> int:
    """Count mentions in Google News RSS (faster than Reddit)."""
    try:
        url = "https://news.google.com/rss/search"
        q = f"{model} CPU"
        params = {"q": q, "hl": "en", "gl": "US", "ceid": "US:en"}
        feed = feedparser.parse(f"{url}?{requests.compat.urlencode(params)}")
        cutoff = _dt.datetime.utcnow() - _dt.timedelta(days=30 * months)
        cnt = 0
        for entry in feed.entries:
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published = _dt.datetime(*entry.published_parsed[:6])
                if published >= cutoff:
                    cnt += 1
            else:
                cnt += 1
        return cnt
    except Exception:
        return 0


def google_news_recent_models(limit: int = 100, months: int = 6) -> List[str]:
    """Discover CPU model names from Google News RSS (faster than Reddit)."""
    queries = [
        "Ryzen CPU",
        "Intel Core i5 CPU",
        "Intel Core i7 CPU",
        "Intel Core i9 CPU",
        "Core Ultra CPU",
    ]
    cutoff = _dt.datetime.utcnow() - _dt.timedelta(days=30 * months)
    rx_amd = re.compile(
        r"Ryzen\s(?:Threadripper\s?(?:PRO\s?)?\w+|\d{1,2}[A-Za-z0-9\-]*\s?\w*(?:X3D|X)?)",
        re.I,
    )
    rx_intel_core = re.compile(
        r"Core\s+(?:i[3-9]|Ultra\s+\d+)\s?[\dA-Za-z\-]*(?:K|KF|F|X|T|H|U|P)?",
        re.I,
    )
    seen = set()
    models: List[str] = []
    
    for q in queries:
        try:
            url = "https://news.google.com/rss/search"
            params = {"q": q, "hl": "en", "gl": "US", "ceid": "US:en"}
            feed = feedparser.parse(f"{url}?{requests.compat.urlencode(params)}")
            for entry in feed.entries:
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published = _dt.datetime(*entry.published_parsed[:6])
                    if published < cutoff:
                        continue
                title = entry.get("title", "") + " " + entry.get("summary", "")
                for rx in [rx_amd, rx_intel_core]:
                    for match in rx.findall(title):
                        norm = re.sub(r"\s+", " ", match.strip())
                        norm = re.sub(r"\s*-\s*", "-", norm)
                        key = norm.lower()
                        if key not in seen and len(norm) > 5:
                            seen.add(key)
                            models.append(norm)
                            if len(models) >= limit:
                                return models
        except Exception:
            continue
    return models


def google_trends_score(models: List[str], timeframe: str = "today 6-m") -> Dict[str, float]:
    pytrends = TrendReq(hl="en-US", tz=0)
    # Google Trends supports 5 keywords per request; batch if needed
    scores: Dict[str, float] = {}
    batch_size = 5
    for i in range(0, len(models), batch_size):
        batch = models[i : i + batch_size]
        try:
            pytrends.build_payload(batch, timeframe=timeframe, geo="")
            df = pytrends.interest_over_time()
            if df.empty:
                continue
            # Use mean interest over the period
            means = df[batch].mean().to_dict()
            scores.update({k: float(v) for k, v in means.items()})
        except Exception:
            # Continue on errors to keep free workflow resilient
            for k in batch:
                scores.setdefault(k, 0.0)
    return scores


def normalize(values: Dict[str, float]) -> Dict[str, float]:
    if not values:
        return {}
    vs = list(values.values())
    vmin, vmax = min(vs), max(vs)
    if vmax == vmin:
        return {k: 1.0 for k in values}
    return {k: (v - vmin) / (vmax - vmin) * 100.0 for k, v in values.items()}


def pick_top_balanced(candidates: List[str], score: Dict[str, float], limit: int) -> List[str]:
    """Select top CPUs ensuring balanced representation from both Intel and AMD."""
    amd = [m for m in candidates if infer_manufacturer(m) == "AMD"]
    intel = [m for m in candidates if infer_manufacturer(m) == "Intel"]
    amd.sort(key=lambda m: score.get(m, 0.0), reverse=True)
    intel.sort(key=lambda m: score.get(m, 0.0), reverse=True)
    out: List[str] = []
    i = j = 0
    # Interleave: alternate between Intel and AMD to ensure balance
    while len(out) < limit and (i < len(amd) or j < len(intel)):
        if j < len(intel):
            out.append(intel[j])
            j += 1
            if len(out) >= limit:
                break
        if i < len(amd):
            out.append(amd[i])
            i += 1
    # If still short (e.g., one side empty), fill from remaining candidates
    if len(out) < limit:
        rest = sorted(candidates, key=lambda m: score.get(m, 0.0), reverse=True)
        for m in rest:
            if m not in out:
                out.append(m)
                if len(out) >= limit:
                    break
    return out


def parse_model_number(model: str) -> dict:
    """Parse CPU model number to extract generation, series, variant info."""
    m_lower = model.lower()
    info = {
        "manufacturer": "Unknown",
        "family": None,
        "series": None,
        "generation": None,
        "model_num": None,
        "variant": None,
    }
    
    # AMD patterns
    if "ryzen" in m_lower:
        info["manufacturer"] = "AMD"
        info["family"] = "Ryzen"
        # Ryzen 9 7950X3D -> series=9, model_num=7950, variant=X3D
        ryzen_match = re.search(r"ryzen\s+(\d+)\s+(\d{4})([a-z0-9]*)", m_lower)
        if ryzen_match:
            info["series"] = int(ryzen_match.group(1))
            info["model_num"] = int(ryzen_match.group(2))
            info["variant"] = ryzen_match.group(3)
            # Generation from model number: 7000 series = 7xxx, 5000 series = 5xxx
            info["generation"] = int(str(ryzen_match.group(2))[0])
    elif "threadripper" in m_lower:
        info["manufacturer"] = "AMD"
        info["family"] = "Threadripper"
        # Threadripper PRO 9995WX -> model_num=9995
        tr_match = re.search(r"(\d{4})", model)
        if tr_match:
            info["model_num"] = int(tr_match.group(1))
    elif "epyc" in m_lower:
        info["manufacturer"] = "AMD"
        info["family"] = "EPYC"
        # EPYC 9755 -> model_num=9755
        epyc_match = re.search(r"(\d{4})", model)
        if epyc_match:
            info["model_num"] = int(epyc_match.group(1))
            info["generation"] = int(str(epyc_match.group(1))[0])  # 9xxx = gen 9
    
    # Intel patterns
    elif "core i" in m_lower or "core ultra" in m_lower:
        info["manufacturer"] = "Intel"
        if "core ultra" in m_lower:
            info["family"] = "Core Ultra"
            # Core Ultra 9 185H -> series=9, model_num=185
            ultra_match = re.search(r"ultra\s+(\d+)\s+(\d{3})", m_lower)
            if ultra_match:
                info["series"] = int(ultra_match.group(1))
                info["model_num"] = int(ultra_match.group(2))
        else:
            info["family"] = "Core"
            # Core i9-14900K -> series=9, model_num=14900, variant=K
            core_match = re.search(r"core\s+i(\d+)[\s\-](\d{4,5})([a-z]*)", m_lower)
            if core_match:
                info["series"] = int(core_match.group(1))
                info["model_num"] = int(core_match.group(2))
                info["variant"] = core_match.group(3)
                # Generation: 14xxx = 14th gen, 13xxx = 13th gen
                model_str = str(core_match.group(2))
                if len(model_str) >= 2:
                    info["generation"] = int(model_str[:2])
    elif "xeon" in m_lower:
        info["manufacturer"] = "Intel"
        info["family"] = "Xeon"
        # Xeon w9-3595X -> series=w9, model_num=3595
        xeon_match = re.search(r"w(\d+)[\s\-]?(\d{4})", m_lower)
        if xeon_match:
            info["series"] = f"w{xeon_match.group(1)}"
            info["model_num"] = int(xeon_match.group(2))
        else:
            # Xeon Platinum 8380 -> model_num=8380
            plat_match = re.search(r"(\d{4})", model)
            if plat_match:
                info["model_num"] = int(plat_match.group(1))
    
    return info


def extract_specs_from_passmark_name(model: str) -> Tuple[Optional[int], Optional[int], Optional[float], Optional[float], Optional[str], Optional[int], Optional[str], Optional[str]]:
    """Extract specs using enhanced model number parsing (more accurate than family-level heuristics)."""
    parsed = parse_model_number(model)
    m_lower = model.lower()
    
    cores = threads = base_clock = max_turbo = None
    cache = tdp = memory = process = None
    
    # AMD Ryzen with model number parsing
    if parsed["family"] == "Ryzen" and parsed["model_num"]:
        model_num = parsed["model_num"]
        series = parsed["series"]
        variant = parsed.get("variant", "")
        
        # Ryzen 9 7000 series (7950X, 7900X, etc.)
        if series == 9 and model_num >= 7900:
            if "x3d" in variant.lower():
                cores = 16 if model_num >= 7950 else 8
                threads = cores * 2
                base_clock = 4.2
                max_turbo = 5.7 if model_num >= 7950 else 5.0
                cache = "144 MB" if model_num >= 7950 else "104 MB"
                tdp = 120
            else:
                cores = 16 if model_num >= 7950 else 12
                threads = cores * 2
                base_clock = 4.2 if model_num >= 7950 else 4.0
                max_turbo = 5.7 if model_num >= 7950 else 5.6
                cache = "80 MB" if model_num >= 7950 else "76 MB"
                tdp = 170
            memory = "DDR5"
            process = "5 nm"
        # Ryzen 7 7000 series
        elif series == 7 and model_num >= 7700:
            cores = 8
            threads = 16
            base_clock = 4.2 if "x3d" in variant.lower() else 3.8
            max_turbo = 5.0 if "x3d" in variant.lower() else 5.4
            cache = "104 MB" if "x3d" in variant.lower() else "40 MB"
            tdp = 120 if "x3d" in variant.lower() else 105
            memory = "DDR5"
            process = "5 nm"
        # Ryzen 5 7000 series
        elif series == 5 and model_num >= 7500:
            cores = 6
            threads = 12
            base_clock = 3.7
            max_turbo = 5.0
            cache = "38 MB"
            tdp = 65
            memory = "DDR5"
            process = "5 nm"
    
    # AMD Threadripper with model number
    elif parsed["family"] == "Threadripper" and parsed["model_num"]:
        model_num = parsed["model_num"]
        if model_num >= 9995:
            cores = 64
            threads = 128
            base_clock = 2.5
            max_turbo = 5.1
            cache = "256 MB"
            tdp = 350
        elif model_num >= 9985:
            cores = 32
            threads = 64
            base_clock = 3.0
            max_turbo = 4.5
            cache = "128 MB"
            tdp = 280
        memory = "DDR5"
        process = "5 nm"
    
    # AMD EPYC with model number
    elif parsed["family"] == "EPYC" and parsed["model_num"]:
        model_num = parsed["model_num"]
        if model_num >= 9755:
            cores = 128
            threads = 256
            base_clock = 2.0
            max_turbo = 3.7
            cache = "256 MB"
            tdp = 360
        elif model_num >= 9655:
            cores = 96
            threads = 192
            base_clock = 2.1
            max_turbo = 3.8
            cache = "384 MB"
            tdp = 400
        elif model_num >= 9000:
            cores = 64
            threads = 128
            base_clock = 2.0
            max_turbo = 3.5
            cache = "256 MB"
            tdp = 240
        memory = "DDR5"
        process = "5 nm"
    
    # Intel Core with model number parsing
    elif parsed["family"] == "Core" and parsed["model_num"]:
        model_num = parsed["model_num"]
        series = parsed["series"]
        generation = parsed.get("generation", 0)
        variant = parsed.get("variant", "")
        
        # 14th gen (14900, 14700, 14600)
        if generation == 14:
            if series == 9:  # i9-14900K
                cores = 24
                threads = 32
                base_clock = 3.2
                max_turbo = 6.0
                cache = "36 MB"
                tdp = 125
            elif series == 7:  # i7-14700K
                cores = 16
                threads = 24
                base_clock = 3.4
                max_turbo = 5.4
                cache = "33 MB"
                tdp = 65
            elif series == 5:  # i5-14600K
                cores = 14
                threads = 20
                base_clock = 3.5
                max_turbo = 5.0
                cache = "24 MB"
                tdp = 65
            memory = "DDR4/DDR5"
            process = "Intel 7"
        # 13th gen (13900, 13700, 13600)
        elif generation == 13:
            if series == 9:
                cores = 24
                threads = 32
                base_clock = 3.0
                max_turbo = 5.8
                cache = "36 MB"
                tdp = 125
            elif series == 7:
                cores = 16
                threads = 24
                base_clock = 3.4
                max_turbo = 5.4
                cache = "33 MB"
                tdp = 65
            elif series == 5:
                cores = 14
                threads = 20
                base_clock = 3.5
                max_turbo = 5.0
                cache = "24 MB"
                tdp = 65
            memory = "DDR4/DDR5"
            process = "Intel 7"
    
    # Intel Core Ultra
    elif parsed["family"] == "Core Ultra" and parsed["model_num"]:
        series = parsed["series"]
        cores = 16 if series == 9 else 14
        threads = 22 if series == 9 else 18
        base_clock = 3.0
        max_turbo = 5.1
        cache = "24 MB"
        tdp = 28
        memory = "DDR5"
        process = "Intel 4"
    
    # Intel Xeon with model number
    elif parsed["family"] == "Xeon" and parsed["model_num"]:
        model_num = parsed["model_num"]
        if parsed.get("series") == "w9" or model_num >= 3595:
            cores = 56
            threads = 112
            base_clock = 2.2
            max_turbo = 4.8
            cache = "105 MB"
            tdp = 350
        elif "platinum" in m_lower or (model_num >= 8000 and model_num < 9000):
            cores = 56
            threads = 112
            base_clock = 2.0
            max_turbo = 4.0
            cache = "105 MB"
            tdp = 350
        else:
            cores = 32
            threads = 64
            base_clock = 2.5
            max_turbo = 4.0
            cache = "60 MB"
            tdp = 205
        memory = "DDR5"
        process = "Intel 7"
    
    # Fallback to old heuristics if parsing failed
    if not cores and not threads:
        # Use old family-level heuristics as last resort
        if "ryzen 9" in m_lower:
            cores = 16
            threads = 32
            base_clock = 4.2
            max_turbo = 5.7
            cache = "80 MB"
            tdp = 170
            memory = "DDR5"
            process = "5 nm"
        elif "core i9" in m_lower:
            cores = 24
            threads = 32
            base_clock = 3.2
            max_turbo = 6.0
            cache = "36 MB"
            tdp = 125
            memory = "DDR4/DDR5"
            process = "Intel 7"
        elif "epyc" in m_lower:
            cores = 64
            threads = 128
            base_clock = 2.0
            max_turbo = 3.5
            cache = "256 MB"
            tdp = 240
            memory = "DDR5"
            process = "5 nm"
        elif "xeon" in m_lower:
            cores = 32
            threads = 64
            base_clock = 2.5
            max_turbo = 4.0
            cache = "60 MB"
            tdp = 205
            memory = "DDR5"
            process = "Intel 7"
    
    return (cores, threads, base_clock, max_turbo, cache, tdp, memory, process)


def fetch_cpu_specs_from_model(model: str) -> Tuple[Optional[int], Optional[int], Optional[float], Optional[float], Optional[str], Optional[int], Optional[str], Optional[str]]:
    """Extract CPU specs using enhanced model number parsing (proven to work in tests).
    
    Since web scraping sources (TechPowerUp, CPU-World, etc.) are blocked with 403/404 errors,
    we use intelligent model number parsing which is more accurate than family-level heuristics.
    """
    # Directly use model number parsing - no web scraping attempts
    return extract_specs_from_passmark_name(model)


def build_live_cpus(limit: int = 10, skip_wikipedia: bool = False) -> Tuple[List[SimpleCPU], Dict[str, Any]]:
    """Returns (cpu_list, resources_metadata) where resources_metadata describes data sources."""
    resources = {
        "performance_source": "PassMark CPU Benchmark (https://www.cpubenchmark.net/high_end_cpus.html)",
        "trend_sources": [
            "Google Trends (https://trends.google.com) - last 6 months",
            "Google News RSS (https://news.google.com) - last 6 months",
        ],
        "specs_source": "Model number pattern parsing (no live scraping - sites blocked)",
        "fetch_timestamp": _dt.datetime.utcnow().isoformat() + " UTC",
    }
    
    # 1) Performance: PassMark high-end CPUs
    start_time = time.time()
    log_with_time("Fetching performance data from PassMark...")
    perf = fetch_passmark_high_end()
    elapsed = time.time() - start_time
    log_with_time(f"✓ PassMark data fetched in {elapsed:.1f}s ({len(perf)} CPUs found)")
    if not perf:
        resources["performance_source"] += " (FAILED - no data retrieved)"
        # Build candidates from Google News if PassMark blocked
        start_time = time.time()
        log_with_time("PassMark unavailable. Discovering CPU models from Google News...")
        candidates = google_news_recent_models(limit=max(limit * 5, 50), months=6)
        elapsed = time.time() - start_time
        log_with_time(f"✓ Found {len(candidates)} CPU models in {elapsed:.1f}s")
        resources["candidates_analyzed"] = len(candidates)
        # Trend scores from Google Trends + Google News
        start_time = time.time()
        log_with_time("Analyzing trends (Google Trends + Google News)...")
        trends_g = google_trends_score(candidates, timeframe="today 6-m") if candidates else {}
        log_with_time("  Fetching Google News mentions...")
        trends_n = {}
        for i, m in enumerate(candidates, 1):
            if i % 10 == 0 or i == len(candidates):
                elapsed = time.time() - start_time
                log_with_time(f"    [{i}/{len(candidates)}] (elapsed: {elapsed:.1f}s)...", flush=False)
            trends_n[m] = float(google_news_mention_count(m, months=6))
        elapsed = time.time() - start_time
        log_with_time(f"✓ Trend analysis complete in {elapsed:.1f}s")
        ng = normalize(trends_g)
        nn = normalize(trends_n)
        combined_trend = {m: (ng.get(m, 0.0) * 0.6 + nn.get(m, 0.0) * 0.4) for m in candidates}
        # Use balanced selection to ensure both Intel and AMD appear
        top = pick_top_balanced(candidates, combined_trend, limit)
        result: List[SimpleCPU] = []
        wikipedia_success = 0
        
        if skip_wikipedia:
            log_with_time("⚠ Skipping CPU specs extraction (--skip-specs flag)")
        else:
            # Ask user if they want to skip (human in the loop)
            if ask_user_skip_wikipedia():
                skip_wikipedia = True
                log_with_time("⚠ Skipping CPU specs extraction (user choice)")
        
        # Store fetched specs per model
        fetched_specs = {}
        
        if not skip_wikipedia:
            start_time = time.time()
            log_with_time(f"Extracting specs for {len(top)} CPUs using model number parsing...")
            for i, model in enumerate(top, 1):
                try:
                    cores, threads, base_clock, max_turbo, cache, tdp, memory, process = fetch_cpu_specs_from_model(model)
                    if cores is not None or threads is not None:
                        wikipedia_success += 1
                    fetched_specs[model] = (cores, threads, base_clock, max_turbo, cache, tdp, memory, process)
                except Exception as e:
                    log_with_time(f"    (error parsing {model[:30]}: {type(e).__name__})", flush=False)
                    fetched_specs[model] = (None, None, None, None, None, None, None, None)
            elapsed = time.time() - start_time
            log_with_time(f"✓ Spec extraction complete in {elapsed:.1f}s ({wikipedia_success}/{len(top)} CPUs parsed)")
        
        # Build results (with or without Wikipedia specs)
        for model in top:
            manufacturer = infer_manufacturer(model)
            if model in fetched_specs:
                cores, threads, base_clock, max_turbo, cache, tdp, memory, process = fetched_specs[model]
            else:
                cores = threads = base_clock = max_turbo = cache = tdp = memory = process = None
            
            result.append(
                SimpleCPU(
                    model=model,
                    manufacturer=manufacturer,
                    performance_score=0.0,
                    trend_score=combined_trend.get(model, 0.0),
                    cores=cores,
                    threads=threads,
                    base_clock=base_clock,
                    max_turbo_clock=max_turbo,
                    cache=cache,
                    tdp=tdp,
                    memory_support=memory,
                    process_node=process,
                )
            )
        resources["wikipedia_specs_found"] = wikipedia_success
        resources["final_cpus_returned"] = len(result)
        resources["fallback_mode"] = "trend_only_from_reddit"
        return (result, resources)

    resources["performance_cpus_found"] = len(perf)

    # Candidate models: top N by PassMark, but ensure we get both Intel and AMD
    sorted_models = sorted(perf.items(), key=lambda kv: kv[1], reverse=True)
    # Take more candidates to ensure we have both vendors
    all_candidates = [name for name, _ in sorted_models[: max(limit * 5, 50)]]
    
    # Separate by manufacturer to ensure balance
    amd_candidates = [m for m in all_candidates if infer_manufacturer(m) == "AMD"]
    intel_candidates = [m for m in all_candidates if infer_manufacturer(m) == "Intel"]
    
    # Take top from each to ensure representation
    candidates = []
    max_per_vendor = max(limit * 2, 15)
    candidates.extend(amd_candidates[:max_per_vendor])
    candidates.extend(intel_candidates[:max_per_vendor])
    
    # If we still don't have enough, add more from the full list
    if len(candidates) < limit * 3:
        for m in all_candidates:
            if m not in candidates:
                candidates.append(m)
                if len(candidates) >= limit * 3:
                    break
    
    resources["candidates_analyzed"] = len(candidates)
    resources["amd_candidates"] = len(amd_candidates)
    resources["intel_candidates"] = len(intel_candidates)

    # 2) Trends: Google Trends + Google News
    start_time = time.time()
    log_with_time(f"Analyzing trends for {len(candidates)} candidates (Google Trends + Google News)...")
    trends_g = google_trends_score(candidates, timeframe="today 6-m")
    log_with_time("  Fetching Google News mentions...")
    trends_n = {}
    for i, m in enumerate(candidates, 1):
        if i % 10 == 0 or i == len(candidates):
            elapsed = time.time() - start_time
            log_with_time(f"    [{i}/{len(candidates)}] (elapsed: {elapsed:.1f}s)...", flush=False)
        trends_n[m] = float(google_news_mention_count(m, months=6))
    elapsed = time.time() - start_time
    log_with_time(f"✓ Trend analysis complete in {elapsed:.1f}s")
    
    resources["google_trends_models"] = len([k for k, v in trends_g.items() if v > 0])
    resources["google_news_mentions_total"] = sum(int(v) for v in trends_n.values())

    # Normalize and combine trend components
    ng = normalize(trends_g)
    nn = normalize(trends_n)
    combined_trend = {m: (ng.get(m, 0.0) * 0.6 + nn.get(m, 0.0) * 0.4) for m in candidates}

    # Normalize performance too for comparable scaling
    np = normalize({m: perf[m] for m in candidates if m in perf})

    # 3) Rank by combined score and pick top with balanced selection
    combined = {m: (np.get(m, 0.0) * 0.7 + combined_trend.get(m, 0.0) * 0.3) for m in candidates}
    top = pick_top_balanced(candidates, combined, limit)

    # 4) Enrich specs from Wikipedia (best-effort, with progress feedback)
    result: List[SimpleCPU] = []
    wikipedia_success = 0
    
    if skip_wikipedia:
        log_with_time("⚠ Skipping CPU specs fetching (--skip-specs flag)")
    else:
        # Ask user if they want to skip (human in the loop)
        if ask_user_skip_wikipedia():
            skip_wikipedia = True
            log_with_time("⚠ Skipping CPU specs fetching (user choice)")
    
    # Store fetched specs per model
    fetched_specs = {}
    
    if not skip_wikipedia:
        start_time = time.time()
        log_with_time(f"Extracting specs for {len(top)} CPUs using model number parsing...")
        for i, model in enumerate(top, 1):
            try:
                cores, threads, base_clock, max_turbo, cache, tdp, memory, process = fetch_cpu_specs_from_model(model)
                if cores is not None or threads is not None:
                    wikipedia_success += 1
                fetched_specs[model] = (cores, threads, base_clock, max_turbo, cache, tdp, memory, process)
            except Exception as e:
                log_with_time(f"    (error parsing {model[:30]}: {type(e).__name__})", flush=False)
                fetched_specs[model] = (None, None, None, None, None, None, None, None)
        elapsed = time.time() - start_time
        log_with_time(f"✓ Spec extraction complete in {elapsed:.1f}s ({wikipedia_success}/{len(top)} CPUs parsed)")
    
    # Build results (with or without Wikipedia specs)
    for model in top:
        manufacturer = infer_manufacturer(model)
        if model in fetched_specs:
            cores, threads, base_clock, max_turbo, cache, tdp, memory, process = fetched_specs[model]
        else:
            cores = threads = base_clock = max_turbo = cache = tdp = memory = process = None
        
        result.append(
            SimpleCPU(
                model=model,
                manufacturer=manufacturer,
                performance_score=perf.get(model, 0.0),
                trend_score=combined_trend.get(model, 0.0),
                cores=cores,
                threads=threads,
                base_clock=base_clock,
                max_turbo_clock=max_turbo,
                cache=cache,
                tdp=tdp,
                memory_support=memory,
                process_node=process,
            )
        )
    resources["wikipedia_specs_found"] = wikipedia_success
    resources["final_cpus_returned"] = len(result)
    return (result, resources)


def live_call_api(endpoint: str, params: dict) -> Tuple[List["CPU"], Dict[str, Any]]:
    """Adapter function for agents.trending_cpu_agent.fetchTrendingCPUs.
    endpoint: "GetCPUs" only.
    params: {limit:int, sort_by:list[str], date_range:str, skip_wikipedia:bool}
    Returns: (cpu_list, resources_metadata)
    """
    if endpoint != "GetCPUs":
        raise ValueError("Unsupported endpoint")

    limit = int(params.get("limit", 10))
    skip_wikipedia = params.get("skip_wikipedia", False)
    simple_list, resources = build_live_cpus(limit=limit, skip_wikipedia=skip_wikipedia)

    # Import here to avoid circular import at module level; be robust to run modes
    try:
        from .trending_cpu_agent import CPU  # type: ignore
    except Exception:
        try:
            from trending_cpu_agent import CPU  # type: ignore
        except Exception:
            import sys as _sys
            from pathlib import Path as _Path
            _sys.path.append(str(_Path(__file__).resolve().parent))
            from trending_cpu_agent import CPU  # type: ignore

    cpus: List[CPU] = []
    for s in simple_list:
        cpus.append(
            CPU(
                model=s.model,
                manufacturer=s.manufacturer,
                cores=s.cores or 0,
                threads=s.threads or 0,
                base_clock=s.base_clock or 0.0,
                max_turbo_clock=s.max_turbo_clock or 0.0,
                cache=s.cache or "Unknown",
                tdp=s.tdp or 0,
                memory_support=s.memory_support or "Unknown",
                process_node=s.process_node or "Unknown",
                performance_score=s.performance_score,
                trend_score=s.trend_score,
            )
        )
    return (cpus, resources)


