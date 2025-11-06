#!/usr/bin/env python3
"""Test script to evaluate model number parsing accuracy."""
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
script_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(script_dir))

# Import the functions we need
try:
    from agents.web_sources import parse_model_number, extract_specs_from_passmark_name
except ImportError:
    try:
        from web_sources import parse_model_number, extract_specs_from_passmark_name
    except ImportError:
        # Direct import if running from agents directory
        import importlib.util
        spec = importlib.util.spec_from_file_location("web_sources", script_dir / "web_sources.py")
        web_sources = importlib.util.module_from_spec(spec)
        # Mock the dependencies that aren't needed for this test
        import types
        mock_pytrends = types.ModuleType('pytrends')
        mock_pytrends.request = types.ModuleType('pytrends.request')
        mock_feedparser = types.ModuleType('feedparser')
        sys.modules['pytrends'] = mock_pytrends
        sys.modules['pytrends.request'] = mock_pytrends.request
        sys.modules['feedparser'] = mock_feedparser
        spec.loader.exec_module(web_sources)
        parse_model_number = web_sources.parse_model_number
        extract_specs_from_passmark_name = web_sources.extract_specs_from_passmark_name

def test_model_parsing():
    """Test model number parsing accuracy."""
    print("=" * 60)
    print("Model Number Parsing Test")
    print("=" * 60)
    
    test_cpus = [
        "AMD Ryzen 9 7950X3D",
        "AMD Ryzen 9 7900X",
        "AMD Ryzen 7 7800X3D",
        "Intel Core i9-14900K",
        "Intel Core i7-14700K",
        "Intel Core i5-14600K",
        "AMD EPYC 9755",
        "AMD EPYC 9655",
        "AMD Ryzen Threadripper PRO 9995WX",
        "Intel Xeon w9-3595X",
        "Intel Core Ultra 9 185H",
    ]
    
    print("\nTesting Model Number Parsing:")
    print("-" * 60)
    for cpu in test_cpus:
        parsed = parse_model_number(cpu)
        print(f"\n{cpu}:")
        print(f"  Manufacturer: {parsed['manufacturer']}")
        print(f"  Family: {parsed['family']}")
        print(f"  Series: {parsed['series']}")
        print(f"  Model Number: {parsed['model_num']}")
        print(f"  Generation: {parsed['generation']}")
        print(f"  Variant: {parsed['variant']}")
    
    print("\n" + "=" * 60)
    print("Testing Spec Extraction:")
    print("-" * 60)
    
    success_count = 0
    for cpu in test_cpus:
        cores, threads, base_clock, max_turbo, cache, tdp, memory, process = extract_specs_from_passmark_name(cpu)
        has_specs = cores and threads and base_clock and max_turbo
        status = "✓" if has_specs else "✗"
        if has_specs:
            success_count += 1
        
        print(f"\n{status} {cpu}:")
        if has_specs:
            print(f"  Cores: {cores}, Threads: {threads}")
            print(f"  Base: {base_clock} GHz, Turbo: {max_turbo} GHz")
            print(f"  Cache: {cache}, TDP: {tdp}W")
            print(f"  Memory: {memory}, Process: {process}")
        else:
            print(f"  Missing specs")
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {success_count}/{len(test_cpus)} CPUs have complete specs")
    print("=" * 60)
    
    if success_count == len(test_cpus):
        print("✓ SUCCESS: All CPUs parsed correctly!")
    elif success_count >= len(test_cpus) * 0.8:
        print("✓ GOOD: Most CPUs parsed correctly")
    else:
        print("⚠ NEEDS IMPROVEMENT: Some CPUs need better parsing")

if __name__ == "__main__":
    test_model_parsing()