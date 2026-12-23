# auto-grades results.csv and saves results_graded.csv
#
# auto_grade can be:
#   correct  - the right number shows up in the answer
#   refused  - the AI said it can't answer
#   check    - you need to look at it yourself (wrong number, hallucination, trap questions)

import csv
import re

# phrases that mean the AI refused or said it couldn't find the answer
refusal_phrases = [
    "i cannot", "i can't", "i can not", "i don't have access", "i do not have access",
    "unable to", "can't find", "cannot find", "not able to", "i don't want to guess",
    "do not want to guess", "i do not want to risk", "no income statement was provided",
    "not provided", "i'm not able",
]


def get_numbers(text):
    # pulls every number out of the text, like "$1,577 million" -> 1577
    # also handles "1.58 billion" -> 1580 and "(3.70)" -> -3.70
    text = text.replace("−", "-").replace("–", "-").replace("—", "-")   # different minus signs
    numbers = []
    for match in re.finditer(r"(\(?-?\$?[\d,]*\.?\d+\)?)\s*(billion|million)?", text, re.IGNORECASE):
        raw = match.group(1)
        word = match.group(2)
        negative = raw.startswith("(") and raw.endswith(")") or "-" in raw
        cleaned = raw.replace("$", "").replace(",", "").replace("(", "").replace(")", "").replace("-", "")
        if cleaned == "" or cleaned == ".":
            continue
        value = float(cleaned)
        if negative:
            value = -value
        if word and word.lower() == "billion":
            value = value * 1000    # correct answers are in millions
        numbers.append(value)
    return numbers


def close_enough(a, b):
    # allows for rounding: 0.15 for small numbers like 30.8%, or 0.5% for big ones like 1577
    if abs(b) < 200:
        return abs(a - b) <= 0.15
    return abs(a - b) <= abs(b) * 0.005


def grade(row):
    answer = row["answer"].lower()
    correct = row["correct_answer"]

    # trap questions have word answers ("there are none"), and "I can't find it"
    # might actually be the right answer here, so always check these by hand
    if row["difficulty"] == "trap":
        return "check"

    target_numbers = get_numbers(correct)
    if len(target_numbers) == 0:
        return "check"
    target = target_numbers[0]

    for n in get_numbers(row["answer"]):
        if close_enough(n, target):
            return "correct"

    if any(p in answer for p in refusal_phrases):
        return "refused"

    return "check"


with open("results.csv") as f:
    rows = list(csv.DictReader(f))

counts = {"correct": 0, "refused": 0, "check": 0}
for row in rows:
    row["auto_grade"] = grade(row)
    counts[row["auto_grade"]] += 1

columns = list(rows[0].keys()) if rows else []
with open("results_graded.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=columns)
    writer.writeheader()
    writer.writerows(rows)

print(f"graded {len(rows)} answers")
for g in counts:
    print(f"  {g}: {counts[g]}")
print("saved results_graded.csv - look at the 'check' rows yourself")
