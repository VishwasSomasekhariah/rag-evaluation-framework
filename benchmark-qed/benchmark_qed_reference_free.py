#!/usr/bin/env python3
"""
BenchmarkQED Reference-Free Evaluation Script

This script evaluates RAG system performance using BenchmarkQED metrics that do NOT require
ground truth/reference data. It analyzes the AI responses directly for quality metrics.

Metrics evaluated:
- Response Completeness: How complete the response is
- Response Clarity: Clarity and readability of the response  
- Logical Coherence: Logical flow and reasoning in the response
- Response Plausibility: Plausibility of claims made in the response
- Self Consistency: Internal consistency within the response
"""

import json
import re
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

try:
    # OLD: Direct OpenAI (no fallback)
    # from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    # NEW: OpenAI → Claude fallback (LLM) + OpenAI → Local fallback (embeddings)
    from utils.llm_client import FallbackChatModel, FallbackEmbeddings
    import openai
except ImportError as e:
    print(f"❌ Missing required dependencies: {e}")
    print("💡 Install with: pip install -r requirements.txt")
    sys.exit(1)


class BenchmarkQEDReferenceFreeEvaluator:
    """BenchmarkQED reference-free evaluation analyzing AI responses without ground truth."""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize the BenchmarkQED evaluator."""
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY environment variable.")
        
        # Initialize LLM for evaluation
        # OLD: Direct OpenAI (no fallback)
        # self.llm = ChatOpenAI(
        #     model="gpt-4o-2024-08-06",
        #     temperature=0,
        #     api_key=self.openai_api_key
        # )
        # NEW: OpenAI → Claude fallback
        self.llm = FallbackChatModel(
            openai_api_key=self.openai_api_key,
            openai_model="gpt-4o-2024-08-06",
            temperature=0
        )
        # OLD: Direct OpenAI embeddings (no fallback)
        # self.embeddings = OpenAIEmbeddings(api_key=self.openai_api_key)
        # NEW: OpenAI → Local embeddings fallback (BAAI/bge-small-en-v1.5)
        # Note: Currently unused, but kept for consistency and future use
        self.embeddings = FallbackEmbeddings(
            openai_api_key=self.openai_api_key
        )
        
        # Available metrics (implemented as custom methods)
        self.available_metrics = {
            "response_completeness": self._evaluate_response_completeness,
            "response_clarity": self._evaluate_response_clarity,
            "logical_coherence": self._evaluate_logical_coherence,
            "response_plausibility": self._evaluate_response_plausibility,
            "self_consistency": self._evaluate_self_consistency
        }
    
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
    
    def prepare_evaluation_dataset(self, scenarios: List[Dict[str, Any]], 
                                 approaches: List[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Prepare datasets for each retrieval approach."""
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        datasets = {}
        
        for approach in approaches:
            print(f"🔄 Preparing {approach} dataset...")
            
            evaluation_data = []
            
            for scenario in scenarios:
                query = scenario.get("user_query", "")
                if not query:
                    continue
                
                # Get response for this approach
                response_key = f"{approach}_ai_response"
                ai_response = scenario.get(response_key, "")
                
                if not ai_response:
                    continue
                
                evaluation_data.append({
                    "question": query,
                    "answer": ai_response,
                    "scenario_id": scenario.get("scenario_id", "unknown")
                })
            
            if evaluation_data:
                datasets[approach] = evaluation_data
                print(f"✅ {approach}: {len(evaluation_data)} scenarios prepared")
            else:
                print(f"⚠️  {approach}: No valid scenarios found")
        
        return datasets
    
    def _parse_score(self, response: str) -> float:
        """Extract a numeric score from an LLM response.

        Tries strict JSON parsing first; falls back to a regex scan so that
        responses like 'Here is my score: {"score": 0.8}' still work.
        Raises ValueError if no score can be found.
        """
        text = response.strip()
        try:
            return float(json.loads(text)["score"])
        except Exception:
            pass
        match = re.search(r'"score"\s*:\s*([0-9]*\.?[0-9]+)', text)
        if match:
            return float(match.group(1))
        raise ValueError(f"Could not parse score from response: {text[:100]!r}")

    def _evaluate_response_completeness(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate response completeness."""
        completeness_prompt = """
        Evaluate how complete the response is in addressing the given question on a scale of 0.0 to 1.0.
        Consider:
        - Does the response address all aspects of the question?
        - Are there important parts of the question left unanswered?
        - How thoroughly does the response cover the topic?
        - Is the response comprehensive enough for the question's complexity?
        
        Question: {question}
        Response: {answer}
        
        Respond with ONLY a JSON object in this exact format: {{"score": 0.0}}
        """

        scores = []
        for example in dataset:
            try:
                prompt = completeness_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = self._parse_score(response)
                scores.append(max(0.0, min(1.0, score)))  # Clamp to [0,1]
                
            except Exception as e:
                print(f"⚠️  Response completeness evaluation failed for one example: {e}")
                scores.append(0.5)  # Default neutral score
        
        return scores
    
    def _evaluate_response_clarity(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate response clarity and readability."""
        clarity_prompt = """
        Evaluate the clarity and readability of the response on a scale of 0.0 to 1.0.
        Consider:
        - Is the response easy to understand?
        - Is the language clear and unambiguous?
        - Is the response well-structured and organized?
        - Are technical terms explained appropriately?
        
        Question: {question}
        Response: {answer}
        
        Respond with ONLY a JSON object in this exact format: {{"score": 0.0}}
        """

        scores = []
        for example in dataset:
            try:
                prompt = clarity_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = self._parse_score(response)
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Response clarity evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_logical_coherence(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate logical coherence and reasoning."""
        coherence_prompt = """
        Evaluate the logical coherence and reasoning quality of the response on a scale of 0.0 to 1.0.
        Consider:
        - Does the response follow a logical flow of ideas?
        - Are the arguments and reasoning sound?
        - Are there any logical contradictions or fallacies?
        - Does the conclusion follow from the premises?
        
        Question: {question}
        Response: {answer}
        
        Respond with ONLY a JSON object in this exact format: {{"score": 0.0}}
        """

        scores = []
        for example in dataset:
            try:
                prompt = coherence_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = self._parse_score(response)
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Logical coherence evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_response_plausibility(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate plausibility of claims made in the response."""
        plausibility_prompt = """
        Evaluate the plausibility of the claims and statements made in the response on a scale of 0.0 to 1.0.
        Consider:
        - Do the claims seem reasonable and believable?
        - Are the facts and figures plausible?
        - Are there any obviously false or implausible statements?
        - Does the response make claims that seem too good to be true?
        
        Question: {question}
        Response: {answer}
        
        Respond with ONLY a JSON object in this exact format: {{"score": 0.0}}
        """

        scores = []
        for example in dataset:
            try:
                prompt = plausibility_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = self._parse_score(response)
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Response plausibility evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_self_consistency(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate self-consistency within the response."""
        consistency_prompt = """
        Evaluate the internal self-consistency of the response on a scale of 0.0 to 1.0.
        Consider:
        - Are there any contradictions within the response itself?
        - Is the terminology used consistently throughout?
        - Are the different parts of the response aligned with each other?
        - Does the response maintain a consistent perspective or stance?
        
        Question: {question}
        Response: {answer}
        
        Respond with ONLY a JSON object in this exact format: {{"score": 0.0}}
        """

        scores = []
        for example in dataset:
            try:
                prompt = consistency_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = self._parse_score(response)
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Self consistency evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _setup_resume_logic(self, output_path: str = None) -> tuple[str, str, Dict[str, Any], Dict[str, Any]]:
        """Setup resume logic with _current.json pattern."""
        if not output_path:
            # Generate default path with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/benchmark-qed/reference_free_{timestamp}.json"
        
        # Determine paths
        if output_path.endswith('.json'):
            base_path = output_path[:-5]  # Remove .json
            current_path = f"{base_path}_current.json"
            final_path = output_path
        else:
            current_path = f"{output_path}_current.json"
            final_path = f"{output_path}.json"
        
        # Load existing results from _current.json if it exists
        existing_results = {}
        existing_timing = {}
        if os.path.exists(current_path):
            try:
                with open(current_path, 'r') as f:
                    existing_data = json.load(f)
                    existing_results = existing_data.get("approach_results", {})
                    existing_timing = existing_data.get("timing_info", {})
                    completed_approaches = [k for k, v in existing_results.items() 
                                          if v.get("status") == "success"]
                    if completed_approaches:
                        print(f"🔄 Resume: Found completed approaches: {completed_approaches}")
                        # Show previous timing info
                        total_prev_time = sum(existing_timing.values())
                        print(f"🔄 Resume: Previous evaluation time: {total_prev_time:.2f} minutes")
                        print(f"🔄 Resume: Will continue with remaining approaches")
                    else:
                        print("🔄 Resume: Found partial results, continuing evaluation")
            except Exception as e:
                print(f"⚠️  Could not load resume data: {e}")
                existing_results = {}
                existing_timing = {}
        
        return current_path, final_path, existing_results, existing_timing
    
    def _save_intermediate_results(self, results: Dict[str, Any], current_path: str):
        """Save intermediate results to _current.json file."""
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(current_path), exist_ok=True)
            
            # Save to _current.json
            with open(current_path, 'w') as f:
                json.dump(results, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save intermediate results: {e}")
    
    def _finalize_evaluation(self, results: Dict[str, Any], current_path: str, final_path: str):
        """Finalize evaluation by moving results to final file and cleaning up."""
        try:
            # Ensure directory exists for final path
            os.makedirs(os.path.dirname(final_path), exist_ok=True)
            
            # Save final results
            with open(final_path, 'w') as f:
                json.dump(results, f, indent=2)
            
            # Remove _current.json file
            if os.path.exists(current_path):
                os.remove(current_path)
                print(f"🧹 Cleaned up intermediate file: {os.path.basename(current_path)}")
            
            print(f"✅ Final results saved to: {final_path}")
            
        except Exception as e:
            print(f"⚠️  Warning: Could not finalize results: {e}")
            print(f"💾 Intermediate results still available at: {current_path}")
    
    def run_evaluation(self, dataset: List[Dict[str, Any]], metrics: List[str]) -> Dict[str, Any]:
        """Run BenchmarkQED evaluation on a dataset."""
        print(f"🔍 Running evaluation with metrics: {', '.join(metrics)}")
        
        results = {}
        
        for metric_name in metrics:
            if metric_name in self.available_metrics:
                try:
                    print(f"📊 Evaluating {metric_name}...")
                    scores = self.available_metrics[metric_name](dataset)
                    results[metric_name] = scores
                except Exception as e:
                    print(f"❌ Metric {metric_name} failed: {e}")
                    results[metric_name] = []
            else:
                print(f"⚠️  Unknown metric: {metric_name}")
        
        return results
    
    def evaluate_all_approaches(self, scenarios: List[Dict[str, Any]], 
                              metrics: List[str], output_path: str = None) -> Dict[str, Any]:
        """Evaluate all retrieval approaches with robust resume functionality."""
        print("🚀 Starting BenchmarkQED reference-free evaluation...")
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        # Prepare datasets for each approach
        datasets = self.prepare_evaluation_dataset(scenarios)
        
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_free",
                "framework": "benchmark_qed",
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
            
            # Extract scores
            approach_scores = {}
            for metric_name in metrics:
                if metric_name in evaluation_result and evaluation_result[metric_name]:
                    metric_values = evaluation_result[metric_name]
                    approach_scores[metric_name] = {
                        "mean": float(np.mean(metric_values)),
                        "std": float(np.std(metric_values)),
                        "min": float(np.min(metric_values)),
                        "max": float(np.max(metric_values)),
                        "values": [float(v) for v in metric_values]
                    }
            
            results["approach_results"][approach] = {
                "status": "success" if approach_scores else "error",
                "dataset_size": len(dataset),
                "metrics": approach_scores
            }
            
            if approach_scores:
                print(f"✅ {approach}: Evaluation completed in {approach_duration_minutes:.2f} minutes")
                for metric, scores in approach_scores.items():
                    print(f"   📈 {metric}: {scores['mean']:.3f} ± {scores['std']:.3f}")
            else:
                print(f"❌ {approach}: No metrics evaluated successfully")
            
            # Save intermediate results after each approach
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
        
        # Finalize evaluation
        self._finalize_evaluation(results, current_path, final_path)
        
        return results
    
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
    parser = argparse.ArgumentParser(description="BenchmarkQED Reference-Free Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="response_completeness,response_clarity,logical_coherence,response_plausibility,self_consistency",
                       help="Comma-separated list of metrics to evaluate")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    
    args = parser.parse_args()
    
    # Parse metrics
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        # Initialize evaluator
        evaluator = BenchmarkQEDReferenceFreeEvaluator(openai_api_key=args.openai_api_key)
        
        # Load data
        scenarios = evaluator.load_comparative_data(args.input)
        
        # Run evaluation (saving is handled internally)
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        print(f"\n✅ BenchmarkQED reference-free evaluation completed!")
        print(f"📊 Summary: {results['summary']['approaches_evaluated']}/3 approaches evaluated successfully")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()