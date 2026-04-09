#!/usr/bin/env python3
"""
TruLens Reference-Based Evaluation Script

This script evaluates RAG system performance using TruLens reference-based metrics
that compare responses against ground truth data using various similarity measures.
"""

import os
# Force CPU usage to avoid CUDA tensor issues with bert-score
os.environ['CUDA_VISIBLE_DEVICES'] = ''
os.environ['BERT_SCORE_DEVICE'] = 'cpu'
os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'max_split_size_mb:128'

import json
import re
import argparse
from typing import Dict, List, Any, Optional
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
import pandas as pd

# Import and configure torch early to force CPU usage
import torch
torch.set_default_device('cpu')
torch.set_num_threads(1)

# TruLens 2.x imports
from trulens.providers.openai import OpenAI as TruOpenAI
from trulens.feedback import GroundTruthAgreement
from trulens.core import TruSession


def _is_rate_limit_error(e: Exception) -> bool:
    return (
        type(e).__name__ == "RateLimitError"
        or "429" in str(e)
        or "rate limit" in str(e).lower()
        or "rate_limit" in str(e).lower()
    )


class FallbackOpenAI(TruOpenAI):
    """TruOpenAI subclass that falls back to Claude CLI on OpenAI rate limit errors.

    Overriding _create_chat_completion is the right place: every LLM-backed
    TruLens feedback method (agreement_measure, etc.) routes through it, so
    all of them automatically get the fallback with no extra logic needed at
    the evaluation layer.
    """

    def _create_chat_completion(self, prompt=None, messages=None, **kwargs):
        try:
            return super()._create_chat_completion(
                prompt=prompt, messages=messages, **kwargs
            )
        except Exception as e:
            if _is_rate_limit_error(e):
                return self._claude_fallback(prompt=prompt, messages=messages)
            raise

    def _claude_fallback(self, prompt=None, messages=None) -> str:
        """Forward the exact same prompt/messages to Claude CLI via stdin.

        Returns only the last valid 0-10 rating found in Claude's response so
        that TruLens's re_0_10_rating parser receives a clean single number
        instead of the full reasoning text (which contains many incidental
        numbers that trigger 'Multiple valid rating values found' warnings).
        """
        import subprocess

        if messages is not None:
            parts = [m.get("content", "") for m in messages if m.get("content")]
            full_prompt = "\n\n".join(parts)
        elif prompt is not None:
            full_prompt = prompt
        else:
            return ""

        try:
            result = subprocess.run(
                ["claude", "--print"],
                input=full_prompt,
                capture_output=True,
                text=True,
                timeout=120,
            )
            raw = result.stdout.strip() if result.returncode == 0 else ""
        except Exception:
            raw = ""

        if not raw:
            return ""

        # Extract the last 0-10 rating from Claude's response.
        # Claude reasons first and places the final score last, so the last
        # match is the considered score.  Returning only the number prevents
        # TruLens from finding multiple candidate ratings in the reasoning text.
        matches = re.findall(r'\b(10|[0-9])\b', raw)
        return matches[-1] if matches else raw


class TruLensReferenceBasedEvaluator:
    """TruLens reference-based evaluation using ground truth comparison metrics."""
    
    def __init__(self, openai_api_key: Optional[str] = None, ground_truth_file: Optional[str] = None, max_workers: int = 3):
        """Initialize the TruLens evaluator with parallel processing and resume support."""
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass --openai-api-key")
        
        # Initialize TruLens provider with Claude fallback on rate limit
        self.provider = FallbackOpenAI(api_key=self.openai_api_key)
        
        # Initialize TruSession for database persistence and resume support
        self.tru = TruSession()
        self.max_workers = max_workers
        
        # Ensure database schema is up to date
        try:
            self.tru.migrate_database()
            print("✅ Database schema updated successfully")
        except Exception as e:
            print(f"⚠️  Database migration warning: {e}")
            print("🔄 Continuing with existing schema...")
        
        # Load ground truth data
        self.ground_truth_data = {}
        if ground_truth_file:
            self.load_ground_truth_data(ground_truth_file)

        # Pre-load bert-score model to avoid threading issues
        print("📥 Pre-loading BERTScore model...")
        try:
            from bert_score import BERTScorer
            self.bert_scorer = BERTScorer(
                lang='en',  # Uses default roberta-large model (same as TruLens)
                device='cpu',
                rescale_with_baseline=False  # Changed from TruLens: no rescaling for 0-1 range
            )
            print("✅ BERTScore model loaded successfully (roberta-large)")
        except Exception as e:
            print(f"⚠️  Failed to pre-load BERTScore model: {e}")
            self.bert_scorer = None
    
    def load_ground_truth_data(self, ground_truth_file: str):
        """Load ground truth data from separate file."""
        print(f"📂 Loading ground truth from: {ground_truth_file}")
        
        with open(ground_truth_file, 'r') as f:
            gt_data = json.load(f)
        
        # Create a mapping from query_id to ground truth response
        for gt_item in gt_data:
            query_id = gt_item.get("query_id", "")
            gt_response = gt_item.get("ground_truth_response", "")
            if query_id and gt_response:
                self.ground_truth_data[query_id] = gt_response
        
        print(f"📊 Loaded {len(self.ground_truth_data)} ground truth responses")
    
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
        """Extract context strings from raw results JSON."""
        try:
            if not raw_results_json or raw_results_json == "[]":
                return []
            
            raw_results = json.loads(raw_results_json)
            contexts = []
            
            for result in raw_results:
                if isinstance(result, dict):
                    content = (result.get("content") or 
                              result.get("text") or 
                              result.get("chunk_content") or
                              str(result))
                    if content and isinstance(content, str):
                        contexts.append(content)
            
            return contexts
            
        except json.JSONDecodeError:
            print(f"⚠️  Failed to parse raw results JSON")
            return []
    
    def create_ground_truth_collection(self, scenarios: List[Dict[str, Any]], approach: str) -> GroundTruthAgreement:
        """Create a GroundTruthAgreement collection for the given approach."""
        
        golden_set = []
        
        for scenario in scenarios:
            query = scenario.get("user_query", "")
            query_id = scenario.get("query_id", "")
            
            # Get ground truth from loaded ground truth data
            ground_truth = self.ground_truth_data.get(query_id, "")
            
            if query and ground_truth:
                golden_set.append({
                    "query": query,
                    "query_id": query_id,
                    "expected_response": ground_truth
                })
        
        print(f"📋 Created ground truth collection with {len(golden_set)} examples")
        
        return GroundTruthAgreement(golden_set, provider=self.provider)
    
    def evaluate_single_scenario(self, scenario: Dict[str, Any], approach: str, ground_truth_collection: GroundTruthAgreement) -> Dict[str, Any]:
        """Evaluate a single scenario using TruLens reference-based metrics."""
        
        query = scenario.get("user_query", "")
        query_id = scenario.get("query_id", "")
        ground_truth = self.ground_truth_data.get(query_id, "")
        
        response_key = f"{approach}_ai_response"
        raw_results_key = f"{approach}_raw_results_json"
        
        ai_response = scenario.get(response_key, "")
        raw_results_json = scenario.get(raw_results_key, "[]")
        
        if not ai_response or not query or not ground_truth:
            return {"error": f"Missing data for {query_id}"}
        
        # Extract contexts
        contexts = self.extract_contexts_from_raw_results(raw_results_json)
        context_text = " ".join(contexts) if contexts else ""
        
        print(f"🔍 Evaluating {query_id}: response={len(ai_response)} chars, ground_truth={len(ground_truth)} chars")
        
        # Evaluate reference-based metrics
        metrics = {}
        
        try:
            # 1. Agreement Measure - LLM-based similarity to ground truth
            # FallbackOpenAI handles rate limit errors transparently in _create_chat_completion
            agreement_result = ground_truth_collection.agreement_measure(
                prompt=query,
                response=ai_response
            )
            agreement_score = agreement_result[0] if isinstance(agreement_result, tuple) else agreement_result
            metrics["agreement_measure"] = {
                "score": float(agreement_score),
                "description": "LLM-based similarity to ground truth"
            }
            
            # 2. BERT Score - Semantic similarity using BERT embeddings
            try:
                if self.bert_scorer is not None:
                    # Use pre-loaded scorer to avoid threading issues
                    P, R, F1 = self.bert_scorer.score([ai_response], [ground_truth])

                    metrics["bert_score_precision"] = {
                        "score": float(P.item()),
                        "description": "BERTScore Precision - correctness of generated content"
                    }
                    metrics["bert_score_recall"] = {
                        "score": float(R.item()),
                        "description": "BERTScore Recall - coverage of ground truth content"
                    }
                    metrics["bert_score_f1"] = {
                        "score": float(F1.item()),
                        "description": "BERTScore F1 - harmonic mean of precision and recall"
                    }
                else:
                    raise Exception("BERTScorer not initialized")
            except Exception as e:
                print(f"⚠️  BERT Score failed for {query_id}: {e}")
                metrics["bert_score_precision"] = {"score": 0.0, "error": str(e)}
                metrics["bert_score_recall"] = {"score": 0.0, "error": str(e)}
                metrics["bert_score_f1"] = {"score": 0.0, "error": str(e)}
            
            # 3. BLEU Score - Token overlap similarity
            try:
                bleu_result = ground_truth_collection.bleu(
                    prompt=query,
                    response=ai_response
                )
                # Handle both single score and tuple formats
                bleu_score = bleu_result[0] if isinstance(bleu_result, tuple) else bleu_result
                metrics["bleu"] = {
                    "score": float(bleu_score),
                    "description": "Token overlap similarity (BLEU)"
                }
            except Exception as e:
                print(f"⚠️  BLEU Score failed for {query_id}: {e}")
                metrics["bleu"] = {
                    "score": 0.0,
                    "error": str(e)
                }
            
            # 4. ROUGE Score - Text overlap similarity (get all variants)
            try:
                import evaluate
                rouge = evaluate.load("rouge")
                rouge_result = rouge.compute(predictions=[ai_response], references=[ground_truth])

                # Return all ROUGE variants instead of just rouge1
                metrics["rouge1"] = {
                    "score": float(rouge_result["rouge1"]),
                    "description": "ROUGE-1 (unigram overlap F1)"
                }
                metrics["rouge2"] = {
                    "score": float(rouge_result["rouge2"]),
                    "description": "ROUGE-2 (bigram overlap F1)"
                }
                metrics["rougeL"] = {
                    "score": float(rouge_result["rougeL"]),
                    "description": "ROUGE-L (longest common subsequence F1)"
                }
            except Exception as e:
                print(f"⚠️  ROUGE Score failed for {query_id}: {e}")
                metrics["rouge1"] = {"score": 0.0, "error": str(e)}
                metrics["rouge2"] = {"score": 0.0, "error": str(e)}
                metrics["rougeL"] = {"score": 0.0, "error": str(e)}
        
            return {
                "query_id": query_id,
                "query": query,
                "response": ai_response,
                "ground_truth": ground_truth,
                "context_count": len(contexts),
                "metrics": metrics,
                "status": "success"
            }
            
        except Exception as e:
            print(f"❌ Error evaluating {query_id}: {e}")
            import traceback
            traceback.print_exc()
            return {
                "query_id": query_id,
                "error": str(e),
                "status": "error"
            }
    
    def get_completed_scenarios(self, approach: str) -> set:
        """Get set of already completed scenario IDs for this approach from TruLens database."""
        try:
            # Query existing records from TruSession database
            df, feedback_columns = self.tru.get_records_and_feedback(app_name=f"trulens-ref-{approach}")
            
            if not df.empty and 'query_id' in df.columns:
                completed_ids = set(df['query_id'].dropna().astype(str))
                print(f"🔄 Resume: Found {len(completed_ids)} completed scenarios for {approach}")
                return completed_ids
            else:
                print(f"🆕 Starting fresh evaluation for {approach}")
                return set()
        except Exception as e:
            print(f"⚠️  Could not check existing records: {e}")
            return set()
    
    def _get_aggregated_results_from_db(self, approach: str, total_scenarios: int) -> Dict[str, Any]:
        """Get aggregated results from TruSession database for completed approach."""
        try:
            df, feedback_columns = self.tru.get_records_and_feedback(app_name=f"trulens-ref-{approach}")
            
            if df.empty:
                return {
                    "status": "error",
                    "message": "No existing results found in database"
                }
            
            # Simple aggregation - in practice, TruSession would handle this
            return {
                "status": "success",
                "approach": approach,
                "total_evaluations": len(df),
                "resumed_from_database": True,
                "message": f"Resumed {len(df)} completed scenarios from database"
            }
            
        except Exception as e:
            return {
                "status": "error", 
                "message": f"Could not retrieve aggregated results: {e}"
            }
    
    def evaluate_scenario_worker(self, scenario_data: tuple) -> Dict[str, Any]:
        """Worker function for parallel scenario evaluation."""
        scenario, approach, ground_truth_collection, scenario_index, total_scenarios = scenario_data
        print(f"🔍 Processing scenario {scenario_index+1}/{total_scenarios} ({scenario['query_id']})")
        return self.evaluate_single_scenario(scenario, approach, ground_truth_collection)
    
    def evaluate_approach(self, scenarios: List[Dict[str, Any]], approach: str) -> Dict[str, Any]:
        """Evaluate a single approach using TruLens reference-based metrics with resume and parallel processing."""
        
        print(f"📊 Evaluating {approach} approach...")
        
        # Check for completed scenarios (resume functionality)
        completed_ids = self.get_completed_scenarios(approach)
        
        # Filter out already completed scenarios
        scenarios_to_process = []
        for scenario in scenarios:
            query_id = scenario.get('query_id', '')
            if query_id not in completed_ids:
                scenarios_to_process.append(scenario)
        
        if completed_ids:
            print(f"🔄 Resume: Skipping {len(completed_ids)} completed scenarios")
            print(f"🔄 Resume: Processing {len(scenarios_to_process)} remaining scenarios")
        
        if not scenarios_to_process:
            print(f"✅ All scenarios already completed for {approach}")
            # Still need to return aggregated results from database
            return self._get_aggregated_results_from_db(approach, len(scenarios))
        
        # Create ground truth collection for this approach
        ground_truth_collection = self.create_ground_truth_collection(scenarios, approach)
        
        results = []
        metrics_aggregated = {}
        
        # Prepare data for parallel processing
        scenario_data = [(scenario, approach, ground_truth_collection, i, len(scenarios_to_process)) 
                        for i, scenario in enumerate(scenarios_to_process)]
        
        # Use ThreadPoolExecutor for parallel processing with timeout handling
        print(f"🚀 Processing {len(scenarios_to_process)} scenarios with {self.max_workers} parallel workers")
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all tasks
            future_to_scenario = {
                executor.submit(self.evaluate_scenario_worker, data): data[0] 
                for data in scenario_data
            }
            
            # Process completed tasks as they finish with timeout
            completed_count = 0
            total_tasks = len(future_to_scenario)
            
            try:
                for future in as_completed(future_to_scenario, timeout=36000):  # 30 minute timeout total
                    scenario = future_to_scenario[future]
                    completed_count += 1
                    
                    try:
                        result = future.result(timeout=180)  # 3 minute timeout per scenario
                        results.append(result)
                        print(f"✅ Completed scenario {completed_count}/{total_tasks}: {scenario.get('query_id', 'unknown')}")
                        
                        # Aggregate metrics
                        if result.get("status") == "success" and "metrics" in result:
                            for metric_name, metric_data in result["metrics"].items():
                                if "score" in metric_data:
                                    if metric_name not in metrics_aggregated:
                                        metrics_aggregated[metric_name] = []
                                    metrics_aggregated[metric_name].append(metric_data["score"])
                                    
                    except TimeoutError:
                        print(f"⏰ Timeout processing scenario {scenario.get('query_id', 'unknown')} - skipping")
                        results.append({
                            "query_id": scenario.get('query_id', 'unknown'),
                            "status": "error",
                            "error": "Evaluation timeout (3 minutes)"
                        })
                    except Exception as e:
                        print(f"❌ Error processing scenario {scenario.get('query_id', 'unknown')}: {e}")
                        results.append({
                            "query_id": scenario.get('query_id', 'unknown'),
                            "status": "error",
                            "error": str(e)
                        })
                        
            except TimeoutError:
                print(f"⏰ Overall timeout reached (30 minutes) - processed {completed_count}/{total_tasks} scenarios")
                # Cancel remaining futures
                for future in future_to_scenario:
                    if not future.done():
                        future.cancel()
                        remaining_scenario = future_to_scenario[future]
                        results.append({
                            "query_id": remaining_scenario.get('query_id', 'unknown'),
                            "status": "error", 
                            "error": "Cancelled due to overall timeout"
                        })
            
            print(f"🏁 Completed {completed_count}/{total_tasks} scenarios for {approach}")
        
        # Calculate statistics
        final_metrics = {}
        for metric_name, scores in metrics_aggregated.items():
            if scores:
                final_metrics[metric_name] = {
                    "mean": sum(scores) / len(scores),
                    "std": (sum((x - sum(scores)/len(scores))**2 for x in scores) / len(scores))**0.5,
                    "min": min(scores),
                    "max": max(scores),
                    "values": scores
                }
        
        successful_evaluations = len([r for r in results if r.get("status") == "success"])
        
        return {
            "status": "success" if successful_evaluations > 0 else "error",
            "dataset_size": len(scenarios),
            "successful_evaluations": successful_evaluations,
            "metrics": final_metrics,
            "raw_evaluation": results
        }
    
    def _setup_resume_logic(self, output_path: str = None) -> tuple[str, str, Dict[str, Any], Dict[str, Any]]:
        """Setup resume logic with _current.json pattern."""
        if not output_path:
            # Generate default path with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/trulens/reference_based_{timestamp}.json"
        
        # Determine paths
        if output_path.endswith('.json'):
            base_path = output_path[:-5]  # Remove .json
            current_path = f"{base_path}_current.json"
            final_path = output_path
        else:
            current_path = f"{output_path}_current.json"
            final_path = f"{output_path}.json"
        
        # Search for ANY existing reference-based _current.json files (regardless of timestamp)
        existing_results = {}
        existing_timing = {}
        found_existing_file = None
        
        # Look in the results directory for any reference-based current files
        results_dir = os.path.dirname(output_path) if output_path else "results/trulens"
        if os.path.exists(results_dir):
            import glob
            search_pattern = os.path.join(results_dir, "reference_based_*_current.json")
            existing_files = glob.glob(search_pattern)
            
            if existing_files:
                # Use the most recent file
                found_existing_file = max(existing_files, key=os.path.getmtime)
                print(f"🔄 Resume: Found existing evaluation file: {os.path.basename(found_existing_file)}")
                
                try:
                    with open(found_existing_file, 'r') as f:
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
                            
                            # Move the old file to the new naming scheme for consistency
                            if found_existing_file != current_path:
                                print(f"🔄 Resume: Moving to current session: {os.path.basename(current_path)}")
                                import shutil
                                shutil.move(found_existing_file, current_path)
                        else:
                            print("🔄 Resume: Found partial results, continuing evaluation")
                            # Move the old file to the new naming scheme
                            if found_existing_file != current_path:
                                import shutil  
                                shutil.move(found_existing_file, current_path)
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
    
    def evaluate_all_approaches(self, scenarios: List[Dict[str, Any]], metrics: List[str], output_path: str = None) -> Dict[str, Any]:
        """Evaluate all approaches using TruLens reference-based metrics with robust resume functionality."""
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        approaches = ["vector", "cpg", "hybrid"]
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_based",
                "framework": "trulens",
                "tool_version": "TruLens Python API",
                "metrics_evaluated": [
                    "agreement_measure", "bert_score", "bleu", "rouge"
                ],
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {
                "approaches_evaluated": 0,
                "approaches_failed": 0,
                "tool_used": "trulens-eval",
                "evaluation_method": "reference_based_ground_truth_comparison"
            }
        }
        
        for approach in approaches:
            # Skip if approach already completed (automatic resume)
            if approach in existing_results and existing_results[approach].get("status") == "success":
                print(f"⏭️  Skipping {approach} approach (already completed)")
                results["summary"]["approaches_evaluated"] += 1
                continue
                
            print(f"\n📊 Evaluating {approach} approach...")
            approach_start_time = __import__('time').time()
            
            result = self.evaluate_approach(scenarios, approach)
            
            # Calculate approach timing
            approach_duration_minutes = (__import__('time').time() - approach_start_time) / 60.0
            timing_info[approach] = timing_info.get(approach, 0) + approach_duration_minutes
            results["timing_info"] = timing_info  # Update results
            
            results["approach_results"][approach] = result
            
            if result.get("status") == "success":
                results["summary"]["approaches_evaluated"] += 1
                print(f"✅ {approach}: Evaluation completed in {approach_duration_minutes:.2f} minutes")
                print(f"   📈 Successful evaluations: {result.get('successful_evaluations', 0)}/{result.get('dataset_size', 0)}")
                
                # Print metrics summary  
                if "metrics" in result:
                    for metric_name, metric_data in result["metrics"].items():
                        mean_val = metric_data.get("mean", 0)
                        print(f"   📊 {metric_name}: {mean_val:.3f}")
            else:
                results["summary"]["approaches_failed"] += 1
                print(f"❌ {approach}: Evaluation failed")
            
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
        
        # Finalize evaluation
        self._finalize_evaluation(results, current_path, final_path)
        
        return results
    
def main():
    parser = argparse.ArgumentParser(description="TruLens Reference-Based Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="agreement_measure,bert_score,bleu,rouge",
                       help="Comma-separated list of TruLens reference-based metrics")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    parser.add_argument("--ground-truth", required=True, help="Ground truth JSON file with expected responses")
    
    args = parser.parse_args()
    
    # Parse metrics (for future extensibility)
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        evaluator = TruLensReferenceBasedEvaluator(
            openai_api_key=args.openai_api_key,
            ground_truth_file=args.ground_truth
        )
        scenarios = evaluator.load_comparative_data(args.input)
        
        print("🚀 Starting TruLens reference-based evaluation...")
        print(f"📋 Using ground truth comparison metrics")
        
        # Run evaluation (saving is handled internally)
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        print(f"\n✅ TruLens reference-based evaluation completed!")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()