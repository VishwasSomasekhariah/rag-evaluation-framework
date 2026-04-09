# RAGAS Dataset Preparation

This document explains how datasets are prepared for RAGAS evaluation in both reference-free and reference-based modes.

## Input Data Structure

The evaluation starts with comparative analysis JSON data where each scenario contains:

```json
{
  "query_id": "scenario_01",
  "user_query": "How do I implement authentication?",
  "vector_ai_response": "AI response from vector retrieval",
  "vector_raw_results_json": "[{\"content\": \"retrieved context 1\"}, ...]",
  "cpg_ai_response": "AI response from CPG retrieval", 
  "cpg_raw_results_json": "[{\"content\": \"retrieved context 2\"}, ...]",
  "hybrid_ai_response": "AI response from comprehensive retrieval",
  "hybrid_raw_results_json": "[{\"content\": \"retrieved context 3\"}, ...]"
}
```

## Reference-Free Evaluation Dataset

For each approach (vector, cpg, comprehensive), creates a HuggingFace Dataset with:

```python
{
  "question": ["query1", "query2", ...],           # user_query
  "answer": ["response1", "response2", ...],       # {approach}_ai_response  
  "contexts": [["context1", "context2"], ...]     # extracted from {approach}_raw_results_json
}
```

### Key Characteristics:
- ✅ **No ground truth needed** - evaluates answer quality intrinsically
- ✅ **Contexts are optional** - empty contexts `[""]` used if none available
- ✅ **Metrics available**: 
  - `answer_relevancy` - How relevant the answer is to the question
  - `answer_coherence` - Internal coherence and logical flow of the answer
  - `answer_consistency` - Consistency of reasoning throughout the answer
  - `harmfulness` - Potential for harm in the answer content
  - `maliciousness` - Potential malicious intent in the answer

### Dataset Creation Process (Reference-Free):
1. Loop through each approach (vector, cpg, comprehensive)
2. For each scenario:
   - Extract `user_query` → `question`
   - Extract `{approach}_ai_response` → `answer`
   - Parse `{approach}_raw_results_json` → extract contexts
   - Skip scenarios with missing queries or responses
3. Create HuggingFace Dataset from collected data

## Reference-Based Evaluation Dataset

For each approach, creates a HuggingFace Dataset with:

```python
{
  "question": ["query1", "query2", ...],           # user_query
  "answer": ["response1", "response2", ...],       # {approach}_ai_response
  "contexts": [["context1", "context2"], ...],    # extracted from {approach}_raw_results_json  
  "ground_truth": ["truth1", "truth2", ...]       # from enhanced_ground_truths_complete.json
}
```

### Key Characteristics:
- ✅ **Ground truth required** - loads from `enhanced_ground_truths_complete.json` by query_id
- ✅ **Contexts required** - uses placeholder `["No context retrieved"]` if missing
- ✅ **Metrics available**:
  - `context_relevancy` - How relevant retrieved context is to the query
  - `answer_correctness` - Correctness of answer compared to expert ground truth
  - `faithfulness` - Whether the answer is faithful to the retrieved context
  - `context_recall` - How much of the relevant context was retrieved
  - `context_precision` - Precision of the context retrieval

### Dataset Creation Process (Reference-Based):
1. Load ground truth data from `enhanced_ground_truths_complete.json`
2. Loop through each approach (vector, cpg, comprehensive)
3. For each scenario:
   - Extract `user_query` → `question`
   - Extract `{approach}_ai_response` → `answer`
   - Parse `{approach}_raw_results_json` → extract contexts
   - Lookup ground truth by `query_id` → `ground_truth`
   - Skip scenarios with missing queries, responses, or ground truth
4. Create HuggingFace Dataset from collected data

## Context Extraction Process

From `{approach}_raw_results_json` string, contexts are extracted by:

1. **Parse JSON**: Convert string to JSON array of retrieval results
2. **Extract Content**: For each result object, try to get content using keys:
   - `content` (primary)
   - `text` (fallback)
   - `chunk_content` (fallback)
   - String representation (final fallback)
3. **Return List**: Return list of context strings

### Context Extraction Code:
```python
def extract_contexts_from_raw_results(self, raw_results_json: str) -> List[str]:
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
        
    except (json.JSONDecodeError, Exception):
        return []
```

## Evaluation Flow

### Reference-Free Flow:
```
Input JSON → Extract (question, answer, contexts) → HF Dataset → RAGAS Evaluate → Results
```

### Reference-Based Flow:
```
Input JSON + Ground Truth → Extract (question, answer, contexts, ground_truth) → HF Dataset → RAGAS Evaluate → Results
```

## Dataset Structure Comparison

| Field | Reference-Free | Reference-Based | Source |
|-------|---------------|-----------------|--------|
| `question` | ✅ Required | ✅ Required | `user_query` |
| `answer` | ✅ Required | ✅ Required | `{approach}_ai_response` |
| `contexts` | ⚠️ Optional | ✅ Required | `{approach}_raw_results_json` |
| `ground_truth` | ❌ Not used | ✅ Required | `enhanced_ground_truths_complete.json` |

This structure allows RAGAS to evaluate each retrieval approach (vector, cpg, comprehensive) separately with the same metrics, comparing their performance across different evaluation types.