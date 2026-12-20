"""
Hermes-  Συνομιλία με μνήμη. Εμφανίζει τον αριθμό των tokens και το κόστος σε κάθε γύρο συνομιλίας.

Usage:  python chat_hermes.py                          (full history, you type)
        python chat_hermes.py --auto                   (questions from conversation.txt)
        python chat_hermes.py --auto --strategy window
        python chat_hermes.py --auto --strategy summary
        python chat_hermes.py --auto --store query     (what goes in the history: query | text | both)
        python chat_hermes.py --budget 0.001           (stops when the cost passes the limit)
        python chat_hermes.py --local                  (local model)
Type «τέλος» to exit.
"""
import sys
from hermes_memory import (MODEL, MODEL_LOCAL, SYSTEM, wrap, extract_query, run_tool,
                           explain, remember, window, summarize, option)

strategy = option(sys.argv, "--strategy", "full")
store = option(sys.argv, "--store", "both")
budget = float(option(sys.argv, "--budget", "0.10"))
auto = "--auto" in sys.argv
model = MODEL_LOCAL if "--local" in sys.argv else MODEL
lines = open("conversation.txt", encoding="utf-8").read().splitlines() if auto else []

history = [SYSTEM]
total = 0.0
turn = 0
print(f"Στρατηγική: {strategy} | ιστορικό: {store} | μοντέλο: {model} | όριο ${budget}\n")

while True:
    if auto:
        if not lines:
            break
        question = lines.pop(0)
        print("Εσύ:", question)
    else:
        question = input("Εσύ: ")
        if question == "τέλος":
            break

    # 1. Memory + new question -> Query (LLM). The question joins the history only after the turn
    past = window(history, 6) if strategy == "window" else history
    messages = past + [wrap(question)]
    query, n1, s1 = extract_query(messages, model)

    # 2. Query -> numbers (code, no LLM)
    result = run_tool(query)

    # 3. Numbers -> answer (LLM, without history)
    answer, n2, s2 = explain(question, query, result, model)

    remember(history, question, query, answer, store)
    if strategy == "summary" and len(history) > 9:
        history, summary_cost = summarize(history, model)
        total += summary_cost
        print("   (τα παλιά μηνύματα έγιναν σύνοψη)")

    turn += 1
    total += n1["cost"] + n2["cost"]
    print("   Query:", query.model_dump_json())
    print("Ερμής:", answer)
    print(f"   [γύρος {turn}] extract: είσοδος {n1['input']} έξοδος {n1['output']} | "
          f"explain: είσοδος {n2['input']} έξοδος {n2['output']} | "
          f"${n1['cost'] + n2['cost']:.5f} | σύνολο ${total:.5f} | "
          f"στάλθηκαν {len(messages)} μηνύματα | {s1 + s2:.1f}s\n")
    if total > budget:
        print(f"Σταματώ: το κόστος ${total:.4f} ξεπέρασε το όριο ${budget}.")
        break