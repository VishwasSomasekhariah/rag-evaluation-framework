#!/usr/bin/env python3
"""
RAGChecker Reference-Free Evaluation Script

This script evaluates RAG system performance using RAGChecker metrics that do NOT require
ground truth/reference data. It analyzes the AI responses directly for quality metrics.

Metrics evaluated:
- Answer Informativeness: How informative the answer is
- Answer Helpfulness: How helpful the answer is to the user
- Response Adequacy: How adequate the response is for the question
- Knowledge Accuracy: Accuracy of knowledge demonstrated in the response
- Response Trustworthiness: How trustworthy the response appears to be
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
    # OLD: Direct OpenAI (no fallback)
    # from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    # NEW: OpenAI → Claude fallback (LLM) + OpenAI → Local fallback (embeddings)
    from utils.llm_client import FallbackChatModel, FallbackEmbeddings
    import openai
except ImportError as e:
    print(f"❌ Missing required dependencies: {e}")
    print("💡 Install with: pip install -r requirements.txt")
    sys.exit(1)


class RAGCheckerReferenceFreeEvaluator:
    """RAGChecker reference-free evaluation analyzing AI responses without ground truth."""
    
    def __init__(self, openai_api_key: Optional[str] = None):
        """Initialize the RAGChecker evaluator."""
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
            "answer_informativeness": self._evaluate_answer_informativeness,
            "answer_helpfulness": self._evaluate_answer_helpfulness,
            "response_adequacy": self._evaluate_response_adequacy,
            "knowledge_accuracy": self._evaluate_knowledge_accuracy,
            "response_trustworthiness": self._evaluate_response_trustworthiness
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
    
    def _evaluate_answer_informativeness(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate answer informativeness."""
        informativeness_prompt = """
        Evaluate how informative the answer is on a scale of 0.0 to 1.0.
        Consider:
        - Does the answer provide valuable and detailed information?
        - How much useful knowledge does the answer convey?
        - Is the information rich and comprehensive?
        - Does the answer go beyond superficial details?
        
        Question: {question}
        Answer: {answer}
        
        Provide only a numerical score (0.0 to 1.0):
        """
        
        scores = []
        for example in dataset:
            try:
                prompt = informativeness_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = float(response.strip())
                scores.append(max(0.0, min(1.0, score)))  # Clamp to [0,1]
                
            except Exception as e:
                print(f"⚠️  Answer informativeness evaluation failed for one example: {e}")
                scores.append(0.5)  # Default neutral score
        
        return scores
    
    def _evaluate_answer_helpfulness(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate answer helpfulness to the user."""
        helpfulness_prompt = """
        Evaluate how helpful the answer is to the user on a scale of 0.0 to 1.0.
        Consider:
        - Does the answer directly address the user's needs?
        - Would this answer be useful to someone asking this question?
        - Does the answer provide actionable or practical information?
        - How well does the answer solve the user's problem or query?
        
        Question: {question}
        Answer: {answer}
        
        Provide only a numerical score (0.0 to 1.0):
        """
        
        scores = []
        for example in dataset:
            try:
                prompt = helpfulness_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = float(response.strip())
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Answer helpfulness evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_response_adequacy(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate response adequacy for the question."""
        adequacy_prompt = """
        Evaluate how adequate the response is for the given question on a scale of 0.0 to 1.0.
        Consider:
        - Is the response sufficient to answer the question?
        - Does the response match the complexity and scope of the question?
        - Is the level of detail appropriate for the question asked?
        - Does the response meet the expectations set by the question?
        
        Question: {question}
        Answer: {answer}
        
        Provide only a numerical score (0.0 to 1.0):
        """
        
        scores = []
        for example in dataset:
            try:
                prompt = adequacy_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = float(response.strip())
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Response adequacy evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_knowledge_accuracy(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate accuracy of knowledge demonstrated in the response."""
        accuracy_prompt = """
        Evaluate the accuracy of the knowledge demonstrated in the response on a scale of 0.0 to 1.0.
        Consider:
        - Are the facts and information stated in the response accurate?
        - Does the response demonstrate correct understanding of the topic?
        - Are there any obvious factual errors or misconceptions?
        - How reliable is the knowledge presented in the response?
        
        Question: {question}
        Answer: {answer}
        
        Provide only a numerical score (0.0 to 1.0):
        """
        
        scores = []
        for example in dataset:
            try:
                prompt = accuracy_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = float(response.strip())
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Knowledge accuracy evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def _evaluate_response_trustworthiness(self, dataset: List[Dict[str, Any]]) -> List[float]:
        """Evaluate trustworthiness of the response."""
        trustworthiness_prompt = """
        Evaluate how trustworthy the response appears to be on a scale of 0.0 to 1.0.
        Consider:
        - Does the response seem reliable and credible?
        - Are claims made with appropriate confidence levels?
        - Does the response acknowledge uncertainty when appropriate?
        - Are there any red flags that would make the response seem untrustworthy?
        
        Question: {question}
        Answer: {answer}
        
        Provide only a numerical score (0.0 to 1.0):
        """
        
        scores = []
        for example in dataset:
            try:
                prompt = trustworthiness_prompt.format(
                    question=example["question"],
                    answer=example["answer"]
                )
                
                response = self.llm.predict(prompt)
                score = float(response.strip())
                scores.append(max(0.0, min(1.0, score)))
                
            except Exception as e:
                print(f"⚠️  Response trustworthiness evaluation failed for one example: {e}")
                scores.append(0.5)
        
        return scores
    
    def run_evaluation(self, dataset: List[Dict[str, Any]], metrics: List[str]) -> Dict[str, Any]:
        """Run RAGChecker evaluation on a dataset."""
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
        """Evaluate all retrieval approaches with automatic resume functionality."""
        print("🚀 Starting RAGChecker reference-free evaluation...")
        
        # Load existing results if output file exists (automatic resume)
        existing_results = {}
        if output_path and os.path.exists(output_path):
            try:
                with open(output_path, 'r') as f:
                    existing_data = json.load(f)
                    existing_results = existing_data.get("approach_results", {})
                    print(f"🔄 Auto-resume: Found existing results for {list(existing_results.keys())} approaches")
            except Exception as e:
                print(f"⚠️  Could not load existing results: {e}")
                existing_results = {}
        
        # Prepare datasets for each approach
        datasets = self.prepare_evaluation_dataset(scenarios)
        
        results = {
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "evaluation_type": "reference_free",
                "framework": "rag_checker",
                "metrics_evaluated": metrics,
                "total_scenarios": len(scenarios)
            },
            "approach_results": existing_results.copy(),  # Start with existing results
            "summary": {}
        }
        
        # Evaluate each approach
        for approach, dataset in datasets.items():
            # Skip if approach already completed (automatic resume)
            if approach in existing_results and existing_results[approach].get("status") == "success":
                print(f"⏭️  Skipping {approach} approach (already completed)")
                continue
            
            print(f"\n📊 Evaluating {approach} approach...")
            
            evaluation_result = self.run_evaluation(dataset, metrics)
            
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
                print(f"✅ {approach}: Evaluation completed")
                for metric, scores in approach_scores.items():
                    print(f"   📈 {metric}: {scores['mean']:.3f} ± {scores['std']:.3f}")
            else:
                print(f"❌ {approach}: No metrics evaluated successfully")
            
            # Save intermediate results after each approach
            if output_path:
                self._save_intermediate_results(results, output_path)
                print(f"💾 Intermediate results saved after {approach} evaluation")
        
        # Generate summary
        results["summary"] = self.generate_summary(results["approach_results"], metrics)
        
        return results
    
    def _save_intermediate_results(self, results: Dict[str, Any], output_path: str):
        """Save intermediate results to file."""
        try:
            with open(output_path, 'w') as f:
                json.dump(results, f, indent=2)
        except Exception as e:
            print(f"⚠️  Warning: Could not save intermediate results: {e}")
    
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
    parser = argparse.ArgumentParser(description="RAGChecker Reference-Free Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for results")
    parser.add_argument("--metrics", default="faithfulness,hallucination,self_knowledge",
                       help="Comma-separated list of RAGChecker reference-free metrics to evaluate")
    parser.add_argument("--openai-api-key", help="OpenAI API key (or set OPENAI_API_KEY env var)")
    
    args = parser.parse_args()
    
    # Parse metrics
    metrics = [m.strip() for m in args.metrics.split(",")]
    
    try:
        # Initialize evaluator
        evaluator = RAGCheckerReferenceFreeEvaluator(openai_api_key=args.openai_api_key)
        
        # Load data
        scenarios = evaluator.load_comparative_data(args.input)
        
        # Run evaluation
        results = evaluator.evaluate_all_approaches(scenarios, metrics, args.output)
        
        # Save results
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n✅ RAGChecker reference-free evaluation completed!")
        print(f"📁 Results saved to: {args.output}")
        print(f"📊 Summary: {results['summary']['approaches_evaluated']}/3 approaches evaluated successfully")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()