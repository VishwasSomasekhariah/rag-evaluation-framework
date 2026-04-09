#!/usr/bin/env python3
"""
Custom evaluation framework for agentic RAG workflows.
Designed specifically for multi-step reasoning systems rather than simple retrievers.
"""

import json
import re
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass
from collections import defaultdict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from sentence_transformers import SentenceTransformer
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

@dataclass
class AgentigEvaluationResult:
    """Results from agentic RAG evaluation."""
    query_id: str
    approach: str
    
    # Accuracy Metrics
    semantic_component_coverage: float
    architectural_reasoning_quality: float
    code_reference_precision: float
    
    # Faithfulness Metrics
    multi_source_synthesis_faithfulness: float
    reasoning_chain_coherence: float
    cross_validation_alignment: float
    
    # Precision/Recall Metrics
    key_component_precision: float
    key_component_recall: float
    source_file_precision: float
    source_file_recall: float
    reasoning_depth_score: float
    reasoning_breadth_score: float
    
    # Overall Scores
    overall_accuracy: float
    overall_faithfulness: float
    overall_precision_recall: float
    composite_score: float

class AgentigRAGEvaluator:
    """Custom evaluator for agentic RAG workflows."""
    
    def __init__(self):
        """Initialize the evaluator with required models."""
        print("🚀 Initializing Agentic RAG Evaluator...")
        self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.stop_words = set(stopwords.words('english'))
        print("✅ Initialization complete")
    
    def evaluate_all_approaches(self, 
                               comparative_data: Dict[str, Any], 
                               ground_truth_data: List[Dict[str, Any]]) -> List[AgentigEvaluationResult]:
        """Evaluate all approaches against ground truth."""
        results = []
        gt_lookup = {gt['query_id']: gt for gt in ground_truth_data}
        
        print(f"📊 Evaluating {len(comparative_data['results'])} scenarios...")
        
        for i, scenario in enumerate(comparative_data['results']):
            query_id = scenario['query_id']
            ground_truth = gt_lookup.get(query_id)
            
            if not ground_truth:
                print(f"⚠️  No ground truth for {query_id}")
                continue
                
            print(f"🔍 Processing {query_id} ({i+1}/{len(comparative_data['results'])})")
            
            # Evaluate each approach
            for approach in ['vector', 'cpg', 'hybrid']:
                response_key = f"{approach}_ai_response"
                if response_key not in scenario or not scenario[response_key]:
                    continue
                    
                result = self._evaluate_single_approach(
                    scenario, ground_truth, approach
                )
                results.append(result)
        
        return results
    
    def _evaluate_single_approach(self, 
                                 scenario: Dict[str, Any], 
                                 ground_truth: Dict[str, Any], 
                                 approach: str) -> AgentigEvaluationResult:
        """Evaluate a single approach against ground truth."""
        query_id = scenario['query_id']
        ai_response = scenario[f"{approach}_ai_response"]
        gt_response = ground_truth['ground_truth_response']
        
        # Extract structured data from ground truth
        gt_components = ground_truth.get('key_components_identified', [])
        gt_source_files = ground_truth.get('source_files_used', [])
        
        # 1. Accuracy Metrics
        semantic_coverage = self._calculate_semantic_component_coverage(
            ai_response, gt_components
        )
        
        architectural_quality = self._calculate_architectural_reasoning_quality(
            ai_response, gt_response
        )
        
        code_precision = self._calculate_code_reference_precision(
            ai_response, gt_source_files
        )
        
        # 2. Faithfulness Metrics
        synthesis_faithfulness = self._calculate_synthesis_faithfulness(
            scenario, approach
        )
        
        reasoning_coherence = self._calculate_reasoning_coherence(
            ai_response
        )
        
        cross_validation_alignment = self._calculate_cross_validation_alignment(
            scenario, approach
        )
        
        # 3. Precision/Recall Metrics
        comp_precision, comp_recall = self._calculate_component_precision_recall(
            ai_response, gt_components
        )
        
        file_precision, file_recall = self._calculate_file_precision_recall(
            ai_response, gt_source_files
        )
        
        depth_score = self._calculate_reasoning_depth(ai_response)
        breadth_score = self._calculate_reasoning_breadth(ai_response, gt_components)
        
        # Calculate composite scores
        accuracy = (semantic_coverage + architectural_quality + code_precision) / 3
        faithfulness = (synthesis_faithfulness + reasoning_coherence + cross_validation_alignment) / 3
        precision_recall = (comp_precision + comp_recall + file_precision + file_recall + depth_score + breadth_score) / 6
        composite = (accuracy + faithfulness + precision_recall) / 3
        
        return AgentigEvaluationResult(
            query_id=query_id,
            approach=approach,
            semantic_component_coverage=semantic_coverage,
            architectural_reasoning_quality=architectural_quality,
            code_reference_precision=code_precision,
            multi_source_synthesis_faithfulness=synthesis_faithfulness,
            reasoning_chain_coherence=reasoning_coherence,
            cross_validation_alignment=cross_validation_alignment,
            key_component_precision=comp_precision,
            key_component_recall=comp_recall,
            source_file_precision=file_precision,
            source_file_recall=file_recall,
            reasoning_depth_score=depth_score,
            reasoning_breadth_score=breadth_score,
            overall_accuracy=accuracy,
            overall_faithfulness=faithfulness,
            overall_precision_recall=precision_recall,
            composite_score=composite
        )
    
    def _calculate_semantic_component_coverage(self, response: str, gt_components: List[str]) -> float:
        """Calculate how well the response covers ground truth components semantically."""
        if not gt_components or not response:
            return 0.0
        
        response_embedding = self.sentence_model.encode([response])
        component_embeddings = self.sentence_model.encode(gt_components)
        
        similarities = cosine_similarity(response_embedding, component_embeddings)[0]
        # Consider components covered if similarity > 0.5
        covered_components = sum(1 for sim in similarities if sim > 0.5)
        
        return covered_components / len(gt_components)
    
    def _calculate_architectural_reasoning_quality(self, ai_response: str, gt_response: str) -> float:
        """Measure quality of architectural reasoning compared to expert."""
        if not ai_response or not gt_response:
            return 0.0
        
        ai_embedding = self.sentence_model.encode([ai_response])
        gt_embedding = self.sentence_model.encode([gt_response])
        
        similarity = cosine_similarity(ai_embedding, gt_embedding)[0][0]
        return max(0.0, similarity)
    
    def _calculate_code_reference_precision(self, response: str, gt_files: List[str]) -> float:
        """Calculate precision of code file references."""
        if not gt_files or not response:
            return 0.0
        
        # Extract file references from response (simple pattern matching)
        file_pattern = r'[\w/]+\.(cs|py|js|java|cpp|h|hpp|tsx?|jsx?)'
        mentioned_files = set(re.findall(file_pattern, response.lower()))
        
        if not mentioned_files:
            return 0.0
        
        # Normalize ground truth files
        gt_files_normalized = set(f.lower().split('/')[-1] for f in gt_files if f)
        
        # Calculate precision
        relevant_files = sum(1 for f in mentioned_files if any(gt.endswith(f) for gt in gt_files_normalized))
        return relevant_files / len(mentioned_files)
    
    def _calculate_synthesis_faithfulness(self, scenario: Dict[str, Any], approach: str) -> float:
        """Measure faithfulness to source contexts in synthesis."""
        raw_results_key = f"{approach}_raw_results_json"
        response_key = f"{approach}_ai_response"
        
        if raw_results_key not in scenario or response_key not in scenario:
            return 0.5  # Neutral score if no raw data available
        
        raw_results = scenario[raw_results_key]
        response = scenario[response_key]
        
        if not raw_results or not response:
            return 0.0
        
        try:
            contexts = json.loads(raw_results)
            if not contexts:
                return 0.0
            
            # Extract text content from contexts
            context_texts = []
            for ctx in contexts:
                if isinstance(ctx, dict):
                    text = ctx.get('content') or ctx.get('text') or str(ctx)
                    context_texts.append(text)
            
            if not context_texts:
                return 0.0
            
            # Calculate semantic similarity between response and contexts
            response_embedding = self.sentence_model.encode([response])
            context_embeddings = self.sentence_model.encode(context_texts)
            
            similarities = cosine_similarity(response_embedding, context_embeddings)[0]
            return float(np.mean(similarities))
            
        except (json.JSONDecodeError, Exception):
            return 0.5  # Neutral score for parsing errors
    
    def _calculate_reasoning_coherence(self, response: str) -> float:
        """Measure internal coherence of reasoning chain."""
        if not response:
            return 0.0
        
        sentences = sent_tokenize(response)
        if len(sentences) < 2:
            return 1.0  # Single sentence is coherent
        
        # Calculate semantic coherence between adjacent sentences
        sentence_embeddings = self.sentence_model.encode(sentences)
        coherence_scores = []
        
        for i in range(len(sentences) - 1):
            sim = cosine_similarity([sentence_embeddings[i]], [sentence_embeddings[i+1]])[0][0]
            coherence_scores.append(sim)
        
        return float(np.mean(coherence_scores))
    
    def _calculate_cross_validation_alignment(self, scenario: Dict[str, Any], approach: str) -> float:
        """Measure alignment with cross-validation results."""
        cv_key = 'cross_validation_json'
        if cv_key not in scenario:
            return 0.5  # Neutral if no cross-validation data
        
        cv_data = scenario.get(cv_key)
        if not cv_data:
            return 0.5
        
        try:
            cv_result = json.loads(cv_data) if isinstance(cv_data, str) else cv_data
            
            # Extract approach-specific confidence or consensus scores
            if isinstance(cv_result, dict):
                confidence = cv_result.get('confidence', 0.5)
                consensus_score = cv_result.get('consensus_score', 0.5)
                return (confidence + consensus_score) / 2
            
            return 0.5
        except (json.JSONDecodeError, Exception):
            return 0.5
    
    def _calculate_component_precision_recall(self, response: str, gt_components: List[str]) -> Tuple[float, float]:
        """Calculate precision and recall for key components."""
        if not gt_components or not response:
            return 0.0, 0.0
        
        # Extract potential components from response
        response_lower = response.lower()
        component_keywords = []
        
        for comp in gt_components:
            if isinstance(comp, str) and comp:
                # Extract meaningful keywords from component
                words = word_tokenize(comp.lower())
                keywords = [w for w in words if w.isalnum() and w not in self.stop_words and len(w) > 2]
                component_keywords.extend(keywords)
        
        if not component_keywords:
            return 0.0, 0.0
        
        # Count mentioned components
        mentioned = sum(1 for keyword in component_keywords if keyword in response_lower)
        
        # Estimate precision and recall
        precision = mentioned / max(1, len(set(component_keywords)))
        recall = mentioned / max(1, len(gt_components))
        
        return precision, recall
    
    def _calculate_file_precision_recall(self, response: str, gt_files: List[str]) -> Tuple[float, float]:
        """Calculate precision and recall for source files."""
        if not gt_files or not response:
            return 0.0, 0.0
        
        # Extract file references
        file_pattern = r'[\w/]+\.(cs|py|js|java|cpp|h|hpp|tsx?|jsx?)'
        mentioned_files = set(re.findall(file_pattern, response.lower()))
        
        if not mentioned_files:
            return 0.0, 0.0
        
        # Normalize ground truth files
        gt_files_set = set(f.lower().split('/')[-1] for f in gt_files if f)
        
        # Calculate matches
        matches = sum(1 for f in mentioned_files if any(gt.endswith(f) for gt in gt_files_set))
        
        precision = matches / len(mentioned_files)
        recall = matches / len(gt_files_set) if gt_files_set else 0.0
        
        return precision, recall
    
    def _calculate_reasoning_depth(self, response: str) -> float:
        """Measure depth of reasoning (detailed analysis vs surface-level)."""
        if not response:
            return 0.0
        
        # Indicators of deep reasoning
        depth_indicators = [
            'because', 'therefore', 'consequently', 'due to', 'results in',
            'analysis', 'examination', 'investigation', 'detailed', 'comprehensive',
            'implementation', 'architecture', 'design pattern', 'workflow'
        ]
        
        depth_score = sum(1 for indicator in depth_indicators if indicator in response.lower())
        sentence_count = len(sent_tokenize(response))
        
        # Normalize by response length
        return min(1.0, depth_score / max(1, sentence_count))
    
    def _calculate_reasoning_breadth(self, response: str, gt_components: List[str]) -> float:
        """Measure breadth of reasoning (comprehensive coverage)."""
        if not gt_components or not response:
            return 0.0
        
        # Count unique topics/components mentioned
        response_lower = response.lower()
        covered_topics = 0
        
        for component in gt_components:
            if isinstance(component, str) and component:
                # Simple keyword matching for breadth
                keywords = component.lower().split()
                if any(keyword in response_lower for keyword in keywords):
                    covered_topics += 1
        
        return covered_topics / len(gt_components)
    
    def save_results(self, results: List[AgentigEvaluationResult], output_path: str):
        """Save evaluation results to JSON file."""
        results_dict = {
            'timestamp': json.dumps({}),  # Will be replaced with actual timestamp
            'evaluation_type': 'agentic_rag_custom',
            'total_evaluations': len(results),
            'metrics_description': {
                'accuracy_metrics': [
                    'semantic_component_coverage',
                    'architectural_reasoning_quality', 
                    'code_reference_precision'
                ],
                'faithfulness_metrics': [
                    'multi_source_synthesis_faithfulness',
                    'reasoning_chain_coherence',
                    'cross_validation_alignment'
                ],
                'precision_recall_metrics': [
                    'key_component_precision',
                    'key_component_recall',
                    'source_file_precision', 
                    'source_file_recall',
                    'reasoning_depth_score',
                    'reasoning_breadth_score'
                ]
            },
            'results': []
        }
        
        for result in results:
            results_dict['results'].append({
                'query_id': result.query_id,
                'approach': result.approach,
                'accuracy_metrics': {
                    'semantic_component_coverage': result.semantic_component_coverage,
                    'architectural_reasoning_quality': result.architectural_reasoning_quality,
                    'code_reference_precision': result.code_reference_precision
                },
                'faithfulness_metrics': {
                    'multi_source_synthesis_faithfulness': result.multi_source_synthesis_faithfulness,
                    'reasoning_chain_coherence': result.reasoning_chain_coherence,
                    'cross_validation_alignment': result.cross_validation_alignment
                },
                'precision_recall_metrics': {
                    'key_component_precision': result.key_component_precision,
                    'key_component_recall': result.key_component_recall,
                    'source_file_precision': result.source_file_precision,
                    'source_file_recall': result.source_file_recall,
                    'reasoning_depth_score': result.reasoning_depth_score,
                    'reasoning_breadth_score': result.reasoning_breadth_score
                },
                'composite_scores': {
                    'overall_accuracy': result.overall_accuracy,
                    'overall_faithfulness': result.overall_faithfulness,
                    'overall_precision_recall': result.overall_precision_recall,
                    'composite_score': result.composite_score
                }
            })
        
        with open(output_path, 'w') as f:
            json.dump(results_dict, f, indent=2)
        
        print(f"✅ Results saved to: {output_path}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Custom Agentic RAG Evaluator")
    parser.add_argument("--comparative-data", required=True, help="Path to comparative analysis JSON")
    parser.add_argument("--ground-truth", required=True, help="Path to ground truth JSON") 
    parser.add_argument("--output", required=True, help="Output path for results")
    
    args = parser.parse_args()
    
    # Load data
    with open(args.comparative_data, 'r') as f:
        comparative_data = json.load(f)
    
    with open(args.ground_truth, 'r') as f:
        ground_truth_data = json.load(f)
    
    # Run evaluation
    evaluator = AgentigRAGEvaluator()
    results = evaluator.evaluate_all_approaches(comparative_data, ground_truth_data)
    
    # Save results
    evaluator.save_results(results, args.output)
    
    # Print summary
    print(f"\n🎯 Evaluation Summary:")
    print(f"Total evaluations: {len(results)}")
    
    by_approach = defaultdict(list)
    for result in results:
        by_approach[result.approach].append(result)
    
    for approach, approach_results in by_approach.items():
        avg_composite = sum(r.composite_score for r in approach_results) / len(approach_results)
        avg_accuracy = sum(r.overall_accuracy for r in approach_results) / len(approach_results)
        avg_faithfulness = sum(r.overall_faithfulness for r in approach_results) / len(approach_results)
        avg_precision_recall = sum(r.overall_precision_recall for r in approach_results) / len(approach_results)
        
        print(f"\n{approach.upper()} Approach:")
        print(f"  Composite Score: {avg_composite:.3f}")
        print(f"  Accuracy: {avg_accuracy:.3f}")
        print(f"  Faithfulness: {avg_faithfulness:.3f}")
        print(f"  Precision/Recall: {avg_precision_recall:.3f}")