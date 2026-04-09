#!/usr/bin/env python3
"""
Aggregate results from all RAG evaluation frameworks.
Combines RAGAS, BenchmarkQED, and RAGChecker results into unified reports.
"""

import json
import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any


def load_framework_results(results_dir: str, framework_name: str) -> Dict[str, Any]:
    """Load the latest results from a framework directory."""
    framework_dir = Path(results_dir)
    if not framework_dir.exists():
        print(f"⚠️  {framework_name} results directory not found: {framework_dir}")
        return {}
    
    # Find the latest combined results file
    combined_files = list(framework_dir.glob("combined_results_*.json"))
    if not combined_files:
        print(f"⚠️  No combined results found for {framework_name}")
        return {}
    
    latest_file = max(combined_files, key=os.path.getmtime)
    print(f"📊 Loading {framework_name} results from: {latest_file}")
    
    with open(latest_file, 'r') as f:
        return json.load(f)


def aggregate_all_results(ragas_dir: str, benchmark_qed_dir: str, rag_checker_dir: str) -> Dict[str, Any]:
    """Aggregate results from all evaluation frameworks."""
    
    # Load individual framework results
    ragas_results = load_framework_results(ragas_dir, "RAGAS")
    benchmark_qed_results = load_framework_results(benchmark_qed_dir, "BenchmarkQED")
    rag_checker_results = load_framework_results(rag_checker_dir, "RAGChecker")
    
    # Create aggregated structure
    aggregated = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "evaluation_frameworks": ["RAGAS", "BenchmarkQED", "RAGChecker"],
            "evaluation_types": ["reference_based", "reference_free"],
            "aggregation_version": "1.0"
        },
        "summary": {
            "total_scenarios_evaluated": 0,
            "frameworks_completed": 0,
            "evaluation_coverage": {}
        },
        "frameworks": {
            "ragas": ragas_results,
            "benchmark_qed": benchmark_qed_results,
            "rag_checker": rag_checker_results
        },
        "cross_framework_analysis": {},
        "comparative_insights": {}
    }
    
    # Calculate summary statistics
    frameworks_with_results = []
    total_scenarios = 0
    
    for framework_name, results in [("RAGAS", ragas_results), ("BenchmarkQED", benchmark_qed_results), ("RAGChecker", rag_checker_results)]:
        if results:
            frameworks_with_results.append(framework_name)
            # Extract scenario count if available
            if "summary" in results and "total_scenarios" in results["summary"]:
                total_scenarios = max(total_scenarios, results["summary"]["total_scenarios"])
    
    aggregated["summary"]["frameworks_completed"] = len(frameworks_with_results)
    aggregated["summary"]["total_scenarios_evaluated"] = total_scenarios
    aggregated["summary"]["evaluation_coverage"] = {
        "ragas": bool(ragas_results),
        "benchmark_qed": bool(benchmark_qed_results),
        "rag_checker": bool(rag_checker_results)
    }
    
    # Perform cross-framework analysis
    aggregated["cross_framework_analysis"] = perform_cross_framework_analysis(
        ragas_results, benchmark_qed_results, rag_checker_results
    )
    
    # Generate comparative insights
    aggregated["comparative_insights"] = generate_comparative_insights(
        ragas_results, benchmark_qed_results, rag_checker_results
    )
    
    return aggregated


def perform_cross_framework_analysis(ragas: Dict, benchmark_qed: Dict, rag_checker: Dict) -> Dict[str, Any]:
    """Perform cross-framework analysis to identify patterns and correlations."""
    analysis = {
        "metric_correlations": {},
        "approach_consistency": {},  # Vector vs CPG vs Comprehensive consistency
        "framework_agreement": {},
        "divergence_analysis": {}
    }
    
    # Analyze approach consistency across frameworks
    approaches = ["vector", "cpg", "comprehensive"]
    
    for approach in approaches:
        approach_scores = {}
        
        # Extract scores for this approach from each framework
        if ragas and "results" in ragas:
            approach_scores["ragas"] = extract_approach_scores(ragas["results"], approach)
        if benchmark_qed and "results" in benchmark_qed:
            approach_scores["benchmark_qed"] = extract_approach_scores(benchmark_qed["results"], approach)
        if rag_checker and "results" in rag_checker:
            approach_scores["rag_checker"] = extract_approach_scores(rag_checker["results"], approach)
        
        analysis["approach_consistency"][approach] = approach_scores
    
    return analysis


def extract_approach_scores(results: List[Dict], approach: str) -> Dict[str, float]:
    """Extract scores for a specific approach from framework results."""
    # This is a placeholder - actual implementation would depend on the 
    # specific structure of each framework's results
    return {
        "average_score": 0.0,
        "score_range": [0.0, 1.0],
        "metric_count": 0
    }


def generate_comparative_insights(ragas: Dict, benchmark_qed: Dict, rag_checker: Dict) -> Dict[str, Any]:
    """Generate insights comparing different frameworks and approaches."""
    insights = {
        "best_performing_approach": {},
        "metric_highlights": {},
        "framework_strengths": {},
        "recommendations": []
    }
    
    # Analyze which approach (Vector/CPG/Comprehensive) performs best
    approaches = ["vector", "cpg", "comprehensive"]
    approach_performance = {}
    
    for approach in approaches:
        approach_performance[approach] = {
            "frameworks_evaluated": 0,
            "average_scores": {},
            "consistency_rating": "unknown"
        }
    
    insights["best_performing_approach"] = approach_performance
    
    # Generate framework-specific insights
    insights["framework_strengths"] = {
        "ragas": "Comprehensive faithfulness and relevancy metrics" if ragas else "Not evaluated",
        "benchmark_qed": "Retrieval precision and response quality metrics" if benchmark_qed else "Not evaluated", 
        "rag_checker": "Hallucination detection and consistency validation" if rag_checker else "Not evaluated"
    }
    
    # Generate recommendations
    recommendations = []
    if ragas and benchmark_qed and rag_checker:
        recommendations.append("All three frameworks completed - comprehensive evaluation achieved")
    else:
        missing = []
        if not ragas: missing.append("RAGAS")
        if not benchmark_qed: missing.append("BenchmarkQED")
        if not rag_checker: missing.append("RAGChecker")
        recommendations.append(f"Consider running missing frameworks: {', '.join(missing)}")
    
    insights["recommendations"] = recommendations
    
    return insights


def main():
    parser = argparse.ArgumentParser(description="Aggregate RAG evaluation results")
    parser.add_argument("--ragas-results", required=True, help="Path to RAGAS results directory")
    parser.add_argument("--benchmark-qed-results", required=True, help="Path to BenchmarkQED results directory")
    parser.add_argument("--rag-checker-results", required=True, help="Path to RAGChecker results directory")
    parser.add_argument("--output", required=True, help="Output file path")
    
    args = parser.parse_args()
    
    print("📊 Aggregating RAG evaluation results...")
    print(f"🔍 RAGAS results: {args.ragas_results}")
    print(f"🎯 BenchmarkQED results: {args.benchmark_qed_results}")
    print(f"🔬 RAGChecker results: {args.rag_checker_results}")
    print(f"💾 Output: {args.output}")
    
    # Aggregate results
    aggregated = aggregate_all_results(
        args.ragas_results,
        args.benchmark_qed_results, 
        args.rag_checker_results
    )
    
    # Save aggregated results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(aggregated, f, indent=2)
    
    print(f"✅ Aggregated results saved to: {args.output}")
    print(f"📊 Summary: {aggregated['summary']['frameworks_completed']}/3 frameworks completed")
    print(f"🎯 Total scenarios: {aggregated['summary']['total_scenarios_evaluated']}")


if __name__ == "__main__":
    main()