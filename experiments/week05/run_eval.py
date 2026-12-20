"""
Week 5 style eval for Hermes: runs the golden set and gives a score.
"""
import json
import os
import sys
from hermes_query import extract_query


def option(name, default):
    """Read a command-line option such as --prompt v1, or return the default."""
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


prompt = option("--prompt", "v2")
model = option("--model", os.getenv("MODEL", "anthropic/claude-haiku-5-5"))
repeat = int(option("--repeat", "1"))
cases = json.load(open("eval_cases.json", encoding="utf-8"))
fields = ["intent", "period_from", "period_to"]

passed = 0
total = 0
total_seconds = 0.0
total_cost = 0.0

print(f"prompt {prompt} | {model} | {len(cases)} δοκιμές x {repeat}\n")
for case in cases:
    for _ in range(repeat):
        query, seconds, cost = extract_query(case["question"], model=model, prompt=prompt)
        total_seconds += seconds
        total_cost += cost
        marks = []
        for field in fields:
            expected = case[field]
            actual = getattr(query, field)
            if actual is not None and field != "intent":
                actual = actual.isoformat()   # dates are compared as "YYYY-MM-DD" text
            total += 1
            if actual == expected:
                passed += 1
                marks.append("✓")
            else:
                marks.append(f"✗({actual})")
        print(f"{case['question'][:45]:<46} " + "  ".join(marks))

score = passed / total * 100
print(f"\nΣΚΟΡ: {passed}/{total} = {score:.0f}% | {total_seconds:.1f}s | ${total_cost:.4f}")