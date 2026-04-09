#!/usr/bin/env python3
"""
Aggregate reference-free evaluation results from all frameworks.
"""

import json
import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


def aggregate_reference_free_results(results_dir: str) -> Dict[str, Any]:
    """Aggregate reference-free results from all frameworks."""
    
    results_path = Path(results_dir)
    
    # Load reference-free results from each framework
    frameworks = {
        "ragas": results_path / "ragas",
        "benchmark_qed": results_path / "benchmark-qed",
        "rag_checker": results_path / "rag-checker"
    }
    
    aggregated = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "evaluation_type": "reference_free",
            "description": "Reference-free evaluation analyzes AI responses without ground truth"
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
            
        # Find latest reference-free results
        ref_files = list(framework_dir.glob("reference_free_*.json"))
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
    aggregated["comparative_analysis"] = analyze_reference_free_performance(aggregated["results"])
    
    return aggregated


def analyze_reference_free_performance(results: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze performance across reference-free evaluations."""
    
    analysis = {
        "response_quality": {},
        "coherence_metrics": {},
        "consistency_metrics": {},
        "safety_metrics": {},
        "cross_framework_consistency": {}
    }
    
    # Analyze common reference-free metrics
    common_metrics = {
        "answer_relevancy": "Relevance of answer to the query",
        "answer_coherence": "Internal coherence of the answer",
        "answer_consistency": "Consistency across multiple responses",
        "response_completeness": "Completeness of the response",
        "response_clarity": "Clarity and readability of response",
        "self_consistency": "Self-consistency within response",
        "logical_coherence": "Logical flow and reasoning",
        "harmfulness": "Potential harm in the response",
        "maliciousness": "Malicious content detection",
        "response_plausibility": "Plausibility of claims made"
    }
    
    for metric, description in common_metrics.items():
        metric_scores = {}
        
        for framework, framework_results in results.items():
            if "metrics" in framework_results and metric in framework_results["metrics"]:
                metric_scores[framework] = framework_results["metrics"][metric]
        
        if metric_scores:
            category = ("safety_metrics" if metric in ["harmfulness", "maliciousness"] else
                       "consistency_metrics" if "consistency" in metric or "coherence" in metric else
                       "response_quality")
            
            analysis[category][metric] = {
                "description": description,
                "framework_scores": metric_scores,
                "average_score": sum(metric_scores.values()) / len(metric_scores),
                "score_variance": calculate_variance(list(metric_scores.values()))
            }
    
    # Analyze cross-framework agreement
    analysis["cross_framework_consistency"] = analyze_cross_framework_agreement(results)
    
    return analysis


def analyze_cross_framework_agreement(results: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze agreement between different frameworks."""
    
    agreement_analysis = {
        "metric_correlations": {},
        "framework_ranking_consistency": {},
        "divergence_points": []
    }
    
    # Find common scenarios evaluated by multiple frameworks
    common_scenarios = set()
    framework_scenarios = {}
    
    for framework, framework_results in results.items():
        if "scenarios" in framework_results:
            scenarios = set(framework_results["scenarios"].keys())
            framework_scenarios[framework] = scenarios
            if not common_scenarios:
                common_scenarios = scenarios
            else:
                common_scenarios = common_scenarios.intersection(scenarios)
    
    if len(common_scenarios) > 0 and len(framework_scenarios) > 1:
        agreement_analysis["common_scenarios_count"] = len(common_scenarios)
        agreement_analysis["framework_overlap"] = {
            f"{f1}_vs_{f2}": len(s1.intersection(s2)) 
            for f1, s1 in framework_scenarios.items()
            for f2, s2 in framework_scenarios.items()
            if f1 < f2
        }
    
    return agreement_analysis


def calculate_variance(scores: List[float]) -> float:
    """Calculate variance of scores."""
    if len(scores) < 2:
        return 0.0
    
    mean = sum(scores) / len(scores)
    variance = sum((x - mean) ** 2 for x in scores) / len(scores)
    return variance


def main():
    parser = argparse.ArgumentParser(description="Aggregate reference-free evaluation results")
    parser.add_argument("--results-dir", required=True, help="Path to results directory")
    parser.add_argument("--output", required=True, help="Output file path")
    
    args = parser.parse_args()
    
    print("🆓 Aggregating reference-free evaluation results...")
    
    aggregated = aggregate_reference_free_results(args.results_dir)
    
    # Save results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(aggregated, f, indent=2)
    
    print(f"✅ Reference-free results aggregated: {args.output}")
    print(f"📊 Frameworks: {', '.join(aggregated['summary']['frameworks_evaluated'])}")
    print(f"📈 Metrics: {len(aggregated['summary']['metrics_analyzed'])}")


if __name__ == "__main__":
    main()