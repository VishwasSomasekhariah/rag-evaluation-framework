#!/usr/bin/env python3
"""
Single Metric Analysis Script

This script analyzes a single metric across all frameworks and approaches,
providing detailed insights and visualizations for that specific metric.
"""

import json
import argparse
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np


def analyze_single_metric(results_dir: str, metric_name: str, output_type: str = "reference_based") -> Dict[str, Any]:
    """Analyze a single metric across all frameworks and approaches."""
    
    results_path = Path(results_dir)
    
    # Framework directories
    framework_dirs = {
        "ragas": results_path / "ragas",
        "benchmark_qed": results_path / "benchmark-qed", 
        "rag_checker": results_path / "rag-checker"
    }
    
    analysis = {
        "metadata": {
            "timestamp": datetime.now().isoformat(),
            "metric_analyzed": metric_name,
            "evaluation_type": output_type,
            "description": f"Detailed analysis of {metric_name} across all frameworks and approaches"
        },
        "metric_data": {},
        "statistical_analysis": {},
        "framework_comparison": {},
        "approach_comparison": {},
        "insights": []
    }
    
    # Collect metric data from all frameworks
    for framework_name, framework_dir in framework_dirs.items():
        if not framework_dir.exists():
            continue
            
        # Find relevant results files
        pattern = f"{output_type}_*.json"
        result_files = list(framework_dir.glob(pattern))
        
        if not result_files:
            continue
            
        # Use the latest file
        latest_file = max(result_files, key=os.path.getmtime)
        
        try:
            with open(latest_file, 'r') as f:
                framework_results = json.load(f)
            
            # Extract metric data for each approach
            framework_metric_data = {}
            
            if "approach_results" in framework_results:
                for approach, approach_data in framework_results["approach_results"].items():
                    if (approach_data.get("status") == "success" and 
                        "metrics" in approach_data and 
                        metric_name in approach_data["metrics"]):
                        
                        metric_info = approach_data["metrics"][metric_name]
                        framework_metric_data[approach] = {
                            "mean": metric_info.get("mean", 0.0),
                            "std": metric_info.get("std", 0.0),
                            "min": metric_info.get("min", 0.0),
                            "max": metric_info.get("max", 0.0),
                            "values": metric_info.get("values", []),
                            "count": len(metric_info.get("values", []))
                        }
            
            if framework_metric_data:
                analysis["metric_data"][framework_name] = framework_metric_data
                
        except Exception as e:
            print(f"⚠️  Failed to load {framework_name} results: {e}")
    
    # Perform statistical analysis
    analysis["statistical_analysis"] = perform_statistical_analysis(analysis["metric_data"], metric_name)
    
    # Framework comparison
    analysis["framework_comparison"] = compare_frameworks(analysis["metric_data"], metric_name)
    
    # Approach comparison
    analysis["approach_comparison"] = compare_approaches(analysis["metric_data"], metric_name)
    
    # Generate insights
    analysis["insights"] = generate_metric_insights(analysis, metric_name)
    
    return analysis


def perform_statistical_analysis(metric_data: Dict[str, Any], metric_name: str) -> Dict[str, Any]:
    """Perform statistical analysis on the metric data."""
    
    stats = {
        "overall_statistics": {},
        "distribution_analysis": {},
        "variance_analysis": {}
    }
    
    # Collect all values across frameworks and approaches
    all_values = []
    framework_means = []
    approach_means = {"vector": [], "cpg": [], "comprehensive": []}
    
    for framework, framework_data in metric_data.items():
        framework_values = []
        for approach, approach_data in framework_data.items():
            values = approach_data.get("values", [])
            all_values.extend(values)
            framework_values.extend(values)
            
            mean_score = approach_data.get("mean", 0.0)
            if mean_score > 0:
                approach_means[approach].append(mean_score)
        
        if framework_values:
            framework_means.append(np.mean(framework_values))
    
    # Overall statistics
    if all_values:
        stats["overall_statistics"] = {
            "total_evaluations": len(all_values),
            "global_mean": float(np.mean(all_values)),
            "global_std": float(np.std(all_values)),
            "global_min": float(np.min(all_values)),
            "global_max": float(np.max(all_values)),
            "percentile_25": float(np.percentile(all_values, 25)),
            "percentile_50": float(np.percentile(all_values, 50)),
            "percentile_75": float(np.percentile(all_values, 75))
        }
    
    # Distribution analysis
    if all_values:
        stats["distribution_analysis"] = {
            "score_ranges": {
                "excellent": len([v for v in all_values if v >= 0.8]),
                "good": len([v for v in all_values if 0.6 <= v < 0.8]),
                "fair": len([v for v in all_values if 0.4 <= v < 0.6]),
                "poor": len([v for v in all_values if v < 0.4])
            },
            "distribution_shape": analyze_distribution_shape(all_values)
        }
    
    # Variance analysis
    if framework_means:
        stats["variance_analysis"] = {
            "framework_variance": float(np.var(framework_means)),
            "approach_variances": {
                approach: float(np.var(means)) if means else 0.0
                for approach, means in approach_means.items()
            }
        }
    
    return stats


def analyze_distribution_shape(values: List[float]) -> Dict[str, Any]:
    """Analyze the shape of the distribution."""
    
    try:
        # Calculate skewness and kurtosis approximations
        mean = np.mean(values)
        std = np.std(values)
        
        if std == 0:
            return {"description": "No variance in scores"}
        
        # Simple skewness approximation
        skewness = np.mean([(x - mean) ** 3 for x in values]) / (std ** 3)
        
        shape_info = {
            "mean": float(mean),
            "std": float(std),
            "skewness": float(skewness),
            "description": ""
        }
        
        if abs(skewness) < 0.5:
            shape_info["description"] = "Approximately normal distribution"
        elif skewness > 0.5:
            shape_info["description"] = "Right-skewed (tail extends right)"
        else:
            shape_info["description"] = "Left-skewed (tail extends left)"
        
        return shape_info
        
    except Exception:
        return {"description": "Could not analyze distribution shape"}


def compare_frameworks(metric_data: Dict[str, Any], metric_name: str) -> Dict[str, Any]:
    """Compare performance across frameworks."""
    
    comparison = {
        "framework_rankings": {},
        "consistency_analysis": {},
        "strength_analysis": {}
    }
    
    # Calculate framework averages
    framework_averages = {}
    framework_consistency = {}
    
    for framework, framework_data in metric_data.items():
        all_framework_values = []
        approach_means = []
        
        for approach, approach_data in framework_data.items():
            values = approach_data.get("values", [])
            mean_score = approach_data.get("mean", 0.0)
            
            if values:
                all_framework_values.extend(values)
                approach_means.append(mean_score)
        
        if all_framework_values:
            framework_averages[framework] = np.mean(all_framework_values)
            framework_consistency[framework] = np.std(approach_means) if len(approach_means) > 1 else 0.0
    
    # Rank frameworks by performance
    if framework_averages:
        sorted_frameworks = sorted(framework_averages.items(), key=lambda x: x[1], reverse=True)
        comparison["framework_rankings"] = {
            "by_performance": [{"framework": f, "score": float(s)} for f, s in sorted_frameworks],
            "best_performing": sorted_frameworks[0][0] if sorted_frameworks else None,
            "worst_performing": sorted_frameworks[-1][0] if sorted_frameworks else None
        }
    
    # Consistency analysis
    if framework_consistency:
        sorted_consistency = sorted(framework_consistency.items(), key=lambda x: x[1])
        comparison["consistency_analysis"] = {
            "by_consistency": [{"framework": f, "std_dev": float(s)} for f, s in sorted_consistency],
            "most_consistent": sorted_consistency[0][0] if sorted_consistency else None,
            "least_consistent": sorted_consistency[-1][0] if sorted_consistency else None
        }
    
    return comparison


def compare_approaches(metric_data: Dict[str, Any], metric_name: str) -> Dict[str, Any]:
    """Compare performance across different retrieval approaches."""
    
    comparison = {
        "approach_averages": {},
        "approach_rankings": {},
        "cross_framework_consistency": {}
    }
    
    # Collect approach scores across all frameworks
    approach_scores = {"vector": [], "cpg": [], "comprehensive": []}
    
    for framework, framework_data in metric_data.items():
        for approach, approach_data in framework_data.items():
            mean_score = approach_data.get("mean", 0.0)
            if mean_score > 0:
                approach_scores[approach].append(mean_score)
    
    # Calculate approach averages
    for approach, scores in approach_scores.items():
        if scores:
            comparison["approach_averages"][approach] = {
                "mean": float(np.mean(scores)),
                "std": float(np.std(scores)),
                "count": len(scores)
            }
    
    # Rank approaches
    approach_means = {app: data["mean"] for app, data in comparison["approach_averages"].items()}
    if approach_means:
        sorted_approaches = sorted(approach_means.items(), key=lambda x: x[1], reverse=True)
        comparison["approach_rankings"] = {
            "by_performance": [{"approach": a, "score": float(s)} for a, s in sorted_approaches],
            "best_approach": sorted_approaches[0][0] if sorted_approaches else None
        }
    
    return comparison


def generate_metric_insights(analysis: Dict[str, Any], metric_name: str) -> List[str]:
    """Generate insights based on the analysis."""
    
    insights = []
    
    # Performance insights
    if "framework_rankings" in analysis["framework_comparison"]:
        rankings = analysis["framework_comparison"]["framework_rankings"]
        if rankings.get("best_performing"):
            insights.append(f"🏆 {rankings['best_performing']} performs best on {metric_name}")
    
    if "approach_rankings" in analysis["approach_comparison"]:
        rankings = analysis["approach_comparison"]["approach_rankings"]
        if rankings.get("best_approach"):
            insights.append(f"🎯 {rankings['best_approach']} approach generally scores highest")
    
    # Statistical insights
    if "overall_statistics" in analysis["statistical_analysis"]:
        stats = analysis["statistical_analysis"]["overall_statistics"]
        global_mean = stats.get("global_mean", 0)
        
        if global_mean > 0.8:
            insights.append(f"📈 Overall {metric_name} scores are excellent (mean: {global_mean:.3f})")
        elif global_mean > 0.6:
            insights.append(f"📊 Overall {metric_name} scores are good (mean: {global_mean:.3f})")
        elif global_mean > 0.4:
            insights.append(f"📉 Overall {metric_name} scores are fair (mean: {global_mean:.3f})")
        else:
            insights.append(f"⚠️  Overall {metric_name} scores need improvement (mean: {global_mean:.3f})")
    
    # Consistency insights
    if "consistency_analysis" in analysis["framework_comparison"]:
        consistency = analysis["framework_comparison"]["consistency_analysis"]
        if consistency.get("most_consistent"):
            insights.append(f"🎯 {consistency['most_consistent']} shows most consistent {metric_name} scores")
    
    # Distribution insights
    if "distribution_analysis" in analysis["statistical_analysis"]:
        dist = analysis["statistical_analysis"]["distribution_analysis"]
        if "score_ranges" in dist:
            ranges = dist["score_ranges"]
            total = sum(ranges.values())
            if total > 0:
                excellent_pct = ranges["excellent"] / total * 100
                if excellent_pct > 50:
                    insights.append(f"✨ {excellent_pct:.1f}% of evaluations show excellent {metric_name}")
                elif ranges["poor"] / total * 100 > 30:
                    insights.append(f"⚠️  {ranges['poor'] / total * 100:.1f}% of evaluations show poor {metric_name}")
    
    return insights


def main():
    parser = argparse.ArgumentParser(description="Single Metric Analysis")
    parser.add_argument("--results-dir", required=True, help="Path to results directory")
    parser.add_argument("--metric", required=True, help="Metric name to analyze")
    parser.add_argument("--type", choices=["reference_based", "reference_free"], default="reference_based",
                       help="Type of evaluation results to analyze")
    parser.add_argument("--output", required=True, help="Output file path")
    
    args = parser.parse_args()
    
    print(f"📊 Analyzing {args.metric} across all frameworks...")
    
    analysis = analyze_single_metric(args.results_dir, args.metric, args.type)
    
    # Save results
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, 'w') as f:
        json.dump(analysis, f, indent=2)
    
    print(f"✅ Single metric analysis completed: {args.output}")
    print(f"🎯 Metric: {args.metric}")
    print(f"📈 Insights: {len(analysis['insights'])} generated")
    
    # Print key insights
    for insight in analysis["insights"]:
        print(f"   {insight}")


if __name__ == "__main__":
    main()