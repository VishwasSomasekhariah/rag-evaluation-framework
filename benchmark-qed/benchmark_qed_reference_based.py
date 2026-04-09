#!/usr/bin/env python3
"""
BenchmarkQED Reference-Based Evaluation Script

This script evaluates RAG system performance using the actual BenchmarkQED CLI tool
for reference-based evaluation. It converts comparative analysis data to BenchmarkQED format
and calls the real benchmark-qed CLI.

Uses:
- benchmark-qed autoe reference-scores for reference-based evaluation
- Requires proper configuration and data formatting
"""

import json
import argparse
import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

class BenchmarkQEDReferenceBasedEvaluator:
    """BenchmarkQED reference-based evaluation using expert ground truth responses."""

    def __init__(self, openai_api_key: Optional[str] = None, ground_truth_file: Optional[str] = None):
        """Initialize the BenchmarkQED evaluator."""
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY", "")
        if not self.openai_api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY environment variable.")
        
        # Check if benchmark-qed CLI is available
        import shutil
        if not shutil.which("benchmark-qed"):
            raise RuntimeError("benchmark-qed CLI not found. Install with: uv tool install benchmark-qed")
        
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
        """Get ground truth response for a specific query ID."""
        if query_id in self.ground_truth_data:
            return self.ground_truth_data[query_id].get("ground_truth_response")
        return None
    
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
    
    def convert_to_benchmark_qed_format(self, scenarios: List[Dict[str, Any]], 
                                      approaches: List[str] = None) -> Dict[str, Dict[str, Any]]:
        """Convert comparative analysis data to BenchmarkQED format."""
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        benchmark_datasets = {}
        
        for approach in approaches:
            print(f"🔄 Converting {approach} dataset...")
            
            reference_data = []
            generated_data = []
            
            for scenario in scenarios:
                query = scenario.get("user_query", "")
                query_id = scenario.get("query_id", "")
                if not query or not query_id:
                    continue
                
                # Get response for this approach
                response_key = f"{approach}_ai_response"
                ai_response = scenario.get(response_key, "")
                
                if not ai_response:
                    continue
                
                # Get ground truth response for this query
                ground_truth_response = self.get_ground_truth_response(query_id)
                if not ground_truth_response:
                    print(f"⚠️  No ground truth found for {query_id}, skipping...")
                    continue
                
                reference_item = {
                    "question_id": query_id,
                    "question_text": query,  # Changed from "question" to "question_text"
                    "answer": ground_truth_response  # Now using expert ground truth
                }
                
                generated_item = {
                    "question_id": query_id,
                    "question_text": query,  # Changed from "question" to "question_text"
                    "answer": ai_response
                }
                
                reference_data.append(reference_item)
                generated_data.append(generated_item)
            
            if reference_data and generated_data:
                benchmark_datasets[approach] = {
                    "reference": reference_data,
                    "generated": generated_data
                }
                print(f"✅ {approach}: {len(reference_data)} scenarios converted")
            else:
                print(f"⚠️  {approach}: No valid scenarios found")
        
        return benchmark_datasets
    
    def create_benchmark_qed_config(self, temp_dir: Path, approach: str) -> Path:
        """Create BenchmarkQED configuration file."""
        config_content = f"""## Input Configuration
reference:
  name: reference_{approach}
  answer_base_path: input/reference_{approach}.json

generated:
  - name: generated_{approach}
    answer_base_path: input/generated_{approach}.json

## Scoring Configuration
score_min: 1
score_max: 10
trials: 6

## Custom Criteria
criteria:
  - name: "factual_correctness"
    description: "Does the generated answer contain ONLY factually correct information when compared to the reference answer? CONTEXT: You are evaluating a RAG system that may not always retrieve relevant documents and is designed to refuse to answer when it lacks evidence. BINARY scoring: Use 1 if the generated answer directly CONTRADICTS the reference (e.g., ref says '3 methods', gen says '2 methods'), contains demonstrably false information, or makes incorrect claims. Use 10 if the generated answer provides factually correct information that matches the reference, says 'unable to determine' or 'no evidence found' when lacking retrieval context (this is correct RAG behavior, NOT an error), or includes additional accurate elaborations beyond the reference. Do NOT penalize missing information due to retrieval limitations, additional accurate context, or responsible refusal to answer without evidence. Focus ONLY on whether stated facts are correct or contradictory."
  - name: "completeness"
    description: "What percentage of the key information from the reference answer is covered in the generated answer? CONTEXT: The generated answer comes from a RAG system that may not always retrieve relevant documents. Rate on SCALE 1-10: Use 10 if all key information from reference is present. Use 7-9 if most key information present with minor details missing. Use 4-6 if about half the information is covered. Use 1-3 if very little or no information from reference. SPECIAL CASE: If generated answer says 'unable to determine' or 'no evidence found', use 5-6 (the system correctly refused to hallucinate but didn't retrieve the information - this is acceptable RAG behavior when retrieval fails). Additional accurate elaborations beyond the reference should NOT reduce the completeness score."
  - name: "precision"
    description: "Does the generated answer contain hallucinations or fabricated information? CONTEXT: You are evaluating a RAG system that retrieves documents and generates answers based on evidence and may add relevant context from retrieved documents. BINARY scoring: Use 1 if the generated answer contains hallucinated information that contradicts known facts, fabricated details about the codebase that are demonstrably false, or self-contradictory statements. Use 10 if the generated answer contains only accurate grounded information, includes additional factually correct elaborations from retrieved context (even if not in reference - this is acceptable), or says 'unable to determine' instead of fabricating information when lacking evidence. Do NOT penalize for additional accurate context or elaborations beyond the reference answer, or for saying 'unable to determine' when retrieval failed (this is responsible behavior). ONLY penalize for actual hallucinations or contradictions."

## LLM Configuration
llm_config:
  model: gpt-4o-2024-08-06
  auth_type: api_key
  api_key: ${{OPENAI_API_KEY}}
  llm_provider: claude_fallback
  concurrent_requests: 2
  custom_providers:
    - name: claude_fallback
      model_type: chat
      module: claude_fallback_provider
      model_class: ClaudeFallbackChat

prompts_config:
  user_prompt: prompts/reference_user_prompt.txt
  system_prompt: prompts/reference_system_prompt.txt
"""
        
        config_path = temp_dir / "settings.yaml"
        config_path.write_text(config_content)
        
        # Create .env file
        env_path = temp_dir / ".env"
        env_path.write_text(f"OPENAI_API_KEY={self.openai_api_key}\n")
        
        return config_path
    
    def setup_benchmark_qed_workspace(self, datasets: Dict[str, Dict[str, Any]], 
                                    temp_dir: Path) -> Dict[str, Path]:
        """Set up BenchmarkQED workspace with data files."""
        workspace_configs = {}
        
        for approach, data in datasets.items():
            approach_dir = temp_dir / approach
            approach_dir.mkdir(parents=True, exist_ok=True)
            
            # Create input directory
            input_dir = approach_dir / "input"
            input_dir.mkdir(exist_ok=True)
            
            # Create prompts directory and default prompt files
            prompts_dir = approach_dir / "prompts"
            prompts_dir.mkdir(exist_ok=True)

            # Create default prompt files for reference-based evaluation
            user_prompt = prompts_dir / "reference_user_prompt.txt"
            user_prompt.write_text("""You are evaluating a RAG system's generated answer against an expert ground truth answer.

REMEMBER: This is a RAG system with retrieval and relevance filtering. The generated answer may:
- Include accurate elaborations from retrieved context (ACCEPTABLE)
- Say "unable to determine" when retrieval failed (ACCEPTABLE - not a hallucination)
- Be incomplete due to retrieval limitations (only penalize contradictions, not omissions)

**Evaluation Criterion:** {criteria}

**Generated Answer (from RAG system):**
{generated_answer}

**Reference Answer (ground truth):**
{reference_answer}

**Instructions:**
Rate the generated answer based ONLY on the criterion described above.
Read the criterion description carefully — it specifies BOTH what to evaluate AND the valid score values.
Some criteria are BINARY (valid scores: 1 or 10 ONLY). Others use the full scale (1-10).
Follow the criterion's scoring instruction exactly. Do NOT use intermediate values for BINARY criteria.

**Your score:**""")

            system_prompt = prompts_dir / "reference_system_prompt.txt"
            system_prompt.write_text("""You are an expert evaluator for RAG (Retrieval-Augmented Generation) systems.

CRITICAL CONTEXT:
The system you are evaluating is a RAG system that:
1. Retrieves documents from a vector database
2. Filters for relevance before generating answers
3. May respond with "unable to determine" when retrieval fails (this is CORRECT behavior)
4. May add accurate context from retrieved documents beyond the reference answer (this is ACCEPTABLE)

Your task:
- Evaluate the generated answer against the ground truth reference answer
- Focus ONLY on the specific criterion provided
- Distinguish between: (a) RAG system making factual errors vs (b) RAG retrieval limitations
- Be objective and consistent across evaluations

Scoring Guidelines:
- For BINARY criteria (factual_correctness, precision): Use ONLY 1 or 10
  - 1 = Answer CONTRADICTS reference or contains HALLUCINATIONS
  - 10 = Answer is factually accurate (even if incomplete or says "unable to determine")

- For SCALE criteria (completeness): Use full range 1-10
  - 10 = All reference information present
  - 5-6 = "Unable to determine" responses (acceptable RAG behavior)
  - 1-3 = Very little reference information present

Do NOT penalize for:
- Additional accurate elaborations from retrieval context
- Saying "unable to determine" when lacking evidence
- Different wording that conveys the same meaning

ONLY penalize for:
- Direct contradictions to the reference
- Demonstrably false information
- Hallucinated details

Important:
- Respond with ONLY a single number
- For BINARY criteria: the ONLY valid values are 1 or 10 — do not use 2, 3, 4, 5, 6, 7, 8, or 9
- For SCALE criteria: use the full range 1-10
- No explanations or justifications
- Apply these guidelines consistently""")
            
            # Write reference and generated data
            reference_file = input_dir / f"reference_{approach}.json"
            generated_file = input_dir / f"generated_{approach}.json"
            
            with open(reference_file, 'w') as f:
                json.dump(data["reference"], f, indent=2)
            
            with open(generated_file, 'w') as f:
                json.dump(data["generated"], f, indent=2)
            
            # Create configuration
            config_path = self.create_benchmark_qed_config(approach_dir, approach)
            workspace_configs[approach] = {
                "config_path": config_path,
                "workspace_dir": approach_dir
            }
        
        return workspace_configs
    
    def run_benchmark_qed_evaluation(self, config_path: Path, workspace_dir: Path) -> Dict[str, Any]:
        """Run BenchmarkQED evaluation using CLI."""
        # benchmark-qed creates OUTPUT as a directory, so use 'results' not 'results.json'
        output_file = workspace_dir / "results"
        
        # Clean up any existing results file/directory
        if output_file.exists():
            if output_file.is_dir():
                print(f"🔍 DEBUG: Removing conflicting directory: {output_file}")
                import shutil
                shutil.rmtree(output_file)
            else:
                print(f"🔍 DEBUG: Removing existing file: {output_file}")
                output_file.unlink()
        
        print(f"🔍 Using output file: {output_file}")
        
        try:
            import subprocess
            
            # Use relative paths since we're running from workspace directory
            relative_config = config_path.relative_to(workspace_dir)
            relative_output = output_file.relative_to(workspace_dir)

            cmd = [
                "benchmark-qed", "autoe", "reference-scores",
                str(relative_config), str(relative_output),
                "--no-print-model-usage"
            ]
            
            print(f"🔧 Running: {' '.join(cmd)}")
            
            # Set PYTHONPATH so benchmark-qed CLI can find claude_fallback_provider.py
            env = os.environ.copy()
            benchmark_qed_dir = str(Path(__file__).parent)
            existing_pythonpath = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = f"{benchmark_qed_dir}:{existing_pythonpath}" if existing_pythonpath else benchmark_qed_dir

            result = subprocess.run(
                cmd,
                cwd=str(workspace_dir),
                capture_output=True,
                text=True,
                timeout=10800,  # 3 hour timeout — Claude fallback is slow
                env=env,
            )
            
            if result.returncode != 0:
                print(f"❌ BenchmarkQED failed: {result.stderr}")
                return {"error": f"CLI failed: {result.stderr}"}

            # benchmark-qed creates the output path as a DIRECTORY containing CSV files
            # Look for the actual results CSV file inside the directory
            if output_file.exists() and output_file.is_dir():
                # Find the reference scores CSV file
                csv_files = list(output_file.glob("reference_scores-*.csv"))
                if csv_files:
                    results_csv = csv_files[0]
                    print(f"✅ Results saved to: {results_csv}")
                    # Return the path to the CSV for later processing
                    return {
                        "csv_file": str(results_csv),
                        "results_dir": str(output_file)
                    }
                else:
                    return {"error": f"No CSV results found in {output_file}"}
            else:
                return {"error": "No output directory generated"}
                
        except subprocess.TimeoutExpired:
            return {"error": "Evaluation timed out"}
        except Exception as e:
            return {"error": f"Evaluation failed: {str(e)}"}
    
    def _setup_resume_logic(self, output_path: str = None) -> tuple[str, str, Dict[str, Any], Dict[str, Any]]:
        """Setup resume logic with _current.json pattern."""
        if not output_path:
            # Generate default path with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"results/benchmark-qed/reference_based_{timestamp}.json"
        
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
    
    def evaluate_all_approaches(self, scenarios: List[Dict[str, Any]],
                              approaches: List[str] = None, output_path: str = None) -> Dict[str, Any]:
        """Evaluate all retrieval approaches using BenchmarkQED with robust resume functionality."""
        print("🚀 Starting BenchmarkQED reference-based evaluation...")
        
        if approaches is None:
            approaches = ["vector", "cpg", "hybrid"]
        
        # Determine current and final output paths
        current_path, final_path, existing_results, existing_timing = self._setup_resume_logic(output_path)
        
        # Initialize timing info
        timing_info = existing_timing.copy()  # Preserve existing timing
        session_start_time = __import__('time').time()
        
        # Convert data to BenchmarkQED format
        benchmark_datasets = self.convert_to_benchmark_qed_format(scenarios, approaches)
        
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_based",
                "framework": "benchmark_qed",
                "tool_version": "CLI",
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "timing_info": timing_info,  # Track timing per approach
            "summary": {}
        }
        
        # Create local workspace directory
        workspace_base = Path("./results/benchmark-qed/workspace")
        workspace_base.mkdir(parents=True, exist_ok=True)
        temp_path = workspace_base

        # Set up workspaces for each approach
        workspace_configs = self.setup_benchmark_qed_workspace(benchmark_datasets, temp_path)

        # Evaluate each approach (only those with valid data)
        for approach in benchmark_datasets.keys():
            config_info = workspace_configs.get(approach)
            if not config_info:
                print(f"⚠️  {approach}: No workspace configuration found, skipping...")
                continue
            # Skip if approach already completed (automatic resume)
            if approach in existing_results and existing_results[approach].get("status") == "success":
                print(f"⏭️  Skipping {approach} approach (already completed)")
                continue

            print(f"\n📊 Evaluating {approach} approach...")
            approach_start_time = __import__('time').time()

            evaluation_result = self.run_benchmark_qed_evaluation(
                config_info["config_path"],
                config_info["workspace_dir"]
            )

            # Calculate approach timing
            approach_duration_minutes = (__import__('time').time() - approach_start_time) / 60.0
            timing_info[approach] = timing_info.get(approach, 0) + approach_duration_minutes
            results["timing_info"] = timing_info  # Update results

            if "error" not in evaluation_result:
                # Process BenchmarkQED results
                processed_results = self.process_benchmark_qed_results(evaluation_result)

                results["approach_results"][approach] = {
                    "status": "success",
                    "dataset_size": len(benchmark_datasets[approach]["reference"]),
                    "metrics": processed_results,
                    "raw_benchmark_qed_output": evaluation_result
                }

                print(f"✅ {approach}: Evaluation completed in {approach_duration_minutes:.2f} minutes")
                if processed_results:
                    for metric, scores in processed_results.items():
                        if isinstance(scores, dict):
                            if "success_rate" in scores:
                                # Binary criteria: show success rate
                                print(f"   📈 {metric}: {scores['success_rate']:.1f}% success ({scores['queries_passed']}/{scores['queries_total']} queries)")
                            elif "mean" in scores:
                                # Scale criteria: show mean
                                print(f"   📈 {metric}: {scores['mean']:.2f}/10 (avg across {scores.get('queries_total', 'N/A')} queries)")

            else:
                results["approach_results"][approach] = {
                    "status": "error",
                    "error": evaluation_result["error"]
                }
                print(f"❌ {approach}: Evaluation failed — {evaluation_result['error']}")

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
    
    def process_benchmark_qed_results(self, raw_results: Dict[str, Any]) -> Dict[str, Any]:
        """Process BenchmarkQED results into standardized format."""
        import pandas as pd

        processed = {}

        # Handle CSV file results from benchmark-qed CLI
        if "csv_file" in raw_results:
            try:
                csv_path = Path(raw_results["csv_file"])
                if csv_path.exists():
                    df = pd.read_csv(csv_path)

                    # Group scores by criteria and question to properly aggregate
                    if 'criteria' in df.columns and 'score' in df.columns and 'question' in df.columns:
                        # Define which criteria are binary vs scale
                        binary_criteria = ['factual_correctness', 'precision']
                        scale_criteria = ['completeness']

                        # First: aggregate across trials for each query
                        query_scores = {}
                        for criteria_name in df['criteria'].unique():
                            criteria_df = df[df['criteria'] == criteria_name]
                            query_aggregates = []

                            for question in criteria_df['question'].unique():
                                question_trials = criteria_df[criteria_df['question'] == question]['score'].dropna()

                                if len(question_trials) > 0:
                                    if criteria_name in binary_criteria:
                                        # Normalize each trial to strict binary BEFORE aggregating.
                                        # The LLM sometimes returns intermediate values (2-9) despite
                                        # binary instructions; map those to 1 or 10 via midpoint threshold.
                                        binary_trials = question_trials.apply(
                                            lambda s: 10.0 if s >= 5 else 1.0
                                        )
                                        # Majority vote across normalized trials
                                        pass_count = (binary_trials == 10.0).sum()
                                        fail_count = (binary_trials == 1.0).sum()
                                        if pass_count > fail_count:
                                            query_score = 10.0
                                        elif fail_count > pass_count:
                                            query_score = 1.0
                                        else:
                                            # Tie: conservative — count as failure
                                            query_score = 1.0
                                    else:
                                        # Scale: use mean
                                        query_score = float(question_trials.mean())

                                    query_aggregates.append(query_score)

                            query_scores[criteria_name] = query_aggregates

                        # Second: aggregate across queries
                        for criteria_name, scores in query_scores.items():
                            if scores:
                                if criteria_name in binary_criteria:
                                    # Binary: calculate success rate (% queries with score=10)
                                    success_count = sum(1 for s in scores if s == 10)
                                    success_rate = (success_count / len(scores)) * 100
                                    processed[criteria_name] = {
                                        "success_rate": float(success_rate),
                                        "queries_passed": success_count,
                                        "queries_total": len(scores),
                                        "description": f"{success_rate:.1f}% of queries passed (score=10)"
                                    }
                                else:
                                    # Scale: report mean
                                    processed[criteria_name] = {
                                        "mean": float(np.mean(scores)),
                                        "std": float(np.std(scores)),
                                        "min": float(np.min(scores)),
                                        "max": float(np.max(scores)),
                                        "queries_total": len(scores),
                                        "description": f"Average score: {np.mean(scores):.2f}/10"
                                    }

                    # Also calculate overall average across all criteria
                    if 'score' in df.columns:
                        all_scores = df['score'].dropna().tolist()
                        if all_scores:
                            processed['overall'] = {
                                "mean": float(np.mean(all_scores)),
                                "std": float(np.std(all_scores)),
                                "min": float(np.min(all_scores)),
                                "max": float(np.max(all_scores)),
                                "count": len(all_scores)
                            }
                else:
                    processed = {"error": f"CSV file not found: {csv_path}"}

            except Exception as e:
                processed = {"error": f"Failed to process CSV: {str(e)}"}

        # Handle legacy list format
        elif isinstance(raw_results, list):
            scores_by_metric = {}
            for result in raw_results:
                for metric, score in result.items():
                    if isinstance(score, (int, float)) and not np.isnan(score):
                        if metric not in scores_by_metric:
                            scores_by_metric[metric] = []
                        scores_by_metric[metric].append(float(score))

            for metric, scores in scores_by_metric.items():
                if scores:
                    processed[metric] = {
                        "mean": float(np.mean(scores)),
                        "std": float(np.std(scores)),
                        "min": float(np.min(scores)),
                        "max": float(np.max(scores)),
                        "values": scores
                    }

        # Handle legacy dict format
        elif isinstance(raw_results, dict):
            for metric, value in raw_results.items():
                if isinstance(value, (int, float)) and not np.isnan(value):
                    processed[metric] = {
                        "mean": float(value),
                        "std": 0.0,
                        "min": float(value),
                        "max": float(value),
                        "values": [float(value)]
                    }

        return processed
    
    def generate_summary(self, approach_results: Dict[str, Any]) -> Dict[str, Any]:
        """Generate evaluation summary."""
        summary = {
            "approaches_evaluated": len([r for r in approach_results.values() if r["status"] == "success"]),
            "approaches_failed": len([r for r in approach_results.values() if r["status"] == "error"]),
            "tool_used": "benchmark-qed CLI",
            "evaluation_method": "reference_based"
        }
        
        return summary


def main():
    parser = argparse.ArgumentParser(description="BenchmarkQED Reference-Based Evaluation")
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
        evaluator = BenchmarkQEDReferenceBasedEvaluator(
            openai_api_key=args.openai_api_key,
            ground_truth_file=args.ground_truth
        )
        
        # Load data
        scenarios = evaluator.load_comparative_data(args.input)
        
        # Run evaluation (saving is handled internally)
        results = evaluator.evaluate_all_approaches(scenarios, approaches, args.output)
        
        print(f"\n✅ BenchmarkQED reference-based evaluation completed!")
        print(f"📊 Summary: {results['summary']['approaches_evaluated']}/{len(approaches)} approaches evaluated successfully")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()