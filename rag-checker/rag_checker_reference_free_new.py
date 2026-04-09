#!/usr/bin/env python3
"""
RAGChecker Reference-Free Evaluation Script

This script evaluates RAG system performance using RAGChecker metrics that do NOT require
ground truth, focusing on faithfulness, hallucination detection, and self-knowledge.
"""

import json
import os
import argparse
from typing import Dict, List, Any, Optional
from ragchecker.evaluator import RAGChecker
from ragchecker.container import RAGResults
import sys

class RAGCheckerReferenceFreeEvaluator:
    """RAGChecker reference-free evaluation using actual RAGChecker library."""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize the RAGChecker evaluator."""
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass --openai-api-key")
    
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
    
    def convert_to_ragchecker_format(self, scenarios: List[Dict[str, Any]], approach: str) -> Dict[str, Any]:
        """Convert data to RAGChecker format without ground truth."""
        print(f"🔄 Converting {approach} dataset...")
        
        ragchecker_input = {"results": []}
        
        for i, scenario in enumerate(scenarios):
            query = scenario.get("user_query", "")
            query_id = scenario.get("query_id", "")
            
            if not query or not query_id:
                print(f"🔍 DEBUG: Skipping scenario {i+1} - missing query or query_id")
                continue
            
            # Get response and contexts for this approach
            response_key = f"{approach}_ai_response"
            raw_results_key = f"{approach}_raw_results_json"
            
            ai_response = scenario.get(response_key, "")
            raw_results_json = scenario.get(raw_results_key, "[]")
            
            if not ai_response:
                print(f"🔍 DEBUG: Skipping scenario {i+1} - no AI response for {approach}")
                continue
            
            # Extract contexts
            contexts = self.extract_contexts_from_raw_results(raw_results_json)
            
            print(f"🔍 DEBUG: Scenario {i+1} ({query_id}): response={len(ai_response)} chars, contexts={len(contexts)}")
            
            # Convert contexts to RAGChecker format
            retrieved_context = []
            for j, context_text in enumerate(contexts):
                retrieved_context.append({
                    "doc_id": f"doc_{j}",
                    "text": context_text
                })
            
            # For reference-free metrics, use retrieved context as "ground truth"
            # This allows faithfulness to check if response is consistent with what was retrieved
            context_text = " ".join([ctx["text"] for ctx in retrieved_context])
            
            ragchecker_entry = {
                "query_id": f"{approach}_scenario_{i}",
                "query": query,
                "response": ai_response,
                "gt_answer": context_text,  # Use retrieved context as reference for faithfulness
                "retrieved_context": retrieved_context
            }
            
            ragchecker_input["results"].append(ragchecker_entry)
        
        print(f"✅ {approach}: {len(ragchecker_input['results'])} scenarios converted")
        return ragchecker_input
    
    def run_ragchecker_evaluation(self, ragchecker_input: Dict[str, Any], approach: str, metrics: List[str]) -> Dict[str, Any]:
        """Run RAGChecker evaluation for reference-free metrics."""
        print(f"🔧 Running RAGChecker evaluation for {approach}...")
        
        # Initialize RAGChecker
        evaluator = RAGChecker(
            extractor_name="gpt-4o",
            checker_name="gpt-4o", 
            batch_size_extractor=10,        # Process 10 responses at once (10x speedup)
            batch_size_checker=20,         # Verify 20 claims at once (20x speedup)
            openai_api_key=self.openai_api_key,
            extractor_max_new_tokens=500
        )
        
        # Convert to RAGResults format
        rag_results = RAGResults.from_json(json.dumps(ragchecker_input))
        
        # Filter metrics to only include reference-free ones
        reference_free_metrics = []
        for metric in metrics:
            if metric in ["faithfulness", "hallucination", "self_knowledge"]:
                reference_free_metrics.append(metric)
            else:
                print(f"⚠️  Skipping {metric} - not a reference-free metric")
        
        if not reference_free_metrics:
            raise ValueError("No valid reference-free metrics specified")
        
        print(f"🔍 Using reference-free metrics: {reference_free_metrics}")
        
        # Run evaluation
        evaluator.evaluate(rag_results, metrics=reference_free_metrics)
        
        print(f"✅ RAGChecker evaluation completed for {approach}")
        
        # Convert results to our expected format
        results = {
            "status": "success",
            "dataset_size": len(ragchecker_input["results"]),
            "metrics": {},
            "raw_evaluation": {}
        }
        
        # Extract metrics
        if hasattr(rag_results, 'metrics'):
            for metric_group, group_metrics in rag_results.metrics.items():
                if isinstance(group_metrics, dict):
                    for metric_name, metric_value in group_metrics.items():
                        if metric_name in reference_free_metrics:
                            results["metrics"][metric_name] = {
                                "mean": float(metric_value),
                                "std": 0.0,  # RAGChecker provides aggregated values
                                "min": float(metric_value),
                                "max": float(metric_value),
                                "values": [float(metric_value)] * len(ragchecker_input["results"])
                            }
        
        return results
    
    def evaluate_approach(self, scenarios: List[Dict[str, Any]], approach: str, metrics: List[str]) -> Dict[str, Any]:
        """Evaluate a single approach."""
        try:
            print(f"📊 Evaluating {approach} approach...")
            
            # Convert to RAGChecker format
            ragchecker_input = self.convert_to_ragchecker_format(scenarios, approach)
            
            if not ragchecker_input["results"]:
                return {
                    "status": "error",
                    "error": f"No valid scenarios found for {approach}"
                }
            
            # Run evaluation
            return self.run_ragchecker_evaluation(ragchecker_input, approach, metrics)
            
        except Exception as e:
            return {
                "status": "error", 
                "error": str(e)
            }
    
    def _setup_resume_logic(self, output_path: str = None) -> tuple[str, str, Dict[str, Any]]:
        """Setup resume logic with _current.json pattern - looks for existing reference_free files only."""
        import glob
        
        if not output_path:
            # Generate default path with timestamp
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/rag-checker/reference_free_{timestamp}.json"
        
        # Determine final output path
        if output_path.endswith('.json'):
            final_path = output_path
        else:
            final_path = f"{output_path}.json"
        
        # Look for existing reference_free*_current.json files in the results directory
        results_dir = os.path.dirname(final_path)
        if not results_dir:
            results_dir = "."
            
        existing_current_files = glob.glob(os.path.join(results_dir, "reference_free*_current.json"))
        
        existing_results = {}
        existing_timing = {}
        current_path = None
        
        if existing_current_files:
            # Use the most recent existing current file
            current_path = max(existing_current_files, key=os.path.getmtime)
            print(f"🔄 Resume: Found existing reference-free evaluation: {os.path.basename(current_path)}")
            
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
                current_path = None
        
        # If no existing current file found, create new current path based on final path
        if not current_path:
            if final_path.endswith('.json'):
                base_path = final_path[:-5]  # Remove .json
                current_path = f"{base_path}_current.json"
            else:
                current_path = f"{final_path}_current.json"
            print(f"🆕 Starting new reference-free evaluation")
        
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
        """Evaluate all approaches using reference-free RAGChecker metrics with robust resume functionality."""
        
        # Determine current and final output paths  
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        approaches = ["vector", "cpg", "hybrid"]
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        results = {
            "metadata": {
                "timestamp": __import__('datetime').datetime.now().isoformat(),
                "evaluation_type": "reference_free",
                "framework": "rag_checker",
                "tool_version": "Python API",
                "metrics_evaluated": metrics,
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {
                "approaches_evaluated": 0,
                "approaches_failed": 0,
                "tool_used": "ragchecker-python-api",
                "evaluation_method": "reference_free_faithfulness_analysis"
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
            
            result = self.evaluate_approach(scenarios, approach, metrics)
            
            # Calculate approach timing
            approach_duration_minutes = (__import__('time').time() - approach_start_time) / 60.0
            timing_info[approach] = timing_info.get(approach, 0) + approach_duration_minutes
            results["timing_info"] = timing_info  # Update results
            
            results["approach_results"][approach] = result
            
            if result.get("status") == "success":
                results["summary"]["approaches_evaluated"] += 1
                print(f"✅ {approach}: Evaluation completed in {approach_duration_minutes:.2f} minutes")
                
                # Print metrics summary
                if "metrics" in result:
                    for metric_name, metric_data in result["metrics"].items():
                        mean_val = metric_data.get("mean", 0)
                        print(f"   📈 {metric_name}: {mean_val:.3f}")
            else:
                results["summary"]["approaches_failed"] += 1
                print(f"❌ {approach}: {result.get('error', 'Unknown error')}")
            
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
    parser = argparse.ArgumentParser(description="RAGChecker Reference-Free Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="faithfulness,hallucination,self_knowledge",
                       help="Comma-separated list of RAGChecker reference-free metrics")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    
    args = parser.parse_args()
    
    # Parse metrics
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        evaluator = RAGCheckerReferenceFreeEvaluator(openai_api_key=args.openai_api_key)
        scenarios = evaluator.load_comparative_data(args.input)
        
        print("🚀 Starting RAGChecker reference-free evaluation...")
        print(f"📋 Metrics: {', '.join(metrics)}")
        
        # Run evaluation (saving is handled internally)
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        print(f"\n✅ RAGChecker reference-free evaluation completed!")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()