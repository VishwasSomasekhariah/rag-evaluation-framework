#!/usr/bin/env python3
"""
Aggregate reference-based evaluation results from all frameworks.
"""

import json
import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


def aggregate_reference_based_results(results_dir: str) -> Dict[str, Any]:
    """Aggregate reference-based results from all frameworks."""
    
    results_path = Path(results_dir)
    
    # Load reference-based results from each framework
    frameworks = {
        "ragas": results_path / "ragas",
        "benchmark_qed": results_path / "benchmark-qed", 
        "rag_checker": results_path / "rag-checker"
    }
    
    aggregated = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "evaluation_type": "reference_based",
            "description": "Reference-based evaluation uses raw retrieval results as ground truth"
        },
        "summary": {
            "frameworks_evaluated": [],
            "total_scenarios": 0,
            "metrics_analyzed": []
        },
        "results": {},
        "comparative_analysis": {}
    }
    
    all_metrics = set()
    
    for framework_name, framework_dir in frameworks.items():
        if not framework_dir.exists():
            continue
            
        # Find latest reference-based results
        ref_files = list(framework_dir.glob("reference_based_*.json"))
        if not ref_files:
            continue
            
        latest_file = max(ref_files, key=os.path.getmtime)
        
        try:
            with open(latest_file, 'r') as f:
                framework_results = json.load(f)
                
            aggregated["results"][framework_name] = framework_results
            aggregated["summary"]["frameworks_evaluated"].append(framework_name)
            
            # Extract metrics
            if "metrics" in framework_results:
                all_metrics.update(framework_results["metrics"].keys())
                
        except Exception as e:
            print(f"⚠️  Failed to load {framework_name} results: {e}")
    
    aggregated["summary"]["metrics_analyzed"] = sorted(list(all_metrics))
    
    # Perform comparative analysis
    aggregated["comparative_analysis"] = analyze_reference_based_performance(aggregated["results"])
    
    return aggregated


def analyze_reference_based_performance(results: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze performance across reference-based evaluations."""
    
    analysis = {
        "retrieval_quality": {},
        "context_relevance": {},
        "factual_accuracy": {},
        "cross_framework_consistency": {}
    }
    
    # Analyze common reference-based metrics
    common_metrics = {
        "context_relevancy": "How relevant is retrieved context to the query",
        "context_precision": "Precision of retrieved context",  
        "context_recall": "Recall of relevant context",
        "retrieval_precision": "Precision of retrieval system",
        "retrieval_recall": "Recall of retrieval system",
        "factual_consistency": "Consistency with retrieved facts",
        "context_coverage": "Coverage of query by retrieved context"
    }
    
    for metric, description in common_metrics.items():
        metric_scores = {}
        
        for framework, framework_results in results.items():
            if "metrics" in framework_results and metric in framework_results["metrics"]:
                metric_scores[framework] = framework_results["metrics"][metric]
        
        if metric_scores:
            analysis["retrieval_quality" if "retrieval" in metric else 
                    "context_relevance" if "context" in metric else
                    "factual_accuracy"][metric] = {
                "description": description,
                "framework_scores": metric_scores,
                "average_score": sum(metric_scores.values()) / len(metric_scores),
                "score_variance": calculate_variance(list(metric_scores.values()))
            }
    
    return analysis


def calculate_variance(scores: List[float]) -> float:
    """Calculate variance of scores."""
    if len(scores) < 2:
        return 0.0
    
    mean = sum(scores) / len(scores)
    variance = sum((x - mean) ** 2 for x in scores) / len(scores)
    return variance


def main():
    parser = argparse.ArgumentParser(description="Aggregate reference-based evaluation results")
    parser.add_argument("--results-dir", required=True, help="Path to results directory")
    parser.add_argument("--output", required=True, help="Output file path")
    
    args = parser.parse_args()
    
    print("🔍 Aggregating reference-based evaluation results...")
    
    aggregated = aggregate_reference_based_results(args.results_dir)
    
    # Save results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(aggregated, f, indent=2)
    
    print(f"✅ Reference-based results aggregated: {args.output}")
    print(f"📊 Frameworks: {', '.join(aggregated['summary']['frameworks_evaluated'])}")
    print(f"📈 Metrics: {len(aggregated['summary']['metrics_analyzed'])}")


if __name__ == "__main__":
    main()