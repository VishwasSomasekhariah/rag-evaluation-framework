#!/usr/bin/env python3
import json

# Read ground_truth.json
with open('ground_truth.json', 'r') as f:
    ground_truth = json.load(f)

# Read comparative_analysis.json
with open('properly_fixed_comparative_analysis_20251022_144033.json', 'r') as f:
    comparative_data = json.load(f)

# Extract the results array
comparative_analysis = comparative_data['results']

# Create a dictionary for quick lookup of comparative analysis by query_id
comp_dict = {item['query_id']: item for item in comparative_analysis}

# Build the sanity check data
sanity_check = []

for gt_item in ground_truth:
    query_id = gt_item['query_id']

    # Find matching comparative analysis entry
    comp_item = comp_dict.get(query_id)

    if comp_item:
        sanity_entry = {
            'query_id': query_id,
            'user_query': gt_item['user_query'],
            'ground_truth_response': gt_item['ground_truth_response'],
            'vector_ai_response': comp_item.get('vector_ai_response', ''),
            'cpg_ai_response': comp_item.get('cpg_ai_response', ''),
            'hybrid_ai_response': comp_item.get('hybrid_ai_response', '')
        }
        sanity_check.append(sanity_entry)
    else:
        # If no matching comparative analysis, include with empty responses
        sanity_entry = {
            'query_id': query_id,
            'user_query': gt_item['user_query'],
            'ground_truth_response': gt_item['ground_truth_response'],
            'vector_ai_response': '',
            'cpg_ai_response': '',
            'hybrid_ai_response': ''
        }
        sanity_check.append(sanity_entry)

# Write to sanity_check.json
with open('sanity_check.json', 'w') as f:
    json.dump(sanity_check, f, indent=4)

print(f"Created sanity_check.json with {len(sanity_check)} entries")
