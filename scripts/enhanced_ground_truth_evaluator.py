#!/usr/bin/env python3
"""
Enhanced Ground Truth Evaluator

This module provides sophisticated evaluation methods that use the rich metadata
from enhanced_ground_truths_complete.json to perform multi-dimensional evaluation
beyond simple response comparison.

Evaluation Dimensions:
1. Response Quality: AI response vs ground truth response (semantic similarity)
2. Retrieval Quality: Retrieved contexts vs expected source files
3. Citation Accuracy: Mentioned files/lines vs expected references
4. Component Coverage: Identified components vs expected components
5. Code Understanding: Found code snippets vs expected snippets
"""

import json
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
import difflib
from pathlib import Path


@dataclass
class EvaluationMetrics:
    """Container for multi-dimensional evaluation metrics."""
    response_similarity: float = 0.0
    retrieval_precision: float = 0.0
    retrieval_recall: float = 0.0
    citation_accuracy: float = 0.0
    component_coverage: float = 0.0
    code_understanding: float = 0.0
    overall_score: float = 0.0


class EnhancedGroundTruthEvaluator:
    """Enhanced evaluator using ground truth metadata for multi-dimensional assessment."""
    
    def __init__(self, ground_truth_file: str = "data/enhanced_ground_truths_complete.json"):
        """Initialize the enhanced evaluator."""
        self.ground_truth_file = ground_truth_file
        self.ground_truth_data = self.load_ground_truth_data()
    
    def load_ground_truth_data(self) -> Dict[str, Dict[str, Any]]:
        """Load ground truth data from JSON file."""
        try:
            with open(self.ground_truth_file, 'r') as f:
                ground_truth_list = json.load(f)
            
            # Convert list to dict keyed by query_id
            ground_truth_dict = {}
            for item in ground_truth_list:
                query_id = item.get("query_id")
                if query_id:
                    ground_truth_dict[query_id] = item
            
            return ground_truth_dict
        except Exception as e:
            print(f"❌ Failed to load ground truth data: {e}")
            return {}
    
    def parse_json_list(self, json_string: str) -> List[str]:
        """Parse JSON string to list, with fallback handling."""
        try:
            if isinstance(json_string, str):
                return json.loads(json_string)
            elif isinstance(json_string, list):
                return json_string
            else:
                return []
        except (json.JSONDecodeError, TypeError):
            return []
    
    def calculate_response_similarity(self, ai_response: str, ground_truth_response: str) -> float:
        """Calculate semantic similarity between AI response and ground truth."""
        if not ai_response or not ground_truth_response:
            return 0.0
        
        # Simple similarity based on common words (can be enhanced with embeddings)
        ai_words = set(ai_response.lower().split())
        gt_words = set(ground_truth_response.lower().split())
        
        if not gt_words:
            return 0.0
        
        intersection = ai_words.intersection(gt_words)
        union = ai_words.union(gt_words)
        
        return len(intersection) / len(union) if union else 0.0
    
    def calculate_retrieval_quality(self, retrieved_contexts: List[str], 
                                  expected_sources: List[str]) -> Tuple[float, float]:
        """Calculate retrieval precision and recall based on expected source files."""
        if not expected_sources:
            return 0.0, 0.0
        
        # Extract file names from retrieved contexts (heuristic approach)
        retrieved_files = set()
        for context in retrieved_contexts:
            # Look for file patterns like "Program.cs", "Manager.cs", etc.
            file_matches = re.findall(r'\b\w+\.(cs|js|py|java|cpp|h)\b', context)
            retrieved_files.update(file_matches)
        
        expected_files = set(expected_sources)
        
        if not expected_files:
            return 0.0, 0.0
        
        intersection = retrieved_files.intersection(expected_files)
        
        precision = len(intersection) / len(retrieved_files) if retrieved_files else 0.0
        recall = len(intersection) / len(expected_files)
        
        return precision, recall
    
    def calculate_citation_accuracy(self, ai_response: str, 
                                   expected_references: List[str]) -> float:
        """Calculate accuracy of file/line citations in AI response."""
        if not expected_references:
            return 0.0
        
        # Extract cited files and line numbers from AI response
        cited_references = set()
        
        # Look for patterns like "Program.cs:9-10", "Manager.cs:6", etc.
        line_refs = re.findall(r'\b\w+\.(cs|js|py|java|cpp|h):\d+(-\d+)?\b', ai_response)
        cited_references.update(line_refs)
        
        # Also look for just file names
        file_refs = re.findall(r'\b\w+\.(cs|js|py|java|cpp|h)\b', ai_response)
        cited_references.update(file_refs)
        
        expected_refs = set(expected_references)
        
        if not expected_refs:
            return 0.0
        
        intersection = cited_references.intersection(expected_refs)
        return len(intersection) / len(expected_refs)
    
    def calculate_component_coverage(self, ai_response: str, 
                                   expected_components: List[str]) -> float:
        """Calculate how many expected components are mentioned in AI response."""
        if not expected_components:
            return 0.0
        
        ai_response_lower = ai_response.lower()
        mentioned_components = 0
        
        for component in expected_components:
            if component.lower() in ai_response_lower:
                mentioned_components += 1
        
        return mentioned_components / len(expected_components)
    
    def calculate_code_understanding(self, ai_response: str, 
                                   expected_snippets: List[str]) -> float:
        """Calculate how well AI understood code by checking for expected patterns."""
        if not expected_snippets:
            return 0.0
        
        ai_response_lower = ai_response.lower()
        understood_patterns = 0
        
        for snippet in expected_snippets:
            # Extract key terms from code snippets
            key_terms = re.findall(r'\b\w+\b', snippet.lower())
            
            # Check if key terms appear in AI response
            terms_found = sum(1 for term in key_terms if term in ai_response_lower)
            
            if terms_found > len(key_terms) * 0.5:  # At least 50% of terms found
                understood_patterns += 1
        
        return understood_patterns / len(expected_snippets)
    
    def evaluate_comprehensive(self, query_id: str, ai_response: str, 
                             retrieved_contexts: List[str]) -> EvaluationMetrics:
        """Perform comprehensive evaluation using all ground truth metadata."""
        if query_id not in self.ground_truth_data:
            return EvaluationMetrics()
        
        ground_truth = self.ground_truth_data[query_id]
        
        # Extract metadata
        gt_response = ground_truth.get("ground_truth_response", "")
        source_files = self.parse_json_list(ground_truth.get("source_files_used", "[]"))
        file_references = self.parse_json_list(ground_truth.get("file_line_references", "[]"))
        key_components = self.parse_json_list(ground_truth.get("key_components_identified", "[]"))
        code_snippets = self.parse_json_list(ground_truth.get("code_snippets_referenced", "[]"))
        
        # Calculate all metrics
        metrics = EvaluationMetrics()
        
        metrics.response_similarity = self.calculate_response_similarity(ai_response, gt_response)
        
        retrieval_precision, retrieval_recall = self.calculate_retrieval_quality(
            retrieved_contexts, source_files
        )
        metrics.retrieval_precision = retrieval_precision
        metrics.retrieval_recall = retrieval_recall
        
        metrics.citation_accuracy = self.calculate_citation_accuracy(ai_response, file_references)
        metrics.component_coverage = self.calculate_component_coverage(ai_response, key_components)
        metrics.code_understanding = self.calculate_code_understanding(ai_response, code_snippets)
        
        # Calculate overall score (weighted average)
        weights = {
            'response_similarity': 0.3,
            'retrieval_precision': 0.15,
            'retrieval_recall': 0.15,
            'citation_accuracy': 0.15,
            'component_coverage': 0.15,
            'code_understanding': 0.1
        }
        
        metrics.overall_score = (
            metrics.response_similarity * weights['response_similarity'] +
            metrics.retrieval_precision * weights['retrieval_precision'] +
            metrics.retrieval_recall * weights['retrieval_recall'] +
            metrics.citation_accuracy * weights['citation_accuracy'] +
            metrics.component_coverage * weights['component_coverage'] +
            metrics.code_understanding * weights['code_understanding']
        )
        
        return metrics
    
    def evaluate_batch(self, scenarios: List[Dict[str, Any]], 
                      approach: str = "comprehensive") -> Dict[str, Any]:
        """Evaluate a batch of scenarios with comprehensive metrics."""
        results = []
        
        for scenario in scenarios:
            query_id = scenario.get("query_id", "")
            if not query_id:
                continue
            
            # Get AI response and raw results for the specified approach
            response_key = f"{approach}_ai_response"
            raw_results_key = f"{approach}_raw_results_json"
            
            ai_response = scenario.get(response_key, "")
            raw_results_json = scenario.get(raw_results_key, "[]")
            
            if not ai_response:
                continue
            
            # Extract contexts from raw results
            try:
                raw_results = json.loads(raw_results_json) if raw_results_json else []
                contexts = []
                for result in raw_results:
                    if isinstance(result, dict):
                        content = (result.get("content") or 
                                 result.get("text") or 
                                 result.get("chunk_content") or
                                 str(result))
                        if content:
                            contexts.append(content)
            except json.JSONDecodeError:
                contexts = []
            
            # Perform comprehensive evaluation
            metrics = self.evaluate_comprehensive(query_id, ai_response, contexts)
            
            result = {
                "query_id": query_id,
                "approach": approach,
                "metrics": {
                    "response_similarity": round(metrics.response_similarity, 4),
                    "retrieval_precision": round(metrics.retrieval_precision, 4),
                    "retrieval_recall": round(metrics.retrieval_recall, 4),
                    "citation_accuracy": round(metrics.citation_accuracy, 4),
                    "component_coverage": round(metrics.component_coverage, 4),
                    "code_understanding": round(metrics.code_understanding, 4),
                    "overall_score": round(metrics.overall_score, 4)
                }
            }
            
            results.append(result)
        
        # Calculate aggregate statistics
        if results:
            metrics_keys = ["response_similarity", "retrieval_precision", "retrieval_recall",
                           "citation_accuracy", "component_coverage", "code_understanding", "overall_score"]
            
            aggregates = {}
            for metric in metrics_keys:
                values = [r["metrics"][metric] for r in results]
                aggregates[metric] = {
                    "mean": round(sum(values) / len(values), 4),
                    "min": round(min(values), 4),
                    "max": round(max(values), 4),
                    "std": round((sum((x - sum(values)/len(values))**2 for x in values) / len(values))**0.5, 4)
                }
        else:
            aggregates = {}
        
        return {
            "approach": approach,
            "total_scenarios": len(results),
            "individual_results": results,
            "aggregate_metrics": aggregates
        }


def main():
    """Example usage of the enhanced evaluator."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Ground Truth Evaluation")
    parser.add_argument("--input", required=True, help="Input JSON file with comparative analysis results")
    parser.add_argument("--output", required=True, help="Output JSON file for enhanced evaluation results")
    parser.add_argument("--approach", default="comprehensive", help="Approach to evaluate (vector, cpg, comprehensive)")
    parser.add_argument("--ground-truth", help="Ground truth JSON file path")
    
    args = parser.parse_args()
    
    # Load comparative data
    with open(args.input, 'r') as f:
        data = json.load(f)
    
    scenarios = data.get("results", [])
    
    # Initialize evaluator
    evaluator = EnhancedGroundTruthEvaluator(
        ground_truth_file=args.ground_truth if args.ground_truth else "data/enhanced_ground_truths_complete.json"
    )
    
    # Run evaluation
    results = evaluator.evaluate_batch(scenarios, args.approach)
    
    # Save results
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"✅ Enhanced evaluation completed!")
    print(f"📁 Results saved to: {output_path}")
    print(f"📊 Evaluated {results['total_scenarios']} scenarios")
    
    if results['aggregate_metrics']:
        print(f"\n📈 Overall Score: {results['aggregate_metrics']['overall_score']['mean']:.3f}")


if __name__ == "__main__":
    main()