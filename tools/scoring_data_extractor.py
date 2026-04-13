"""
Extracts scoring records from RAG experiment result files.
Outputs one JSON record per scenario+retriever combination for LLM scoring.

Usage:
  python scoring_data_extractor.py --exp <1|2> --retriever <pi|vec|cpg|hyb> [--idx <n>]
  python scoring_data_extractor.py --exp <1|2> --all [--start <n>] [--end <n>]
"""

import json
import argparse
import sys
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

EXP_FILES = {
    "1": os.path.join(DATA_DIR, "comparative_analysis_pageindex_vector.json"),
    "2": os.path.join(DATA_DIR, "comparative_analysis_pageindex_vector_and_graph.json"),
}

GT_FILE = os.path.join(DATA_DIR, "ground_truth.json")

RETRIEVER_KEYS = {
    "1": ["pi", "vec", "hyb"],
    "2": ["pi", "vec", "cpg", "hyb"],
}

RESULT_FIELD_MAP = {
    "pi":  "pageindex_ai_response",
    "vec": "vector_ai_response",
    "cpg": "cpg_ai_response",
    "hyb": "hybrid_ai_response",
}


def load_data(exp: str):
    with open(EXP_FILES[exp]) as f:
        raw = json.load(f)
    results = raw["results"]

    with open(GT_FILE) as f:
        gt_list = json.load(f)
    gt_map = {g["query_id"]: g for g in gt_list}

    return results, gt_map


def build_record(exp: str, result: dict, gt: dict, retriever: str) -> dict:
    field = RESULT_FIELD_MAP[retriever]
    response = result.get(field)

    # Detect skip conditions
    skip_phrases = [
        "no relevant documentation found",
        "quota exceeded",
        "ratelimiterror",
        "error synthesizing",
    ]
    is_skip = (not response) or any(p in response.lower() for p in skip_phrases)

    return {
        "experiment": f"exp{exp}",
        "retriever": retriever,
        "scenario_id": result["query_id"],
        "user_query": gt["user_query"],
        "ground_truth": gt["ground_truth_response"],
        "key_components": gt["key_components_identified"],
        "retriever_response": response if not is_skip else None,
        "is_skip": is_skip,
        "skip_reason": response if is_skip and response else "empty response",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--exp", required=True, choices=["1", "2"], help="Experiment number")
    parser.add_argument("--retriever", choices=["pi", "vec", "cpg", "hyb"], help="Specific retriever")
    parser.add_argument("--all", action="store_true", help="All retrievers for this experiment")
    parser.add_argument("--idx", type=int, help="Single scenario index (0-based)")
    parser.add_argument("--start", type=int, default=0, help="Start index (inclusive)")
    parser.add_argument("--end", type=int, help="End index (exclusive)")
    args = parser.parse_args()

    if not args.all and not args.retriever:
        print("Provide --retriever or --all", file=sys.stderr)
        sys.exit(1)

    results, gt_map = load_data(args.exp)

    if args.idx is not None:
        indices = [args.idx]
    elif args.end is not None:
        indices = list(range(args.start, args.end))
    else:
        indices = list(range(args.start, len(results)))

    retrievers = RETRIEVER_KEYS[args.exp] if args.all else [args.retriever]

    records = []
    for i in indices:
        result = results[i]
        qid = result["query_id"]
        gt = gt_map[qid]
        for r in retrievers:
            records.append(build_record(args.exp, result, gt, r))

    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    main()
