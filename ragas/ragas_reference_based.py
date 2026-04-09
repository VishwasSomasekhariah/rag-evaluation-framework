#!/usr/bin/env python3
"""
RAGAS Reference-Based Evaluation Script

This script evaluates RAG system performance using RAGAS metrics that require
ground truth/reference data. It uses ground truth responses from the ground truth
file for standard reference-based evaluation.

Metrics evaluated:
- Answer Correctness: Combined factual + semantic correctness vs ground truth
- Factual Correctness: Claim-level factual verification vs ground truth
- Context Recall: How much of the relevant information was retrieved
- Context Precision: Are retrieved contexts relevant and well-ranked
- Context Entity Recall: Are key entities from ground truth in retrieved contexts
- Noise Sensitivity: Does irrelevant context cause incorrect answers
"""

import json
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

try:
    from ragas import evaluate
    from ragas.run_config import RunConfig
    from ragas.metrics._answer_correctness import AnswerCorrectness
    from ragas.metrics._context_entities_recall import ContextEntityRecall
    from ragas.metrics._context_precision import LLMContextPrecisionWithReference
    from ragas.metrics._context_recall import LLMContextRecall
    from ragas.metrics._factual_correctness import FactualCorrectness
    from ragas.metrics._noise_sensitivity import NoiseSensitivity
    from ragas.metrics.base import ModeMetric
    from datasets import Dataset
    from utils.llm_client import FallbackChatModel, FallbackEmbeddings
except ImportError as e:
    print(f"Missing required dependencies: {e}")
    print("Install with: cd ragas && uv sync")
    sys.exit(1)


class RAGASReferenceBasedEvaluator:
    """RAGAS reference-based evaluation using expert-crafted ground truth responses."""
    
    def __init__(self, openai_api_key: Optional[str] = None, ground_truth_file: Optional[str] = None):
        """Initialize the RAGAS evaluator."""
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY environment variable.")

        self.llm = FallbackChatModel(
            openai_api_key=self.openai_api_key,
            openai_model="gpt-4o-2024-08-06",
            temperature=0
        )
        self.embeddings = FallbackEmbeddings(
            openai_api_key=self.openai_api_key
        )

        # All metrics work with evaluate() directly
        self.available_metrics = {
            "answer_correctness": AnswerCorrectness(),
            "factual_correctness": FactualCorrectness(),
            "context_recall": LLMContextRecall(),
            "context_precision": LLMContextPrecisionWithReference(),
            "context_entity_recall": ContextEntityRecall(),
            "noise_sensitivity": NoiseSensitivity(),
        }
        
        # Load ground truth data for default reference-based evaluation
        self.ground_truth_file = ground_truth_file or "data/ground_truth.json"
        self.ground_truth_data = self.load_ground_truth_data()
    
    def load_ground_truth_data(self) -> Dict[str, Dict[str, Any]]:
        """Load ground truth data from JSON file."""
        try:
            print(f"📚 Loading ground truth data from: {self.ground_truth_file}")
            
            with open(self.ground_truth_file, 'r') as f:
                ground_truth_list = json.load(f)
            
            # Convert list to dict keyed by query_id for fast lookup
            ground_truth_dict = {}
            for item in ground_truth_list:
                query_id = item.get("query_id")
                if query_id:
                    ground_truth_dict[query_id] = item
            
            print(f"✅ Loaded ground truth for {len(ground_truth_dict)} scenarios")
            return ground_truth_dict
            
        except FileNotFoundError:
            print(f"⚠️  Ground truth file not found: {self.ground_truth_file}")
            print("💡 Reference-based evaluation will use AI responses as fallback (not recommended)")
            return {}
        except Exception as e:
            print(f"❌ Failed to load ground truth data: {e}")
            return {}
    
    def load_comparative_data(self, input_file: str) -> List[Dict[str, Any]]:
        """Load comparative analysis data."""
        print(f"📂 Loading data from: {input_file}")
        
        with open(input_file, 'r') as f:
            data = json.load(f)
        
        if "results" not in data:
            raise ValueError("Invalid data format - missing 'results' key")
        
        scenarios = data["results"]
        print(f"📊 Loaded {len(scenarios)} scenarios for evaluation")
        
        return scenarios
    
    def extract_contexts_from_raw_results(self, raw_results_json: str) -> List[str]:
        """Convert each raw result item to a context string.

        Preserves the full content of each retrieved result without
        cherry-picking fields, so all retrieval information is available
        for evaluation.
        """
        try:
            if not raw_results_json or raw_results_json == "[]":
                return []

            raw_results = json.loads(raw_results_json)
            contexts = []

            for result in raw_results:
                if isinstance(result, dict):
                    contexts.append(json.dumps(result))
                elif isinstance(result, str) and result:
                    contexts.append(result)

            return contexts

        except (json.JSONDecodeError, Exception) as e:
            print(f"⚠️  Failed to parse raw results: {e}")
            return []
    
    def get_ground_truth_response(self, query_id: str) -> Optional[str]:
        """Get ground truth response for a specific query ID (default reference-based evaluation)."""
        if query_id in self.ground_truth_data:
            return self.ground_truth_data[query_id].get("ground_truth_response")
        return None
    
    def prepare_evaluation_dataset(self, scenarios: List[Dict[str, Any]], 
                                 approaches: List[str] = None) -> Dict[str, Dataset]:
        """Prepare datasets for each retrieval approach."""
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        datasets = {}
        
        for approach in approaches:
            print(f"🔄 Preparing {approach} dataset...")
            
            evaluation_data = {
                "question": [],
                "answer": [],
                "contexts": [],
                "ground_truth": []  # Now using actual expert ground truth responses
            }
            
            for scenario in scenarios:
                query = scenario.get("user_query", "")
                query_id = scenario.get("query_id", "")
                if not query or not query_id:
                    continue
                
                # Get response and raw results for this approach
                response_key = f"{approach}_ai_response"
                raw_results_key = f"{approach}_raw_results_json"
                
                ai_response = scenario.get(response_key, "")
                raw_results_json = scenario.get(raw_results_key, "[]")
                
                if not ai_response:
                    continue
                
                # Extract contexts from raw results
                contexts = self.extract_contexts_from_raw_results(raw_results_json)
                
                # Debug logging for first scenario
                if query == "Analyze the overall architecture of the HelloWorldApp. What are the main components and how do they interact?":
                    print(f"🔍 DEBUG - First scenario {approach}:")
                    print(f"   Raw results length: {len(raw_results_json)}")
                    print(f"   Extracted contexts count: {len(contexts)}")
                    if contexts and contexts != ["No context retrieved"]:
                        print(f"   First context preview: {contexts[0][:100]}...")
                
                if not contexts:
                    # Use a placeholder if no contexts available
                    contexts = ["No context retrieved"]
                
                # Get ground truth response for this query
                ground_truth_response = self.get_ground_truth_response(query_id)
                if not ground_truth_response:
                    print(f"⚠️  No ground truth found for {query_id}, skipping...")
                    continue
                
                # Debug ground truth for first scenario
                if query == "Analyze the overall architecture of the HelloWorldApp. What are the main components and how do they interact?":
                    print(f"   Ground truth length: {len(ground_truth_response)}")
                    print(f"   Ground truth preview: {ground_truth_response[:100]}...")
                
                evaluation_data["question"].append(query)
                evaluation_data["answer"].append(ai_response)
                evaluation_data["contexts"].append(contexts)
                evaluation_data["ground_truth"].append(ground_truth_response)
            
            if evaluation_data["question"]:
                datasets[approach] = Dataset.from_dict(evaluation_data)
                print(f"✅ {approach}: {len(evaluation_data['question'])} scenarios prepared")
            else:
                print(f"⚠️  {approach}: No valid scenarios found")
        
        return datasets
    
    def run_evaluation(self, dataset: Dataset, metrics: List[str]) -> Dict[str, Any]:
        """Run RAGAS evaluation on a dataset. Each metric runs independently for isolation."""
        import traceback
        print(f"Running evaluation with metrics: {', '.join(metrics)}")
        print(f"  Dataset columns: {list(dataset.column_names)}")
        print(f"  Dataset size: {len(dataset)}")

        metric_objs = []
        internal_to_user = {}  # map internal metric name → user-facing name
        for metric_name in metrics:
            if metric_name in self.available_metrics:
                metric_obj = self.available_metrics[metric_name]
                metric_objs.append(metric_obj)
                internal_to_user[metric_obj.name] = metric_name
            else:
                print(f"  Unknown metric: {metric_name}")

        if not metric_objs:
            return {"error": "No valid metrics specified"}

        run_config = RunConfig(max_workers=2, timeout=3600)
        results = {}

        # Run each metric independently to isolate failures
        for metric_obj in metric_objs:
            user_name = internal_to_user.get(metric_obj.name, metric_obj.name)
            # ModeMetric subclasses use "name(mode=X)" as their DataFrame column
            col_name = (f"{metric_obj.name}(mode={metric_obj.mode})"
                        if isinstance(metric_obj, ModeMetric) else metric_obj.name)
            print(f"  Evaluating {user_name} (col: {col_name})...")
            try:
                result = evaluate(
                    dataset=dataset,
                    metrics=[metric_obj],
                    llm=self.llm,
                    embeddings=self.embeddings,
                    run_config=run_config,
                    raise_exceptions=False,
                )
                if hasattr(result, 'to_pandas'):
                    df = result.to_pandas()
                    if col_name in df.columns:
                        col = df[col_name]
                        nan_count = col.isna().sum()
                        valid = col.dropna().tolist()
                        print(f"    {user_name}: {len(valid)} valid, {nan_count} NaN")
                        if valid:
                            results[user_name] = valid
                        else:
                            print(f"    ⚠️  {user_name}: all {nan_count} values are NaN - metric failed for all samples")
                    else:
                        print(f"    ⚠️  {user_name}: column '{col_name}' not found. Available: {list(df.columns)}")
            except Exception as e:
                print(f"    ❌ {user_name}: evaluation raised exception: {e}")
                traceback.print_exc()

        if not results:
            return {"error": "No metrics evaluated successfully"}
        return results
    
    def evaluate_all_approaches(self, scenarios: List[Dict[str, Any]], 
                              metrics: List[str], output_path: str = None) -> Dict[str, Any]:
        """Evaluate all retrieval approaches with robust resume functionality."""
        print("🚀 Starting RAGAS reference-based evaluation...")
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        if existing_results:
            print(f"🔄 Resume mode: Found incomplete evaluation with {list(existing_results.keys())} approaches completed")
        
        # Prepare datasets for each approach
        datasets = self.prepare_evaluation_dataset(scenarios)
        
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_based",
                "framework": "ragas",
                "metrics_evaluated": metrics,
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {}
        }
        
        # Evaluate each approach
        for approach, dataset in datasets.items():
            # Skip if approach already completed (automatic resume)
            if approach in existing_results and existing_results[approach].get("status") == "success":
                print(f"⏭️  Skipping {approach} approach (already completed)")
                continue
            
            print(f"\n📊 Evaluating {approach} approach...")
            approach_start_time = __import__('time').time()
            
            evaluation_result = self.run_evaluation(dataset, metrics)
            
            # Calculate approach timing
            approach_duration_minutes = (__import__('time').time() - approach_start_time) / 60.0
            timing_info[approach] = timing_info.get(approach, 0) + approach_duration_minutes
            results["timing_info"] = timing_info  # Update results
            
            if "error" not in evaluation_result:
                # Extract scores
                approach_scores = {}
                for metric_name in metrics:
                    metric_values = evaluation_result.get(metric_name, [])
                    if isinstance(metric_values, list) and metric_values:
                        valid_values = [v for v in metric_values if not np.isnan(v)]
                        if valid_values:
                            approach_scores[metric_name] = {
                                "mean": float(np.mean(valid_values)),
                                "std": float(np.std(valid_values)),
                                "min": float(np.min(valid_values)),
                                "max": float(np.max(valid_values)),
                                "values": [float(v) for v in metric_values]
                            }

                results["approach_results"][approach] = {
                    "status": "success",
                    "dataset_size": len(dataset),
                    "metrics": approach_scores,
                }

                print(f"  {approach}: completed in {approach_duration_minutes:.2f} minutes")
                for metric, scores in approach_scores.items():
                    print(f"    {metric}: {scores['mean']:.3f} +/- {scores['std']:.3f}")

            else:
                results["approach_results"][approach] = {
                    "status": "error",
                    "error": evaluation_result["error"]
                }
                print(f"  {approach}: Evaluation failed")
            
            # Save intermediate results after each approach
            if current_path:
                self._save_intermediate_results(results, current_path)
                print(f"💾 Intermediate results saved after {approach} evaluation")
        
        # Calculate total execution time across all sessions
        total_evaluation_time = sum(timing_info.values())
        current_session_time = (__import__('time').time() - session_start_time) / 60.0
        
        # Add timing summary to results
        results["timing_summary"] = {
            "total_evaluation_time_minutes": total_evaluation_time,
            "current_session_time_minutes": current_session_time,
            "approach_breakdown_minutes": timing_info,
            "resumed_from_previous_sessions": len(existing_timing) > 0
        }
        
        # Print timing summary
        print(f"\n⏱️  Timing Summary:")
        print(f"   Total evaluation time: {total_evaluation_time:.2f} minutes")
        if existing_timing:
            print(f"   Previous sessions: {sum(existing_timing.values()):.2f} minutes")
            print(f"   Current session: {current_session_time:.2f} minutes")
        for approach, duration in timing_info.items():
            print(f"   {approach.capitalize()}: {duration:.2f} minutes")
        
        # Generate summary
        results["summary"] = self.generate_summary(results["approach_results"], metrics)
        
        # Save final results and cleanup
        self._finalize_evaluation(results, current_path, final_path)
        
        return results
    
    def _save_intermediate_results(self, results: Dict[str, Any], output_path: str):
        """Save intermediate results to file."""
        try:
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save intermediate results: {e}")
    
    def _setup_resume_logic(self, output_path: str):
        """Setup resume logic by checking for incomplete evaluations."""
        if not output_path:
            return None, None, {}
        
        # Generate paths
        output_dir = os.path.dirname(output_path)
        output_basename = os.path.basename(output_path)
        
        # Create current evaluation path
        if output_basename.endswith('.json'):
            current_basename = output_basename[:-5] + '_current.json'
        else:
            current_basename = output_basename + '_current.json'
        
        current_path = os.path.join(output_dir, current_basename)
        final_path = output_path
        
        # Check for incomplete evaluation
        existing_results = {}
        if os.path.exists(current_path):
            try:
                with open(current_path, 'r') as f:
                    existing_data = json.load(f)
                    existing_results = existing_data.get("approach_results", {})
                    existing_timing = existing_data.get("timing_info", {})
                    
                    # Check if evaluation was complete
                    expected_approaches = ["vector", "cpg", "hybrid"]
                    completed_approaches = [k for k, v in existing_results.items() 
                                          if v.get("status") == "success"]
                    
                    if len(completed_approaches) == len(expected_approaches):
                        print("✅ Found complete evaluation in current file - will start fresh")
                        # Remove the current file since it's complete
                        os.remove(current_path)
                        existing_results = {}
                    else:
                        print(f"📊 Found incomplete evaluation: {completed_approaches} complete, {set(expected_approaches) - set(completed_approaches)} remaining")
                        if existing_timing:
                            total_prev_time = sum(existing_timing.values())
                            print(f"🔄 Resume: Previous evaluation time: {total_prev_time:.2f} minutes")
                        
            except Exception as e:
                print(f"⚠️  Could not read existing current file: {e}")
                existing_results = {}
        
        existing_timing = existing_timing if 'existing_timing' in locals() else {}
        return current_path, final_path, existing_results, existing_timing
    
    def _finalize_evaluation(self, results: Dict[str, Any], current_path: str, final_path: str):
        """Finalize evaluation by saving final results and cleaning up current file."""
        try:
            # Check if all approaches completed successfully
            expected_approaches = ["vector", "cpg", "hybrid"]
            completed_approaches = [k for k, v in results.get("approach_results", {}).items() 
                                  if v.get("status") == "success"]
            
            if len(completed_approaches) == len(expected_approaches):
                # Save final results
                if final_path:
                    os.makedirs(os.path.dirname(final_path), exist_ok=True)
                    with open(final_path, 'w') as f:
                        json.dump(results, f, indent=2)
                    print(f"✅ All approaches completed! Final results saved to: {final_path}")
                
                # Clean up current file
                if current_path and os.path.exists(current_path):
                    os.remove(current_path)
                    print("🧹 Cleaned up current evaluation file")
            else:
                print(f"⚠️  Evaluation incomplete: {len(completed_approaches)}/{len(expected_approaches)} approaches completed")
                print(f"💾 Progress saved in current file for resume: {current_path}")
                
        except Exception as e:
            print(f"⚠️  Warning: Could not finalize evaluation: {e}")
    
    def generate_summary(self, approach_results: Dict[str, Any], metrics: List[str]) -> Dict[str, Any]:
        """Generate evaluation summary."""
        summary = {
            "approaches_evaluated": len([r for r in approach_results.values() if r["status"] == "success"]),
            "approaches_failed": len([r for r in approach_results.values() if r["status"] == "error"]),
            "metric_comparison": {},
            "best_performing_approach": {}
        }
        
        # Compare metrics across approaches
        for metric in metrics:
            metric_scores = {}
            for approach, result in approach_results.items():
                if (result["status"] == "success" and 
                    "metrics" in result and 
                    metric in result["metrics"]):
                    metric_scores[approach] = result["metrics"][metric]["mean"]
            
            if metric_scores:
                best_approach = max(metric_scores.items(), key=lambda x: x[1])
                summary["metric_comparison"][metric] = metric_scores
                summary["best_performing_approach"][metric] = {
                    "approach": best_approach[0],
                    "score": best_approach[1]
                }
        
        return summary


def main():
    parser = argparse.ArgumentParser(description="RAGAS Reference-Based Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="answer_correctness,factual_correctness,context_recall,context_precision,context_entity_recall,noise_sensitivity",
                       help="Comma-separated list of metrics to evaluate")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--ground-truth", help="Ground truth JSON file path (default: data/ground_truth.json)")
    
    args = parser.parse_args()
    
    # Parse metrics
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        # Initialize evaluator
        evaluator = RAGASReferenceBasedEvaluator(
            openai_api_key=args.openai_api_key,
            ground_truth_file=args.ground_truth
        )
        
        # Load data
        scenarios = evaluator.load_comparative_data(args.input)
        
        # Run evaluation
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        # Save results
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ RAGAS reference-based evaluation completed!")
        print(f"📁 Results saved to: {args.output}")
        print(f"📊 Summary: {results['summary']['approaches_evaluated']}/3 approaches evaluated successfully")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()