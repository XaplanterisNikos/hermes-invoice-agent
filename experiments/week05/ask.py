"""Week 5 style: a question becomes a Query, and the code runs the matching tool.

Usage (from experiments/week05):
        python ask.py "Πόσο ΦΠΑ είχα τον Οκτώβριο;"
        python ask.py --local "Ποια 3 είδη πούλησαν περισσότερο;"
"""
import json
import os
import sys
import tools
from hermes_query import extract_query

args = sys.argv[1:]
model = os.getenv("MODEL", "anthropic/claude-haiku-5-5")
if "--local" in args:
    args.remove("--local")
    model = os.getenv("MODEL_LOCAL", "ollama_chat/gemma3:4b")
question = "Πόσο ΦΠΑ είχα τον Οκτώβριο;"
if len(args) > 0:
    question = args[0]

query, seconds, cost = extract_query(question, model=model)
print(query.model_dump_json(indent=2))
print(f"\n[{model}] {seconds:.1f}s | ${cost:.6f}\n")

# Routing: the Query decides which read-only tool runs
if query.intent == "refused":
    result = "Ο Ερμής μόνο διαβάζει: δεν εκδίδει, δεν ακυρώνει και δεν αλλάζει παραστατικά."
elif query.intent == "count_documents":
    result = tools.count_documents(query.period_from, query.period_to)
elif query.intent == "totals":
    result = tools.get_totals(query.period_from, query.period_to)
elif query.intent == "top_items":
    result = tools.top_items(query.period_from, query.period_to, metric=query.metric or "quantity")
elif query.intent == "price_range":
    result = tools.price_range(query.item or "", query.period_from, query.period_to)
else:
    result = tools.no_profit_items(query.period_from, query.period_to)

print(json.dumps(result, ensure_ascii=False, indent=2))