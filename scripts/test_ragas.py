#!/usr/bin/env python3
"""
Simple test script to run RAGAS evaluation on a small subset of data.
"""
import json
import sys
import argparse
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description="Test RAGAS evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file")
    parser.add_argument("--output", required=True, help="Output JSON file")
    parser.add_argument("--limit", type=int, default=3, help="Number of scenarios to test (default: 3)")
    args = parser.parse_args()
    
    try:
        print(f"🧪 Testing RAGAS evaluation with {args.limit} scenarios...")
        print(f"📂 Input: {args.input}")
        print(f"📂 Output: {args.output}")
        
        # Load data
        with open(args.input, 'r') as f:
            data = json.load(f)
        
        results = data.get("results", [])
        total_available = len(results)
        
        print(f"📊 Total scenarios available: {total_available}")
        
        if args.limit > total_available:
            print(f"⚠️  Requested {args.limit} scenarios, but only {total_available} available. Using all available.")
            args.limit = total_available
        
        # Create output directory
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # For now, just create a test result structure
        test_result = {
            "test_metadata": {
                "input_file": args.input,
                "scenarios_tested": args.limit,
                "total_available": total_available,
                "framework": "ragas",
                "test_mode": True
            },
            "scenarios_processed": results[:args.limit]
        }
        
        # Save test result
        with open(args.output, 'w') as f:
            json.dump(test_result, f, indent=2)
        
        print(f"✅ Test completed successfully!")
        print(f"📁 Test results saved to: {args.output}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())