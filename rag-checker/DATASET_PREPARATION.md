# RAGChecker Dataset Preparation

This document explains how datasets are prepared for RAGChecker evaluation in both reference-free and reference-based modes.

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

For each approach (vector, cpg, comprehensive), creates a simple dataset structure:

```python
[
  {
    "question": "query1",
    "answer": "response1", 
    "scenario_id": "scenario_01"
  },
  {
    "question": "query2", 
    "answer": "response2",
    "scenario_id": "scenario_02"
  },
  ...
]
```

### Key Characteristics:
- ✅ **No ground truth needed** - evaluates answer quality using custom LLM-based metrics
- ✅ **Simple structure** - just question-answer pairs with scenario IDs
- ✅ **Custom metrics available**:
  - `answer_informativeness` - How informative and detailed the answer is
  - `answer_helpfulness` - How helpful the answer is for the user
  - `answer_conciseness` - Appropriate level of conciseness vs detail
  - `factual_consistency` - Internal factual consistency of the answer

### Dataset Creation Process (Reference-Free):
1. Loop through each approach (vector, cpg, comprehensive)
2. For each scenario:
   - Extract `user_query` → `question`
   - Extract `{approach}_ai_response` → `answer`
   - Extract `query_id` → `scenario_id`
   - Skip scenarios with missing queries or responses
3. Create list of question-answer dictionaries

## Reference-Based Evaluation Dataset

For each approach, creates RAGChecker-specific format with contexts:

```python
[
  {
    "query": "query1",
    "response": "ai_generated_response1",
    "gt_response": "expert_ground_truth_response1",
    "contexts": ["context1", "context2", ...]
  },
  {
    "query": "query2", 
    "response": "ai_generated_response2",
    "gt_response": "expert_ground_truth_response2",
    "contexts": ["context3", "context4", ...]
  },
  ...
]
```

### Key Characteristics:
- ✅ **Ground truth required** - loads from `enhanced_ground_truths_complete.json` by query_id
- ✅ **Context-aware** - includes retrieved contexts for comprehensive analysis
- ✅ **RAGChecker CLI integration** - uses `ragchecker-cli` command for evaluation
- ✅ **Hallucination detection** - Specialized in detecting factual inconsistencies and hallucinations

### Dataset Creation Process (Reference-Based):
1. Load ground truth data from `enhanced_ground_truths_complete.json`
2. Loop through each approach (vector, cpg, comprehensive)
3. For each scenario:
   - Extract `user_query` → `query`
   - Extract `{approach}_ai_response` → `response`
   - Parse `{approach}_raw_results_json` → extract `contexts`
   - Lookup ground truth by `query_id` → `gt_response`
   - Skip scenarios with missing queries, responses, or ground truth
4. Create list of RAGChecker format dictionaries
5. Process each scenario individually through RAGChecker CLI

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

## RAGChecker CLI Integration

The reference-based evaluation uses individual RAGChecker CLI calls:

```bash
ragchecker-cli \
  --input_path scenario_input.json \
  --output_path scenario_output.json \
  --openai_api_key $OPENAI_API_KEY \
  --metrics precision recall f1
```

### Individual Scenario Processing:
- Each scenario is processed separately through the CLI
- Input: Single scenario JSON file
- Output: Individual evaluation result
- Aggregation: Results combined after all scenarios complete

## Evaluation Flow

### Reference-Free Flow:
```
Input JSON → Extract (question, answer, scenario_id) → Custom LLM Evaluation → Results
```

### Reference-Based Flow:
```
Input JSON + Ground Truth → Extract (query, response, gt_response, contexts) → RAGChecker CLI (per scenario) → Aggregate Results
```

## RAGChecker Metrics

### Reference-Based Metrics:
- **Precision**: Precision of factual claims in the response
- **Recall**: Recall of relevant facts from ground truth
- **F1**: Harmonic mean of precision and recall
- **Hallucination Score**: Detection of fabricated information
- **Factual Consistency**: Consistency with retrieved contexts

### Reference-Free Metrics:
- **Answer Informativeness**: Quality and depth of information provided
- **Answer Helpfulness**: Practical utility for the user
- **Answer Conciseness**: Appropriate balance of detail and brevity
- **Factual Consistency**: Internal logical consistency

## Dataset Structure Comparison

| Field | Reference-Free | Reference-Based | Source |
|-------|---------------|-----------------|--------|
| `question`/`query` | ✅ Required | ✅ Required | `user_query` |
| `answer`/`response` | ✅ Required | ✅ Required | `{approach}_ai_response` |
| `scenario_id` | ✅ Tracking | Not used | `query_id` |
| `gt_response` | ❌ Not used | ✅ Required | `enhanced_ground_truths_complete.json` |
| `contexts` | ❌ Not used | ✅ Required | `{approach}_raw_results_json` |

## Key Differences from Other Frameworks

1. **Hallucination Focus**: Specialized in detecting factual inconsistencies and hallucinations
2. **Context Integration**: Reference-based mode heavily uses retrieved contexts for verification
3. **Per-Scenario Processing**: CLI processes each scenario individually rather than batch processing
4. **Fact-Checking Approach**: Uses claim extraction and verification methodology
5. **Precision/Recall Metrics**: Traditional information retrieval metrics adapted for RAG evaluation

## Unique RAGChecker Features

1. **Claim Extraction**: Automatically extracts factual claims from responses
2. **Context Verification**: Verifies claims against retrieved contexts
3. **Hallucination Detection**: Identifies potentially fabricated information
4. **Source Attribution**: Tracks which contexts support which claims
5. **Fine-grained Analysis**: Detailed breakdown of factual accuracy

This structure allows RAGChecker to provide specialized hallucination detection and factual verification across different retrieval approaches, with particular strength in reference-based evaluation where ground truth and contexts enable comprehensive fact-checking.