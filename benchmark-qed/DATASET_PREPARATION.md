# BenchmarkQED Dataset Preparation

This document explains how datasets are prepared for BenchmarkQED evaluation in both reference-free and reference-based modes.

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
- ✅ **No ground truth needed** - evaluates answer quality using LLM judges
- ✅ **Simple structure** - just question-answer pairs with scenario IDs
- ✅ **Custom metrics available**:
  - `response_completeness` - How complete the response is in addressing the question
  - `response_clarity` - Clarity and understandability of the response
  - `response_relevance` - Relevance of the response to the question
  - `response_accuracy` - Perceived accuracy based on internal consistency

### Dataset Creation Process (Reference-Free):
1. Loop through each approach (vector, cpg, comprehensive)
2. For each scenario:
   - Extract `user_query` → `question`
   - Extract `{approach}_ai_response` → `answer`
   - Extract `query_id` → `scenario_id`
   - Skip scenarios with missing queries or responses
3. Create list of question-answer dictionaries

## Reference-Based Evaluation Dataset

For each approach, creates separate reference and generated datasets:

### Reference Dataset (Ground Truth):
```python
[
  {
    "question_id": "scenario_01",
    "question": "query1",
    "answer": "expert_ground_truth_response1"
  },
  ...
]
```

### Generated Dataset (AI Responses):
```python
[
  {
    "question_id": "scenario_01", 
    "question": "query1",
    "answer": "ai_generated_response1"
  },
  ...
]
```

### Key Characteristics:
- ✅ **Ground truth required** - loads from `enhanced_ground_truths_complete.json` by query_id
- ✅ **Paired datasets** - reference and generated answers for same questions
- ✅ **BenchmarkQED CLI integration** - uses `benchmark-qed autoe reference-scores` command
- ✅ **LLM-based scoring** - GPT-4 judges compare generated vs reference answers

### Dataset Creation Process (Reference-Based):
1. Load ground truth data from `enhanced_ground_truths_complete.json`
2. Loop through each approach (vector, cpg, comprehensive)
3. For each scenario:
   - Extract `user_query` → `question`
   - Extract `{approach}_ai_response` → generated answer
   - Lookup ground truth by `query_id` → reference answer
   - Skip scenarios with missing queries, responses, or ground truth
4. Create separate reference and generated JSON files
5. Create BenchmarkQED configuration file
6. Run BenchmarkQED CLI tool

## BenchmarkQED Configuration

Creates a YAML configuration file for each approach:

```yaml
## Input Configuration
reference:
  name: reference_{approach}
  answer_base_path: input/reference_{approach}.json

generated:
  - name: generated_{approach}
    answer_base_path: input/generated_{approach}.json

## Scoring Configuration
score_min: 1
score_max: 10
trials: 4

## LLM Configuration
llm_config: 
  model: gpt-4o-2024-08-06
  auth_type: api_key
  api_key: ${OPENAI_API_KEY}
  llm_provider: openai.chat
  concurrent_requests: 4

prompts_config:
  user_prompt: prompts/reference_user_prompt.txt
  system_prompt: prompts/reference_system_prompt.txt
```

## Workspace Structure

BenchmarkQED requires a specific workspace structure:

```
/tmp/benchmark_workspace/{approach}/
├── settings.yaml                    # Configuration file
├── .env                            # Environment variables
├── input/
│   ├── reference_{approach}.json   # Ground truth answers
│   └── generated_{approach}.json   # AI generated answers
├── prompts/                        # Optional custom prompts
└── results.json                    # Output file
```

## Evaluation Flow

### Reference-Free Flow:
```
Input JSON → Extract (question, answer, scenario_id) → Custom LLM Evaluation → Results
```

### Reference-Based Flow:
```
Input JSON + Ground Truth → Create Reference/Generated Pairs → BenchmarkQED Config → CLI Execution → Results
```

## CLI Command

The reference-based evaluation uses the BenchmarkQED CLI:

```bash
benchmark-qed autoe reference-scores settings.yaml results.json --no-print-model-usage
```

## Dataset Structure Comparison

| Field | Reference-Free | Reference-Based | Source |
|-------|---------------|-----------------|--------|
| `question` | ✅ Required | ✅ Required | `user_query` |
| `answer` | ✅ Required | Split into ref/gen | `{approach}_ai_response` + ground truth |
| `scenario_id` | ✅ Tracking | `question_id` | `query_id` |
| Ground Truth | ❌ Not used | ✅ Reference dataset | `enhanced_ground_truths_complete.json` |

## Key Differences from RAGAS

1. **No Context Usage**: BenchmarkQED focuses on question-answer evaluation, not retrieval context
2. **LLM Judge Based**: Uses GPT-4 as judge rather than semantic similarity metrics  
3. **CLI Tool**: Reference-based mode uses external CLI tool with workspace setup
4. **Score Range**: Typically uses 1-10 scoring scale rather than 0-1
5. **Separate Files**: Reference and generated answers stored in separate JSON files

This structure allows BenchmarkQED to provide LLM-judge based evaluation comparing generated responses against expert ground truth responses across different retrieval approaches.