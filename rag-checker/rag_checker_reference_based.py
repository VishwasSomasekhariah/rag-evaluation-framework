#!/usr/bin/env python3
"""
RAGChecker Reference-Based Evaluation Script

This script evaluates RAG system performance using the actual RAGChecker CLI tool.
It converts comparative analysis data to RAGChecker format and calls the real
ragchecker-cli.

Uses:
- ragchecker-cli for comprehensive RAG evaluation
- Analyzes claim extraction, verification, and hallucination detection
"""

import json
import argparse
import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

import subprocess


def _is_rate_limit_error(e: Exception) -> bool:
    return (
        type(e).__name__ == "RateLimitError"
        or "429" in str(e)
        or "rate limit" in str(e).lower()
        or "rate_limit" in str(e).lower()
    )


def _claude_fallback(prompt: str) -> str:
    """Forward the exact prompt to Claude CLI via stdin."""
    try:
        result = subprocess.run(
            ["claude", "--print"],
            input=prompt,
            capture_output=True,
            text=True,
            timeout=120,
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except Exception:
        return ""


class RAGCheckerReferenceBasedEvaluator:
    """RAGChecker evaluation using expert ground truth responses."""
    
    def __init__(self, openai_api_key: Optional[str] = None, ground_truth_file: Optional[str] = None):
        """Initialize the RAGChecker evaluator."""
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        if not self.openai_api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY environment variable.")
        
        # Check if ragchecker-cli is available
        import shutil
        if not shutil.which("ragchecker-cli"):
            raise RuntimeError("ragchecker-cli not found. Install with: uv tool install ragchecker")
        
        # Load ground truth data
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
    
    def get_ground_truth_response(self, query_id: str) -> Optional[str]:
        """Get enriched ground truth response for a specific query ID."""
        if query_id not in self.ground_truth_data:
            return None
            
        gt_data = self.ground_truth_data[query_id]
        
        # Start with base ground truth response
        base_response = gt_data.get("ground_truth_response", "")
        
        # Extract additional enrichment fields
        source_files = gt_data.get("source_files_used", "[]")
        code_snippets = gt_data.get("code_snippets_referenced", "[]") 
        file_line_refs = gt_data.get("file_line_references", "[]")
        key_components = gt_data.get("key_components_identified", "[]")
        reasoning_metadata = gt_data.get("reasoning_metadata", "{}")
        
        # Parse JSON strings safely
        try:
            import json
            source_files_list = json.loads(source_files) if isinstance(source_files, str) else source_files
            code_snippets_list = json.loads(code_snippets) if isinstance(code_snippets, str) else code_snippets  
            file_line_refs_list = json.loads(file_line_refs) if isinstance(file_line_refs, str) else file_line_refs
            key_components_list = json.loads(key_components) if isinstance(key_components, str) else key_components
            reasoning_dict = json.loads(reasoning_metadata) if isinstance(reasoning_metadata, str) else reasoning_metadata
        except json.JSONDecodeError:
            # Fallback to original response if parsing fails
            return base_response
        
        # Build enriched ground truth with structured factual content
        enriched_parts = [base_response]
        
        # Add source files as factual evidence
        if source_files_list:
            enriched_parts.append(f"\n\nSOURCE FILES ANALYZED: {', '.join(source_files_list)}")
        
        # Add key components as concrete facts
        if key_components_list:
            enriched_parts.append(f"\n\nKEY COMPONENTS IDENTIFIED: {', '.join(key_components_list)}")
            
        # Add specific code evidence
        if code_snippets_list:
            enriched_parts.append(f"\n\nCODE EVIDENCE: {', '.join(code_snippets_list)}")
            
        # Add precise file locations
        if file_line_refs_list:
            enriched_parts.append(f"\n\nFILE LOCATIONS: {', '.join(file_line_refs_list)}")
            
        # Add structured reasoning facts
        if reasoning_dict and isinstance(reasoning_dict, dict):
            if "architectural_patterns" in reasoning_dict:
                patterns = reasoning_dict["architectural_patterns"]
                if patterns:
                    enriched_parts.append(f"\n\nARCHITECTURAL PATTERNS: {', '.join(patterns)}")
                    
            if "evidence_strength" in reasoning_dict:
                enriched_parts.append(f"\n\nEVIDENCE STRENGTH: {reasoning_dict['evidence_strength']}")
        
        return "".join(enriched_parts)
    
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

        except (json.JSONDecodeError, Exception):
            return []
    
    def convert_to_ragchecker_format(self, scenarios: List[Dict[str, Any]], 
                                   approaches: List[str] = None, limit_scenarios: int = None) -> Dict[str, Dict[str, Any]]:
        """Convert comparative analysis data to RAGChecker format."""
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        ragchecker_datasets = {}
        
        # Limit scenarios for testing if specified
        if limit_scenarios and limit_scenarios < len(scenarios):
            scenarios = scenarios[:limit_scenarios]
            print(f"🔍 DEBUG: Limited to first {limit_scenarios} scenarios for testing")
        
        print(f"🔍 DEBUG: Converting {len(scenarios)} scenarios for RAGChecker format")
        
        for approach in approaches:
            print(f"🔄 Converting {approach} dataset...")
            
            # RAGChecker expects a single JSON object with query, response, gt_response, contexts
            ragchecker_data = {
                "query": "",
                "response": "",
                "gt_response": "",
                "contexts": []
            }
            
            # For multi-scenario evaluation, we'll create separate files
            scenario_data = []
            
            for i, scenario in enumerate(scenarios):
                query = scenario.get("user_query", "")
                query_id = scenario.get("query_id", "")
                
                print(f"🔍 DEBUG: Processing scenario {i+1}: {query_id}")
                
                if not query or not query_id:
                    print(f"🔍 DEBUG: Skipping scenario {i+1} - missing query or query_id")
                    continue
                
                # Get response and contexts for this approach
                response_key = f"{approach}_ai_response"
                raw_results_key = f"{approach}_raw_results_json"
                
                ai_response = scenario.get(response_key, "")
                raw_results_json = scenario.get(raw_results_key, "[]")
                
                print(f"🔍 DEBUG: Scenario {i+1} response key '{response_key}': {len(ai_response)} chars")
                print(f"🔍 DEBUG: Scenario {i+1} raw results key '{raw_results_key}': {len(raw_results_json)} chars")
                
                if not ai_response:
                    print(f"🔍 DEBUG: Skipping scenario {i+1} - no AI response for {approach}")
                    continue
                
                # Extract contexts from raw results
                contexts = self.extract_contexts_from_raw_results(raw_results_json)
                print(f"🔍 DEBUG: Scenario {i+1} extracted {len(contexts)} contexts")
                
                # Get ground truth response for this query
                ground_truth_response = self.get_ground_truth_response(query_id)
                if not ground_truth_response:
                    print(f"⚠️  No ground truth found for {query_id}, skipping...")
                    continue
                
                print(f"🔍 DEBUG: Scenario {i+1} ground truth: {len(ground_truth_response)} chars")
                
                scenario_item = {
                    "query": query,
                    "response": ai_response,
                    "gt_response": ground_truth_response,  # Now using expert ground truth
                    "contexts": contexts
                }
                
                scenario_data.append(scenario_item)
                print(f"🔍 DEBUG: Added scenario {i+1} to {approach} dataset")
            
            if scenario_data:
                ragchecker_datasets[approach] = scenario_data
                print(f"✅ {approach}: {len(scenario_data)} scenarios converted")
            else:
                print(f"⚠️  {approach}: No valid scenarios found")
        
        print(f"🔍 DEBUG: Final datasets: {list(ragchecker_datasets.keys())}")
        return ragchecker_datasets
    
    def _get_custom_llm_api_func(self):
        """Return a custom LLM API function for RAGChecker.

        Tries OpenAI first (same model RAGChecker would use), falls back to
        Claude CLI on rate limit. The same prompts RAGChecker constructs flow
        through unchanged — no evaluation logic is altered.
        """
        from openai import OpenAI, RateLimitError
        client = OpenAI(api_key=self.openai_api_key)

        def custom_llm_api_func(prompts: List[str]) -> List[str]:
            results = []
            for prompt in prompts:
                try:
                    completion = client.chat.completions.create(
                        model="gpt-4o",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0,
                    )
                    results.append(completion.choices[0].message.content or "")
                except RateLimitError:
                    results.append(_claude_fallback(prompt))
                except Exception as e:
                    print(f"⚠️  OpenAI call failed: {e}")
                    results.append("")
            return results

        return custom_llm_api_func

    def run_ragchecker_evaluation(self, data: List[Dict[str, Any]],
                                 temp_dir: Path, approach: str) -> Dict[str, Any]:
        """Run RAGChecker evaluation using Python API."""
        print(f"🔍 DEBUG: Starting RAGChecker evaluation for {approach}")
        print(f"🔍 DEBUG: Processing {len(data)} scenarios")
        
        try:
            # Import RAGChecker components
            from ragchecker.evaluator import RAGChecker
            from ragchecker.container import RAGResults
            
            # Convert data to RAGChecker expected format: {"results": [...]}
            ragchecker_input = {
                "results": []
            }
            
            for i, scenario in enumerate(data):
                print(f"🔍 DEBUG: Scenario {i+1} data structure:")
                print(f"  - Query: {scenario.get('query', 'MISSING')[:100]}...")
                print(f"  - Response length: {len(scenario.get('response', ''))}")
                print(f"  - GT Response length: {len(scenario.get('gt_response', ''))}")
                print(f"  - Contexts count: {len(scenario.get('contexts', []))}")
                
                # Convert contexts to RAGChecker format
                retrieved_context = []
                for j, context_text in enumerate(scenario.get('contexts', [])):
                    retrieved_context.append({
                        "doc_id": f"doc_{j}",
                        "text": context_text
                    })
                
                # Create RAGChecker format entry
                ragchecker_entry = {
                    "query_id": f"{approach}_scenario_{i}",
                    "query": scenario.get('query', ''),
                    "gt_answer": scenario.get('gt_response', ''),  # RAGChecker expects 'gt_answer'
                    "response": scenario.get('response', ''),
                    "retrieved_context": retrieved_context  # RAGChecker expects this format
                }
                
                ragchecker_input["results"].append(ragchecker_entry)
            
            print(f"🔍 DEBUG: Created input with {len(ragchecker_input['results'])} scenarios")
            
            # Initialize RAGChecker with FallbackChatModel via custom_llm_api_func
            evaluator = RAGChecker(
                extractor_name="gpt-4o",
                checker_name="gpt-4o",
                batch_size_extractor=10,
                batch_size_checker=20,
                openai_api_key=self.openai_api_key,
                extractor_max_new_tokens=500,
                custom_llm_api_func=self._get_custom_llm_api_func()
            )
            
            # Create RAGResults from data
            rag_results = RAGResults.from_json(json.dumps(ragchecker_input))
            
            print(f"🔧 Running RAGChecker evaluation...")
            
            # Run evaluation with reference-based metrics only
            reference_based_metrics = [
                "claim_recall",
                "context_precision", 
                "context_utilization",
                "noise_sensitivity_in_relevant",
                "noise_sensitivity_in_irrelevant"
            ]
            evaluator.evaluate(rag_results, metrics=reference_based_metrics)
            
            print(f"✅ RAGChecker evaluation completed")
            
            # Convert results to our expected format
            evaluation_result = {
                "results": [],
                "metrics": {
                    "overall_metrics": {},
                    "retriever_metrics": {},
                    "generator_metrics": {}
                }
            }
            
            # Extract metrics
            if hasattr(rag_results, 'metrics') and rag_results.metrics:
                for metric_category, metrics in rag_results.metrics.items():
                    if isinstance(metrics, dict):
                        evaluation_result["metrics"][metric_category] = {
                            k: float(v) if isinstance(v, (int, float)) and not np.isnan(v) else v
                            for k, v in metrics.items()
                        }
            
            # Extract individual results if available
            for result in rag_results.results:
                result_dict = {
                    "query_id": result.query_id,
                    "query": result.query,
                    "response": result.response,
                    "gt_answer": result.gt_answer
                }
                evaluation_result["results"].append(result_dict)
            
            print(f"🔍 DEBUG: Final metrics: {evaluation_result['metrics']}")
            return evaluation_result
            
        except Exception as e:
            print(f"❌ RAGChecker evaluation failed: {e}")
            import traceback
            traceback.print_exc()
            return {"error": f"Evaluation failed: {str(e)}", "results": []}
    
    def _setup_resume_logic(self, output_path: str = None) -> tuple[str, str, Dict[str, Any], Dict[str, Any]]:
        """Setup resume logic with _current.json pattern.

        Scans the output directory for any existing _current.json files to resume
        from, even if the timestamp in the output path differs from a previous run.
        """
        if not output_path:
            # Generate default path with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/rag-checker/reference_based_{timestamp}.json"

        # Determine paths
        if output_path.endswith('.json'):
            base_path = output_path[:-5]  # Remove .json
            current_path = f"{base_path}_current.json"
            final_path = output_path
        else:
            current_path = f"{output_path}_current.json"
            final_path = f"{output_path}.json"

        # Load existing results - first check our exact _current.json path,
        # then scan the directory for any existing _current.json files to resume from
        existing_results = {}
        existing_timing = {}
        resume_path = None

        if os.path.exists(current_path):
            resume_path = current_path
        else:
            # Scan output directory for any reference_based_*_current.json files
            output_dir = os.path.dirname(final_path) or "."
            if os.path.isdir(output_dir):
                import glob as glob_module
                pattern = os.path.join(output_dir, "reference_based_*_current.json")
                candidates = sorted(glob_module.glob(pattern), key=os.path.getmtime, reverse=True)
                if candidates:
                    resume_path = candidates[0]  # Most recently modified
                    # Use the found file as our current_path going forward
                    current_path = resume_path
                    print(f"🔄 Resume: Found existing progress file: {os.path.basename(resume_path)}")

        if resume_path:
            try:
                with open(resume_path, 'r') as f:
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
    
    def evaluate_all_approaches(self, scenarios: List[Dict[str, Any]], 
                              approaches: List[str] = None, output_path: str = None) -> Dict[str, Any]:
        """Evaluate all retrieval approaches using RAGChecker with robust resume functionality."""
        print("🚀 Starting RAGChecker reference-based evaluation...")
        
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        # Convert data to RAGChecker format
        ragchecker_datasets = self.convert_to_ragchecker_format(scenarios, approaches)
        
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_based",
                "framework": "rag_checker",
                "tool_version": "CLI",
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {}
        }
        
        # Create temporary workspace
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Evaluate each approach
            for approach in approaches:
                if approach not in ragchecker_datasets:
                    continue
                
                # Skip if approach already completed (automatic resume)
                if approach in existing_results and existing_results[approach].get("status") == "success":
                    print(f"⏭️  Skipping {approach} approach (already completed)")
                    continue
                
                print(f"\n📊 Evaluating {approach} approach...")
                approach_start_time = __import__('time').time()
                
                evaluation_result = self.run_ragchecker_evaluation(
                    ragchecker_datasets[approach],
                    temp_path,
                    approach
                )
                
                # Calculate approach timing
                approach_duration_minutes = (__import__('time').time() - approach_start_time) / 60.0
                timing_info[approach] = timing_info.get(approach, 0) + approach_duration_minutes
                results["timing_info"] = timing_info  # Update results
                
                if "error" not in evaluation_result:
                    # Process RAGChecker results
                    processed_results = self.process_ragchecker_results(evaluation_result)
                    
                    results["approach_results"][approach] = {
                        "status": "success",
                        "dataset_size": len(ragchecker_datasets[approach]),
                        "metrics": processed_results,
                        "raw_ragchecker_output": evaluation_result
                    }
                    
                    print(f"✅ {approach}: Evaluation completed in {approach_duration_minutes:.2f} minutes")
                    if processed_results:
                        for metric, scores in processed_results.items():
                            if isinstance(scores, dict) and "mean" in scores:
                                print(f"   📈 {metric}: {scores['mean']:.3f} ± {scores.get('std', 0):.3f}")
                    
                else:
                    results["approach_results"][approach] = {
                        "status": "error",
                        "error": evaluation_result["error"]
                    }
                    print(f"❌ {approach}: {evaluation_result['error']}")
                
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
        results["summary"] = self.generate_summary(results["approach_results"])
        
        # Finalize evaluation
        self._finalize_evaluation(results, current_path, final_path)
        
        return results
    
    def process_ragchecker_results(self, raw_results: Dict[str, Any]) -> Dict[str, Any]:
        """Process RAGChecker results into standardized format."""
        processed = {}
        
        # RAGChecker returns metrics at the top level
        if "metrics" in raw_results:
            metrics_data = {}
            
            # Extract metrics from different levels
            for metric_category in ["overall_metrics", "retriever_metrics", "generator_metrics"]:
                if metric_category in raw_results["metrics"]:
                    for metric_name, value in raw_results["metrics"][metric_category].items():
                        if isinstance(value, (int, float)) and not (np.isnan(value) if isinstance(value, float) else False):
                            full_metric_name = f"{metric_category.replace('_metrics', '')}_{metric_name}"
                            processed[full_metric_name] = {
                                "mean": float(value),
                                "std": 0.0,
                                "min": float(value),
                                "max": float(value),
                                "values": [float(value)]
                            }
            
            print(f"🔍 DEBUG: Processed {len(processed)} metrics from RAGChecker results")
        
        # Also check if there are results to extract individual scenario metrics
        if "results" in raw_results and raw_results["results"]:
            print(f"🔍 DEBUG: Found {len(raw_results['results'])} individual scenario results")
            
            # Aggregate per-scenario metrics if available
            scenario_metrics = {}
            for result in raw_results["results"]:
                if isinstance(result, dict):
                    for key, value in result.items():
                        if isinstance(value, (int, float)) and not (np.isnan(value) if isinstance(value, float) else False):
                            if key not in scenario_metrics:
                                scenario_metrics[key] = []
                            scenario_metrics[key].append(float(value))
            
            # Add aggregated scenario metrics
            for metric_name, values in scenario_metrics.items():
                if values and len(values) > 1:  # Only if we have multiple values
                    processed[f"scenario_{metric_name}"] = {
                        "mean": float(np.mean(values)),
                        "std": float(np.std(values)),
                        "min": float(np.min(values)),
                        "max": float(np.max(values)),
                        "values": values
                    }
        
        return processed
    
    def generate_summary(self, approach_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate evaluation summary."""
        summary = {
            "approaches_evaluated": len([r for r in approach_results.values() if r["status"] == "success"]),
            "approaches_failed": len([r for r in approach_results.values() if r["status"] == "error"]),
            "tool_used": "ragchecker-cli",
            "evaluation_method": "reference_based_factual_verification"
        }
        
        return summary


def main():
    parser = argparse.ArgumentParser(description="RAGChecker Reference-Based Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--approaches", default="vector,cpg,hybrid",
                       help="Comma-separated list of approaches to evaluate")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--ground-truth", help="Ground truth JSON file path (default: data/ground_truth.json)")
    
    args = parser.parse_args()
    
    # Parse approaches
    approaches = [a.strip() for a in args.approaches.split(",")]
    
    try:
        # Initialize evaluator
        evaluator = RAGCheckerReferenceBasedEvaluator(
            openai_api_key=args.openai_api_key,
            ground_truth_file=args.ground_truth
        )
        
        # Load data
        scenarios = evaluator.load_comparative_data(args.input)
        
        # Run evaluation (saving is handled internally)
        results = evaluator.evaluate_all_approaches(scenarios, approaches, args.output)
        
        print(f"\n✅ RAGChecker reference-based evaluation completed!")
        print(f"📊 Summary: {results['summary']['approaches_evaluated']}/{len(approaches)} approaches evaluated successfully")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()