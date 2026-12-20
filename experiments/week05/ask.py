"""Week 5 style: a question becomes a Query, the code runs the matching tool,
and the model explains the result in plain Greek.

Usage (from experiments/week05):
        python ask.py "Πόσο ΦΠΑ είχα τον Οκτώβριο;"
        python ask.py --local "Ποια 3 είδη πούλησαν περισσότερο;"
"""
import json
import os
import sys
from hermes_query import extract_query, run_tool, explain

args = sys.argv[1:]
model = os.getenv("MODEL", "anthropic/claude-haiku-5-5")
if "--local" in args:
    args.remove("--local")
    model = os.getenv("MODEL_LOCAL", "ollama_chat/gemma3:4b")
question = "Πόσο ΦΠΑ είχα τον Οκτώβριο;"
if len(args) > 0:
    question = args[0]

# 1. Question -> Query (LLM)
query, seconds, cost = extract_query(question, model=model)
print(query.model_dump_json(indent=2))

# 2. Query -> numbers (code, no LLM)
result = run_tool(query)
print(json.dumps(result, ensure_ascii=False, indent=2))

# 3. Numbers -> answer in plain Greek (LLM)
answer, seconds2, cost2 = explain(question, result, model=model)
print("\n" + answer)
print(f"\n[{model}] {seconds + seconds2:.1f}s | ${cost + cost2:.6f}")