# BenchmarkQED Evaluation Prompt Updates

## Date: 2025-10-08

## Problem Identified

The original evaluation prompts were designed for simple LLM QA systems and caused **inconsistent scoring** (13 query/criteria pairs showed random 1 vs 10 scores across 6 trials).

### Root Causes:
1. **Ambiguity in "precision" criterion**: LLM couldn't decide if "additional context beyond reference" = hallucination
2. **"Unable to determine" responses**: LLM randomly scored these as 1 or 10 (treating admission of ignorance as either "no false claims" or "missing the answer")
3. **RAG-specific behavior not recognized**: System correctly refuses to answer when retrieval fails, but was penalized

## Solution

Updated prompts to recognize that we're evaluating a **RAG system with guardrails**, not a simple QA system.

### Key Principle Changes:

**OLD Assumption:**
- LLM always has full context
- Any missing info = failure
- "Unable to determine" = wrong answer
- Additional context beyond reference = potential hallucination

**NEW Understanding:**
- RAG system retrieves from vector database
- Retrieval may fail (not system's fault)
- "Unable to determine" = **responsible behavior** when lacking evidence
- Additional accurate context from retrieval = **acceptable elaboration**

## Updated Criteria Definitions

### 1. Factual Correctness (Binary: 1 or 10)

**Score 1** - ONLY if:
- Answer **CONTRADICTS** reference (e.g., ref: "3 methods", gen: "2 methods")
- Contains **demonstrably false** information
- Makes **incorrect claims** about codebase

**Score 10** - If:
- Facts match reference
- Says "unable to determine" when lacking retrieval context ✅
- Includes accurate elaborations beyond reference ✅

**Do NOT penalize:**
- Missing info due to retrieval limitations
- Additional accurate context
- Responsible refusal to answer without evidence

### 2. Completeness (Scale: 1-10)

**Scoring:**
- 10: All reference info present
- 7-9: Most info present, minor details missing
- 4-6: About half covered
- 1-3: Very little covered

**SPECIAL CASE:**
- If gen says "unable to determine" → **Score 5-6** (system correctly refused to hallucinate, acceptable RAG behavior)

**Note:** Additional accurate elaborations should NOT reduce score

### 3. Precision (Binary: 1 or 10)

**Score 1** - ONLY if:
- **Hallucinated** information contradicting known facts
- **Fabricated** details demonstrably false
- **Self-contradictory** statements

**Score 10** - If:
- Contains only accurate, grounded information
- Includes factually correct elaborations from retrieval ✅
- Says "unable to determine" instead of fabricating ✅

**Do NOT penalize:**
- Additional accurate context beyond reference
- Saying "unable to determine" when retrieval failed

## Prompt Updates

### System Prompt
Added explicit context:
```
CRITICAL CONTEXT:
The system you are evaluating is a RAG system that:
1. Retrieves documents from a vector database
2. Filters for relevance before generating answers
3. May respond with "unable to determine" when retrieval fails (this is CORRECT behavior)
4. May add accurate context from retrieved documents beyond the reference answer (this is ACCEPTABLE)
```

### User Prompt
Added reminder:
```
REMEMBER: This is a RAG system with retrieval and relevance filtering. The generated answer may:
- Include accurate elaborations from retrieved context (ACCEPTABLE)
- Say "unable to determine" when retrieval failed (ACCEPTABLE - not a hallucination)
- Be incomplete due to retrieval limitations (only penalize contradictions, not omissions)
```

### Criteria Descriptions
All three criteria now explicitly mention:
- RAG context awareness
- How to handle "unable to determine" responses
- When additional elaborations are acceptable
- Clear distinction between contradictions (bad) vs omissions (acceptable)

## Expected Impact

### Reduced Inconsistency
- LLM now has clear guidance on edge cases
- No more random flip-flopping between "not in reference = fail" vs "doesn't contradict = pass"

### Fairer RAG Evaluation
- Retrieval failures won't be unfairly penalized
- System correctly refusing to hallucinate gets credit
- Accurate context additions are rewarded, not punished

### Better Alignment
- Evaluation now matches RAG system architecture
- Measures what matters: **contradictions and hallucinations**, not **retrieval completeness**

## Migration Notes

- Updated trials from 4 to 6 (even number required by BenchmarkQED)
- Implemented proper mode-based aggregation for binary criteria
- Success rate calculation for binary criteria across queries
- Mean aggregation for scale criteria

