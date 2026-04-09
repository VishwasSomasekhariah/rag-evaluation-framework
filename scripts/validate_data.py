#!/usr/bin/env python3
"""
Simple data validation script for RAG evaluation framework.
"""
import json
import sys
import argparse

def main():
    parser = argparse.ArgumentParser(description="Validate RAG evaluation data file")
    parser.add_argument("--input", required=True, help="Input JSON file to validate")
    args = parser.parse_args()
    
    try:
        print(f"🔍 Validating data file: {args.input}")
        
        with open(args.input, 'r') as f:
            data = json.load(f)
        
        total_scenarios = data.get("total_scenarios", 0)
        completed_scenarios = data.get("completed_scenarios", 0)
        results_count = len(data.get("results", []))
        
        print(f"✅ Data file validation successful!")
        print(f"📊 Total scenarios: {total_scenarios}")
        print(f"📊 Completed scenarios: {completed_scenarios}")
        print(f"📊 Results found: {results_count}")
        
        if completed_scenarios != results_count:
            print(f"⚠️  Warning: Completed scenarios ({completed_scenarios}) != Results count ({results_count})")
        
        return 0
        
    except FileNotFoundError:
        print(f"❌ Error: File not found: {args.input}")
        return 1
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON format: {e}")
        return 1
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())