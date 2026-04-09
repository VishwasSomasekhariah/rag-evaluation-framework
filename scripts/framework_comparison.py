#!/usr/bin/env python3
"""
Framework Comparison Script

This script compares all evaluation frameworks side-by-side,
analyzing their strengths, consistencies, and overall performance patterns.
"""

import json
import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import pandas as pd
import numpy as np


def compare_frameworks(results_dir: str, output_type: str = "reference_based") -> Dict[str, Any]:
    """Compare all evaluation frameworks comprehensively."""
    
    results_path = Path(results_dir)
    
    # Framework directories
    framework_dirs = {
        "ragas": results_path / "ragas",
        "benchmark_qed": results_path / "benchmark-qed", 
        "rag_checker": results_path / "rag-checker"
    }
    
    comparison = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "evaluation_type": output_type,
            "description": f"Comprehensive comparison of evaluation frameworks ({output_type})"
        },
        "framework_data": {},
        "performance_comparison": {},
        "consistency_analysis": {},
        "metric_coverage": {},
        "correlation_analysis": {},
        "recommendations": []
    }
    
    # Load data from all frameworks
    for framework_name, framework_dir in framework_dirs.items():
        framework_data = load_framework_data(framework_dir, output_type)
        if framework_data:
            comparison["framework_data"][framework_name] = framework_data
    
    if not comparison["framework_data"]:
        raise ValueError("No framework data found")
    
    # Analyze performance across frameworks
    comparison["performance_comparison"] = analyze_framework_performance(comparison["framework_data"])
    
    # Analyze consistency
    comparison["consistency_analysis"] = analyze_framework_consistency(comparison["framework_data"])
    
    # Analyze metric coverage
    comparison["metric_coverage"] = analyze_metric_coverage(comparison["framework_data"])
    
    # Analyze correlations between frameworks
    comparison["correlation_analysis"] = analyze_framework_correlations(comparison["framework_data"])
    
    # Generate recommendations
    comparison["recommendations"] = generate_framework_recommendations(comparison)
    
    return comparison


def load_framework_data(framework_dir: Path, output_type: str) -> Optional[Dict[str, Any]]:
    """Load data from a specific framework directory."""
    
    if not framework_dir.exists():
        return None
    
    # Find relevant results files
    pattern = f"{output_type}_*.json"
    result_files = list(framework_dir.glob(pattern))
    
    if not result_files:
        return None
    
    # Use the latest file
    latest_file = max(result_files, key=os.path.getmtime)
    
    try:
        with open(latest_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️  Failed to load data from {framework_dir}: {e}")
        return None


def analyze_framework_performance(framework_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze performance across frameworks."""
    
    analysis = {
        "overall_scores": {},
        "approach_performance": {},
        "metric_performance": {},
        "rankings": {}
    }
    
    # Calculate overall scores for each framework
    framework_overall = {}
    approach_scores = {"vector": {}, "cpg": {}, "comprehensive": {}}
    metric_scores = {}
    
    for framework_name, data in framework_data.items():
        if "approach_results" not in data:
            continue
        
        framework_values = []
        framework_metrics = set()
        
        for approach, approach_data in data["approach_results"].items():
            if approach_data.get("status") != "success" or "metrics" not in approach_data:
                continue
            
            approach_values = []
            
            for metric_name, metric_data in approach_data["metrics"].items():
                metric_mean = metric_data.get("mean", 0.0)
                framework_values.append(metric_mean)
                approach_values.append(metric_mean)
                framework_metrics.add(metric_name)
                
                # Track metric performance across frameworks
                if metric_name not in metric_scores:
                    metric_scores[metric_name] = {}
                if framework_name not in metric_scores[metric_name]:
                    metric_scores[metric_name][framework_name] = []
                metric_scores[metric_name][framework_name].append(metric_mean)
            
            # Track approach performance
            if approach_values:
                approach_scores[approach][framework_name] = np.mean(approach_values)
        
        # Calculate framework overall score
        if framework_values:
            framework_overall[framework_name] = {
                "mean": np.mean(framework_values),
                "std": np.std(framework_values),
                "count": len(framework_values),
                "metrics_covered": len(framework_metrics)
            }
    
    analysis["overall_scores"] = framework_overall
    analysis["approach_performance"] = approach_scores
    analysis["metric_performance"] = metric_scores
    
    # Generate rankings
    if framework_overall:
        sorted_frameworks = sorted(framework_overall.items(), 
                                 key=lambda x: x[1]["mean"], reverse=True)
        analysis["rankings"] = {
            "by_overall_score": [
                {"framework": name, "score": data["mean"], "std": data["std"]} 
                for name, data in sorted_frameworks
            ],
            "best_framework": sorted_frameworks[0][0],
            "most_comprehensive": max(framework_overall.items(), 
                                    key=lambda x: x[1]["metrics_covered"])[0]
        }
    
    return analysis


def analyze_framework_consistency(framework_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze consistency within and across frameworks."""
    
    analysis = {
        "internal_consistency": {},
        "cross_approach_consistency": {},
        "stability_metrics": {}
    }
    
    for framework_name, data in framework_data.items():
        if "approach_results" not in data:
            continue
        
        approach_means = []
        approach_stds = []
        metric_consistency = {}
        
        for approach, approach_data in data["approach_results"].items():
            if approach_data.get("status") != "success" or "metrics" not in approach_data:
                continue
            
            approach_metric_means = []
            
            for metric_name, metric_data in approach_data["metrics"].items():
                metric_mean = metric_data.get("mean", 0.0)
                metric_std = metric_data.get("std", 0.0)
                
                approach_metric_means.append(metric_mean)
                
                # Track metric consistency across approaches
                if metric_name not in metric_consistency:
                    metric_consistency[metric_name] = []
                metric_consistency[metric_name].append(metric_mean)
            
            if approach_metric_means:
                approach_means.append(np.mean(approach_metric_means))
                approach_stds.append(np.std(approach_metric_means))
        
        # Internal consistency (how consistent are the approach scores)
        if approach_means:
            analysis["internal_consistency"][framework_name] = {
                "approach_mean_std": np.std(approach_means),
                "approach_mean_range": max(approach_means) - min(approach_means),
                "consistency_score": 1.0 - (np.std(approach_means) / np.mean(approach_means)) if np.mean(approach_means) > 0 else 0.0
            }
        
        # Metric consistency within framework
        metric_consistency_scores = {}
        for metric, scores in metric_consistency.items():
            if len(scores) > 1:
                metric_consistency_scores[metric] = 1.0 - (np.std(scores) / np.mean(scores)) if np.mean(scores) > 0 else 0.0
        
        if metric_consistency_scores:
            analysis["cross_approach_consistency"][framework_name] = metric_consistency_scores
    
    # Overall stability ranking
    if analysis["internal_consistency"]:
        stability_ranking = sorted(analysis["internal_consistency"].items(),
                                 key=lambda x: x[1]["consistency_score"], reverse=True)
        analysis["stability_metrics"] = {
            "most_stable": stability_ranking[0][0] if stability_ranking else None,
            "least_stable": stability_ranking[-1][0] if stability_ranking else None,
            "stability_rankings": [
                {"framework": name, "consistency_score": data["consistency_score"]}
                for name, data in stability_ranking
            ]
        }
    
    return analysis


def analyze_metric_coverage(framework_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze metric coverage across frameworks."""
    
    analysis = {
        "metrics_by_framework": {},
        "common_metrics": [],
        "unique_metrics": {},
        "coverage_matrix": {}
    }
    
    all_metrics = set()
    framework_metrics = {}
    
    # Collect all metrics from all frameworks
    for framework_name, data in framework_data.items():
        if "approach_results" not in data:
            continue
        
        framework_metric_set = set()
        
        for approach, approach_data in data["approach_results"].items():
            if approach_data.get("status") == "success" and "metrics" in approach_data:
                metrics = set(approach_data["metrics"].keys())
                framework_metric_set.update(metrics)
                all_metrics.update(metrics)
        
        framework_metrics[framework_name] = framework_metric_set
        analysis["metrics_by_framework"][framework_name] = sorted(list(framework_metric_set))
    
    # Find common metrics (present in all frameworks)
    if framework_metrics:
        common_metrics = set.intersection(*framework_metrics.values())
        analysis["common_metrics"] = sorted(list(common_metrics))
        
        # Find unique metrics for each framework
        for framework_name, metrics in framework_metrics.items():
            unique = metrics - set.union(*(m for n, m in framework_metrics.items() if n != framework_name))
            analysis["unique_metrics"][framework_name] = sorted(list(unique))
        
        # Create coverage matrix
        coverage_matrix = {}
        for metric in sorted(all_metrics):
            coverage_matrix[metric] = {
                framework: metric in framework_metrics.get(framework, set())
                for framework in framework_metrics.keys()
            }
        analysis["coverage_matrix"] = coverage_matrix
    
    return analysis


def analyze_framework_correlations(framework_data: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze correlations between framework scores."""
    
    analysis = {
        "pairwise_correlations": {},
        "agreement_analysis": {},
        "divergence_points": []
    }
    
    # Collect comparable scores (same metrics across frameworks)
    comparable_data = {}
    
    # Find metrics that exist in multiple frameworks
    for framework_name, data in framework_data.items():
        if "approach_results" not in data:
            continue
        
        for approach, approach_data in data["approach_results"].items():
            if approach_data.get("status") != "success" or "metrics" not in approach_data:
                continue
            
            for metric_name, metric_data in approach_data["metrics"].items():
                key = f"{approach}_{metric_name}"
                if key not in comparable_data:
                    comparable_data[key] = {}
                
                comparable_data[key][framework_name] = metric_data.get("mean", 0.0)
    
    # Calculate pairwise correlations
    frameworks = list(framework_data.keys())
    correlations = {}
    
    for i, fw1 in enumerate(frameworks):
        for fw2 in frameworks[i+1:]:
            scores1, scores2 = [], []
            
            for key, framework_scores in comparable_data.items():
                if fw1 in framework_scores and fw2 in framework_scores:
                    scores1.append(framework_scores[fw1])
                    scores2.append(framework_scores[fw2])
            
            if len(scores1) > 1:  # Need at least 2 points for correlation
                correlation = np.corrcoef(scores1, scores2)[0, 1]
                correlations[f"{fw1}_vs_{fw2}"] = {
                    "correlation": float(correlation) if not np.isnan(correlation) else 0.0,
                    "data_points": len(scores1)
                }
    
    analysis["pairwise_correlations"] = correlations
    
    # Agreement analysis
    agreement_scores = {}
    for key, framework_scores in comparable_data.items():
        if len(framework_scores) >= 2:
            scores = list(framework_scores.values())
            agreement = 1.0 - (np.std(scores) / np.mean(scores)) if np.mean(scores) > 0 else 0.0
            agreement_scores[key] = {
                "agreement_score": float(agreement),
                "score_range": float(max(scores) - min(scores)),
                "frameworks": list(framework_scores.keys())
            }
    
    if agreement_scores:
        # Find highest and lowest agreement points
        sorted_agreement = sorted(agreement_scores.items(), key=lambda x: x[1]["agreement_score"])
        
        analysis["agreement_analysis"] = {
            "highest_agreement": sorted_agreement[-1] if sorted_agreement else None,
            "lowest_agreement": sorted_agreement[0] if sorted_agreement else None,
            "average_agreement": np.mean([data["agreement_score"] for data in agreement_scores.values()])
        }
        
        # Identify significant divergence points
        low_agreement_threshold = 0.3
        analysis["divergence_points"] = [
            {"metric_approach": key, **data}
            for key, data in agreement_scores.items()
            if data["agreement_score"] < low_agreement_threshold
        ]
    
    return analysis


def generate_framework_recommendations(comparison: Dict[str, Any]) -> List[str]:
    """Generate recommendations based on the framework comparison."""
    
    recommendations = []
    
    # Performance-based recommendations
    if "rankings" in comparison["performance_comparison"]:
        rankings = comparison["performance_comparison"]["rankings"]
        if rankings.get("best_framework"):
            recommendations.append(
                f"🏆 For overall performance, consider using {rankings['best_framework']} "
                f"as it shows the highest average scores across all metrics"
            )
        
        if rankings.get("most_comprehensive"):
            best = rankings.get("best_framework")
            comprehensive = rankings.get("most_comprehensive")
            if comprehensive != best:
                recommendations.append(
                    f"📊 For comprehensive evaluation, {comprehensive} covers the most metrics, "
                    f"while {best} has the highest scores"
                )
    
    # Consistency-based recommendations
    if "stability_metrics" in comparison["consistency_analysis"]:
        stability = comparison["consistency_analysis"]["stability_metrics"]
        if stability.get("most_stable"):
            recommendations.append(
                f"🎯 For consistent results across approaches, {stability['most_stable']} "
                f"shows the most stable performance patterns"
            )
    
    # Coverage-based recommendations
    if "common_metrics" in comparison["metric_coverage"]:
        common_count = len(comparison["metric_coverage"]["common_metrics"])
        total_frameworks = len(comparison["framework_data"])
        
        if common_count > 0:
            recommendations.append(
                f"🔄 {common_count} metrics are available across all frameworks, "
                f"enabling direct comparisons"
            )
        
        unique_metrics = comparison["metric_coverage"]["unique_metrics"]
        for framework, metrics in unique_metrics.items():
            if metrics:
                recommendations.append(
                    f"✨ {framework} offers unique insights with exclusive metrics: "
                    f"{', '.join(metrics[:3])}{'...' if len(metrics) > 3 else ''}"
                )
    
    # Correlation-based recommendations
    if "pairwise_correlations" in comparison["correlation_analysis"]:
        correlations = comparison["correlation_analysis"]["pairwise_correlations"]
        
        # Find highest correlation
        if correlations:
            highest_corr = max(correlations.items(), key=lambda x: x[1]["correlation"])
            if highest_corr[1]["correlation"] > 0.7:
                frameworks = highest_corr[0].split("_vs_")
                recommendations.append(
                    f"🤝 {frameworks[0]} and {frameworks[1]} show high agreement "
                    f"(correlation: {highest_corr[1]['correlation']:.3f}), suggesting similar evaluation perspectives"
                )
    
    # Divergence-based recommendations
    if "divergence_points" in comparison["correlation_analysis"]:
        divergences = comparison["correlation_analysis"]["divergence_points"]
        if divergences:
            recommendations.append(
                f"⚠️  {len(divergences)} metric-approach combinations show significant "
                f"disagreement between frameworks - consider investigating these differences"
            )
    
    # General recommendations
    recommendations.append(
        "💡 Consider using multiple frameworks for comprehensive evaluation, "
        "as each may capture different aspects of RAG performance"
    )
    
    if len(comparison["framework_data"]) >= 2:
        recommendations.append(
            "🔍 Compare results across frameworks to identify consistent patterns "
            "and potential evaluation blind spots"
        )
    
    return recommendations


def main():
    parser = argparse.ArgumentParser(description="Framework Comparison Analysis")
    parser.add_argument("--results-dir", required=True, help="Path to results directory")
    parser.add_argument("--type", choices=["reference_based", "reference_free"], default="reference_based",
                       help="Type of evaluation results to compare")
    parser.add_argument("--output", required=True, help="Output file path")
    
    args = parser.parse_args()
    
    print(f"🔍 Comparing evaluation frameworks ({args.type})...")
    
    comparison = compare_frameworks(args.results_dir, args.type)
    
    # Save results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(comparison, f, indent=2)
    
    print(f"✅ Framework comparison completed: {args.output}")
    print(f"📊 Frameworks analyzed: {len(comparison['framework_data'])}")
    print(f"💡 Recommendations: {len(comparison['recommendations'])}")
    
    # Print key recommendations
    for i, rec in enumerate(comparison["recommendations"][:5], 1):
        print(f"   {i}. {rec}")
    
    if len(comparison["recommendations"]) > 5:
        print(f"   ... and {len(comparison['recommendations']) - 5} more recommendations")


if __name__ == "__main__":
    main()