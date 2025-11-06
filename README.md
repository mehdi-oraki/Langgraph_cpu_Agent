<h1 align="center">Benchmark CPU: Trending CPU Analysis Agent</h1>

<div align="center">

**A LangGraph-based agent for real-time CPU trend analysis using live web data sources**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Code Style](https://img.shields.io/badge/Code%20Style-PEP%208-blue.svg)](https://pep8.org/)

</div>

---

## Table of Contents

1. [Overview](#1-overview)
2. [Features](#2-features)
3. [Architecture](#3-architecture)
4. [Installation](#4-installation)
5. [Usage](#5-usage)
6. [Data Sources](#6-data-sources)
7. [Project Structure](#7-project-structure)
8. [Configuration](#8-configuration)
9. [Development](#9-development)
10. [Contributing](#10-contributing)
11. [License](#11-license)
12. [Citation](#12-citation)

---

## 1. Overview

**Benchmark CPU** is an intelligent agent system designed to collect, analyze, and rank trending CPUs using live data from free web sources. The system implements a LangGraph-inspired architecture with clear entity definitions, actions, and workflows, making it ideal for research, benchmarking, and trend analysis applications.

### Key Capabilities

- **Live Data Collection**: Fetches real-time CPU performance data from PassMark benchmarks
- **Trend Analysis**: Analyzes CPU popularity using Google Trends and Google News RSS feeds
- **Intelligent Parsing**: Extracts CPU specifications using advanced model number pattern recognition
- **Ranked Output**: Combines performance and trend scores to generate comprehensive rankings
- **HTML Reports**: Generates professional, formatted HTML reports with data source indicators

---

## 2. Features

### 2.1. Data Collection
- ✅ Real-time performance scores from PassMark CPU Benchmark
- ✅ Trend analysis from Google Trends (last 6 months)
- ✅ News mentions from Google News RSS feeds
- ✅ Model number-based specification extraction
- ✅ Support for both Intel and AMD processors

### 2.2. Analysis & Ranking
- ✅ Combined scoring algorithm (70% performance, 30% trend)
- ✅ Balanced vendor representation (Intel/AMD)
- ✅ Configurable ranking limits and sorting options
- ✅ Comprehensive metadata tracking

### 2.3. Output & Reporting
- ✅ Professional HTML table output
- ✅ Data source transparency indicators
- ✅ Collection statistics and timestamps
- ✅ Browser auto-open option
- ✅ Customizable output paths

---

## 3. Architecture

### 3.1. Entity Model

The system defines a `CPU` dataclass representing a complete CPU entity:

```python
@dataclass
class CPU:
    model: str                    # CPU model name
    manufacturer: str              # AMD or Intel
    cores: int                     # Number of physical cores
    threads: int                  # Number of threads
    base_clock: float             # Base clock frequency (GHz)
    max_turbo_clock: float        # Maximum turbo frequency (GHz)
    cache: str                    # Cache size
    tdp: int                      # Thermal Design Power (Watts)
    memory_support: str           # Supported memory types
    process_node: str             # Manufacturing process node
    performance_score: float      # PassMark performance score
    trend_score: float           # Combined trend score
```

### 3.2. Actions

The system implements three core actions:

1. **`fetchTrendingCPUs()`**: Collects CPU data from live web sources
2. **`rankCPUs()`**: Ranks CPUs by combined performance and trend scores
3. **`formatHTML()`**: Formats results as an HTML table with metadata

### 3.3. Workflow

The system follows a linear workflow:

```
fetchTrendingCPUs() → rankCPUs() → formatHTML()
```

---

## 4. Installation

### 4.1. Prerequisites

- Python 3.8 or higher
- pip package manager

### 4.2. Clone the Repository

```bash
git clone https://github.com/yourusername/benchmark-cpu.git
cd benchmark-cpu
```

### 4.3. Create Virtual Environment (Recommended)

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On Linux/Mac
source venv/bin/activate
```

### 4.4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4.5. Environment Configuration

Copy the example environment file and configure as needed:

```bash
cp .env.example .env
```

Edit `.env` to set any custom configuration (currently optional).

---

## 5. Usage

### 5.1. Basic Usage

Run the agent with default settings (top 10 CPUs):

```bash
python -m agents.trending_cpu_agent
```

### 5.2. Advanced Usage

#### Generate HTML Report

```bash
python -m agents.trending_cpu_agent --out output/trending_cpus.html --open
```

#### Skip Spec Extraction (Faster)

```bash
python -m agents.trending_cpu_agent --skip-specs
```

#### Custom Output Path

```bash
python -m agents.trending_cpu_agent --out /path/to/output.html
```

### 5.3. Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--out PATH` | Output HTML file path | `agents/agents_output/trending_cpus.html` |
| `--open` | Open HTML file in default browser | `False` |
| `--skip-specs` | Skip CPU specification extraction | `False` |

### 5.4. Programmatic Usage

```python
from agents.trending_cpu_agent import fetchTrendingCPUs, rankCPUs, formatHTML

# Fetch CPUs
cpus, resources = fetchTrendingCPUs(limit=10)

# Rank CPUs
ranked = rankCPUs(cpus)

# Format as HTML
html = formatHTML(ranked, resources=resources)
```

---

## 6. Data Sources

### 6.1. Live Data Sources

| Source | Type | Status | Description |
|--------|------|--------|-------------|
| **PassMark CPU Benchmark** | Performance Scores | ✅ Live | High-end CPU performance rankings |
| **Google Trends** | Trend Analysis | ✅ Live | Search interest over last 6 months |
| **Google News RSS** | Trend Analysis | ✅ Live | News mentions and popularity |

### 6.2. Specification Extraction

CPU specifications are extracted using **intelligent model number parsing**:

- **Method**: Pattern recognition and heuristic-based extraction
- **Accuracy**: High accuracy for modern CPUs (Ryzen 7000 series, Intel 13th/14th gen, EPYC, Xeon)
- **Coverage**: Supports AMD Ryzen, Threadripper, EPYC; Intel Core, Core Ultra, Xeon
- **Fallback**: Family-level heuristics for unrecognized models

### 6.3. Data Source Indicators

The HTML output clearly indicates:
- ✅ **LIVE**: Real-time data from web sources
- ⚠️ **ESTIMATED**: Specifications derived from model number patterns

---

## 7. Project Structure

```
benchmark-cpu/
├── agents/                      # Main agent implementation
│   ├── __init__.py             # Package initialization
│   ├── trending_cpu_agent.py   # Core agent logic (CPU entity, actions, workflow)
│   ├── web_sources.py          # Live data collection and parsing
│   ├── test_live_specs.py      # Model parsing test suite
│   ├── README.md               # Agent-specific documentation
│   └── agents_output/          # Generated HTML reports
│       └── trending_cpus.html
├── docs/                       # Additional documentation
│   └── (future documentation)
├── tests/                      # Test suite
│   └── (future tests)
├── .env.example                 # Environment variables template
├── .gitignore                  # Git ignore rules
├── LICENSE                     # MIT License
├── README.md                   # This file
└── requirements.txt            # Python dependencies
```

---

## 8. Configuration

### 8.1. Environment Variables

Create a `.env` file based on `.env.example`:

```bash
# Optional: Custom configuration
# Currently, all settings use defaults or command-line arguments
```

### 8.2. Code Configuration

Key parameters can be adjusted in `agents/trending_cpu_agent.py`:

- **Ranking weights**: `performance_score * 0.7 + trend_score * 0.3`
- **Default limit**: `limit=10`
- **Date range**: `date_range="last_6_months"`

---

## 9. Development

### 9.1. Running Tests

Test the model number parsing:

```bash
python -m agents.test_live_specs
```

### 9.2. Code Style

This project follows PEP 8 style guidelines. Consider using:

```bash
# Format code
black agents/

# Lint code
flake8 agents/
```

### 9.3. Adding New Data Sources

To integrate a new data source:

1. Implement a function in `agents/web_sources.py`
2. Add it to `build_live_cpus()` function
3. Update resource metadata
4. Test with `test_live_specs.py`

### 9.4. Extending CPU Parsing

To add support for new CPU models:

1. Update `parse_model_number()` in `web_sources.py`
2. Add patterns to `extract_specs_from_passmark_name()`
3. Test with new model names in `test_live_specs.py`

---

## 10. Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes** following the code style
4. **Add tests** for new functionality
5. **Update documentation** as needed
6. **Submit a pull request** with a clear description

### Contribution Areas

- Additional data sources
- Improved CPU model parsing
- Enhanced ranking algorithms
- Better error handling
- Performance optimizations
- Documentation improvements

---

## 11. License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---

## 12. Citation

If you use this project in your research or work, please cite:

```bibtex
@software{benchmark_cpu,
  title = {Benchmark CPU: Trending CPU Analysis Agent},
  author = {Your Name},
  year = {2024},
  url = {https://github.com/yourusername/benchmark-cpu}
}
```

---

## Acknowledgments

- **PassMark Software** for providing public CPU benchmark data
- **Google Trends** for trend analysis capabilities
- **Google News** for RSS feed access
- The open-source community for excellent tools and libraries

---

<div align="center">

**Made with ❤️ for the CPU benchmarking community**

[Report Bug](https://github.com/yourusername/benchmark-cpu/issues) · [Request Feature](https://github.com/yourusername/benchmark-cpu/issues) · [Documentation](docs/)

</div>

