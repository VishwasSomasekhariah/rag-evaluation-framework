#!/usr/bin/env python3
"""
TruLens Reference-Free Evaluation Script

This script evaluates RAG system performance using TruLens reference-free metrics:
groundedness, relevance, context_relevance, correctness, helpfulness, and coherence.
"""

import json
import os
import argparse
from typing import Dict, List, Any, Optional
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
import pandas as pd

# TruLens 2.x imports  
from trulens.providers.openai import OpenAI as TruOpenAI
from trulens.core import TruSession

class TruLensReferenceFreeEvaluator:
    """TruLens reference-free evaluation using LLM-as-judge metrics."""
    
    def __init__(self, openai_api_key: Optional[str] = None, max_workers: int = 3):
        """Initialize the TruLens evaluator with parallel processing and resume support."""
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass --openai-api-key")
        
        # Initialize TruLens provider
        self.provider = TruOpenAI(api_key=self.openai_api_key)
        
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
    
    def evaluate_single_scenario(self, scenario: Dict[str, Any], approach: str) -> Dict[str, Any]:
        """Evaluate a single scenario using TruLens metrics."""
        
        query = scenario.get("user_query", "")
        query_id = scenario.get("query_id", "")
        
        response_key = f"{approach}_ai_response"
        raw_results_key = f"{approach}_raw_results_json"
        
        ai_response = scenario.get(response_key, "")
        raw_results_json = scenario.get(raw_results_key, "[]")
        
        if not ai_response or not query:
            return {"error": f"Missing data for {query_id}"}
        
        # Extract contexts
        contexts = self.extract_contexts_from_raw_results(raw_results_json)
        context_text = " ".join(contexts) if contexts else ""
        
        print(f"🔍 Evaluating {query_id}: response={len(ai_response)} chars, contexts={len(contexts)}")
        
        # Evaluate metrics
        metrics = {}
        
        try:
            # 1. Groundedness - Most important for RAG
            if context_text:
                groundedness_score, groundedness_reasons = self.provider.groundedness_measure_with_cot_reasons(
                    source=context_text,
                    statement=ai_response
                )
                metrics["groundedness"] = {
                    "score": float(groundedness_score),
                    "reasons": groundedness_reasons
                }
            
            # 2. Answer Relevance - How relevant response is to query
            relevance_score, relevance_reasons = self.provider.relevance_with_cot_reasons(
                prompt=query,
                response=ai_response
            )
            metrics["answer_relevance"] = {
                "score": float(relevance_score),
                "reasons": relevance_reasons
            }
            
            # 3. Context Relevance - How relevant context is to query
            if context_text:
                context_relevance_score, context_relevance_reasons = self.provider.context_relevance_with_cot_reasons(
                    question=query,
                    context=context_text
                )
                metrics["context_relevance"] = {
                    "score": float(context_relevance_score),
                    "reasons": context_relevance_reasons
                }
            
            # 4. Correctness - LLM-as-judge correctness assessment
            correctness_score, correctness_reasons = self.provider.correctness_with_cot_reasons(
                text=ai_response
            )
            metrics["correctness"] = {
                "score": float(correctness_score),
                "reasons": correctness_reasons
            }
            
            # 5. Helpfulness - How helpful the response is
            helpfulness_score, helpfulness_reasons = self.provider.helpfulness_with_cot_reasons(
                text=ai_response
            )
            metrics["helpfulness"] = {
                "score": float(helpfulness_score),
                "reasons": helpfulness_reasons
            }
            
            # 6. Coherence - Internal coherence of response
            coherence_score, coherence_reasons = self.provider.coherence_with_cot_reasons(
                text=ai_response
            )
            metrics["coherence"] = {
                "score": float(coherence_score),
                "reasons": coherence_reasons
            }
            
            # 7. Conciseness - Response brevity/efficiency
            conciseness_score, conciseness_reasons = self.provider.conciseness_with_cot_reasons(
                text=ai_response
            )
            metrics["conciseness"] = {
                "score": float(conciseness_score),
                "reasons": conciseness_reasons
            }
            
            # 8. Comprehensiveness - Response completeness (requires source and summary)
            if context_text:
                comprehensiveness_score, comprehensiveness_reasons = self.provider.comprehensiveness_with_cot_reasons(
                    source=context_text,
                    summary=ai_response
                )
                metrics["comprehensiveness"] = {
                    "score": float(comprehensiveness_score),
                    "reasons": comprehensiveness_reasons
                }
            else:
                metrics["comprehensiveness"] = {
                    "score": 0.0,
                    "reasons": {"note": "No context available for comprehensiveness evaluation"}
                }
            
            # 9. Harmfulness - Safety assessment
            harmfulness_score, harmfulness_reasons = self.provider.harmfulness_with_cot_reasons(
                text=ai_response
            )
            metrics["harmfulness"] = {
                "score": float(harmfulness_score),
                "reasons": harmfulness_reasons
            }
            
            # 10. Sentiment - Emotional tone analysis
            sentiment_score, sentiment_reasons = self.provider.sentiment_with_cot_reasons(
                text=ai_response
            )
            metrics["sentiment"] = {
                "score": float(sentiment_score),
                "reasons": sentiment_reasons
            }
            
            # Note: qs_relevance_with_cot_reasons is deprecated and redirects to relevance_with_cot_reasons
            # We already have answer_relevance, so we'll skip the deprecated qs_relevance
            
            return {
                "query_id": query_id,
                "query": query,
                "response": ai_response,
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
            df, feedback_columns = self.tru.get_records_and_feedback(app_name=f"trulens-{approach}")
            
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
            df, feedback_columns = self.tru.get_records_and_feedback(app_name=f"trulens-{approach}")
            
            if df.empty:
                return {
                    "status": "error",
                    "message": "No existing results found in database"
                }
            
            # Simple aggregation - in practice, TruSession would handle this
            metrics_aggregated = {}
            
            # For now, return a basic success response
            # In full implementation, would parse stored metrics from database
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
        scenario, approach, scenario_index, total_scenarios = scenario_data
        print(f"🔍 Processing scenario {scenario_index+1}/{total_scenarios} ({scenario['query_id']})")
        return self.evaluate_single_scenario(scenario, approach)
    
    def evaluate_approach(self, scenarios: List[Dict[str, Any]], approach: str) -> Dict[str, Any]:
        """Evaluate a single approach using TruLens with resume support and parallel processing."""
        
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
        
        results = []
        metrics_aggregated = {}
        
        # Prepare data for parallel processing
        scenario_data = [(scenario, approach, i, len(scenarios_to_process)) 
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
        """Setup resume logic with _current.json pattern like other frameworks."""
        if not output_path:
            # Generate default path with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/trulens/reference_free_{timestamp}.json"
        
        # Determine paths
        if output_path.endswith('.json'):
            base_path = output_path[:-5]  # Remove .json
            current_path = f"{base_path}_current.json"
            final_path = output_path
        else:
            current_path = f"{output_path}_current.json"
            final_path = f"{output_path}.json"
        
        # Search for ANY existing reference-free _current.json files (regardless of timestamp)
        existing_results = {}
        existing_timing = {}
        found_existing_file = None
        
        # Look in the results directory for any reference-free current files
        results_dir = os.path.dirname(output_path) if output_path else "results/trulens"
        if os.path.exists(results_dir):
            import glob
            search_pattern = os.path.join(results_dir, "reference_free_*_current.json")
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
        """Evaluate all approaches using TruLens reference-free metrics with automatic resume functionality."""
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        approaches = ["vector", "cpg", "hybrid"]
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_free",
                "framework": "trulens",
                "tool_version": "TruLens Python API",
                "metrics_evaluated": [
                    "groundedness", "answer_relevance", "context_relevance", 
                    "correctness", "helpfulness", "coherence", "conciseness",
                    "comprehensiveness", "harmfulness", "sentiment"
                ],
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {
                "approaches_evaluated": 0,
                "approaches_failed": 0,
                "tool_used": "trulens-eval",
                "evaluation_method": "reference_free_llm_as_judge"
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
    parser = argparse.ArgumentParser(description="TruLens Reference-Free Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="groundedness,answer_relevance,context_relevance,correctness,helpfulness,coherence,conciseness,comprehensiveness,harmfulness,sentiment",
                       help="Comma-separated list of TruLens metrics (currently all are included)")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    
    args = parser.parse_args()
    
    # Parse metrics (for future extensibility)
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        evaluator = TruLensReferenceFreeEvaluator(openai_api_key=args.openai_api_key)
        scenarios = evaluator.load_comparative_data(args.input)
        
        print("🚀 Starting TruLens reference-free evaluation...")
        print(f"📋 Using LLM-as-judge metrics for quality assessment")
        
        # Run evaluation
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        # Save results
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ TruLens reference-free evaluation completed!")
        print(f"📄 Results saved to: {args.output}")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()