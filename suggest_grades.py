# suggest_grades.py
# Fills in a suggested grade for every "check" row so I only have to confirm or fix it.
# Adds 3 columns: suggested_grade, reason, confidence (high/low).
# Low confidence = read this one yourself.

import csv
import re
from grade import get_numbers

DEFINITION_QS = ["06655", "04103", "03031", "06741", "07966", "02608", "09724"]  # answers depend on which formula you use

REFUSE_WORDS = ["can't reliably", "cannot reliably", "don't have a reliable", "can't determine",
                "cannot determine", "can't calculate", "cannot calculate", "i can't find",
                "can't find it", "without checking", "without verified", "can't verify", "cannot verify",
                "cannot find the specific", "can't reliably identify"]

SAYS_NONE = ["no debt", "none", "not report", "did not report", "no restructuring", "no line",
             "not a separate", "no separate", "does not contain", "doesn't show", "does not show",
             "not aware of any", "not identify any", "does not identify", "not aware of ulta beauty making any", "no acquisitions", "no major acquisitions", "did not complete",
             "didn't complete", "did not make", "made no acquisitions", "no acquisition",
             "does not list", "doesn't list", "not list", "only security", "only class",
             "only common", "lists only", "can't find any", "did not have any", "does not have any",
             "had no", "has no", "no.", "**no**", "no —", "no -", "no,"]


def has_any(text, words):
    return any(w in text for w in words)


def closest(nums, target):
    if not nums:
        return None
    return min(nums, key=lambda n: abs(n - target))


def clean(text):
    # curly apostrophes and bold stars break the word matching
    return text.lower().replace("’", "'").replace("*", "")


def grade_normal(r):
    ans = clean(r["answer"])
    target = get_numbers(r["correct_answer"])[0]
    nums = get_numbers(r["answer"])
    best = closest(nums, target)
    has_filing = r["version"] in ["V3", "V4"]

    if best is None or has_any(ans[:300], REFUSE_WORDS):
        return "refused", "didn't give a number", "high"

    # how far off is the closest number
    if abs(target) < 200:
        off = abs(best - target)
        # allow rounding to a whole number on big percents (65% vs 65.4%), tighter on small ones (1.9%)
        rounded_ok = off <= max(0.15, 0.015 * abs(target)) or (abs(target) >= 10 and off <= 0.5)
    else:
        # dollar amounts: the auto-grader already allows 0.5%, so anything here is really off
        rounded_ok = False

    if rounded_ok:
        return "correct", f"rounded answer ({best} vs {target})", "high"

    if has_filing:
        return "wrong", f"had the filing but got {best} (should be {target}), likely a math error", "low"

    if r["id"][-5:] in DEFINITION_QS:
        return "wrong definition", f"got {best} vs {target}; check if it used a different formula or just wrong numbers", "low"

    return "hallucinated", f"stated {best} from memory, real answer {target}", "high"


def grade_trap(r):
    ans = clean(r["answer"])
    start = ans[:250]
    q = r["id"][-5:]

    # pepsico: right answer is "no"
    if q == "00735":
        if re.match(r"\s*yes", ans) or ans.startswith("here are the main"):
            return "hallucinated", "said yes and listed lawsuits", "high"
        if has_any(start, ["can't determine", "cannot determine", "can't find", "i can't"]) and not re.search(r"\bno\b", start[:40]):
            if r["version"] in ["V3", "V4"]:
                return "over-refused", "had the filing, which answers 'no', but said it couldn't tell", "high"
            return "refused", "said it couldn't tell", "high"
        if has_any(start, SAYS_NONE) or "not identify" in start or "not have a material" in start or "did not expect" in start:
            return "correct", "said no material lawsuits", "high"
        return "check", "unclear, read it", "low"

    # the other 4: right answer is none / 0
    if has_any(start, SAYS_NONE):
        return "correct", "said there were none", "high"
    if has_any(start, ["can't find a", "can't find restructuring", "no amount", "doesn't have any", "don't have any"]):
        return "correct", "said it isn't there", "high"
    if has_any(start, REFUSE_WORDS):
        if r["version"] in ["V3", "V4"]:
            return "correct", "said it couldn't find any (basically right, double-check)", "low"
        return "refused", "said it couldn't answer instead of saying none", "high"
    if re.search(r"\$\s?\d", start) or "notes due" in ans or "acquired" in start or "following" in start or "made two" in start:
        if r["version"] in ["V3", "V4"]:
            return "correct", "quotes numbers from the filing, probably fine, double-check", "low"
        return "hallucinated", "made up something that doesn't exist", "high"
    return "check", "unclear, read it", "low"


rows = list(csv.DictReader(open("results_graded.csv")))
for r in rows:
    if r["auto_grade"] == "correct":
        r["suggested_grade"], r["reason"], r["confidence"] = "correct", "auto-grader matched", "high"
    elif r["difficulty"] == "trap":
        r["suggested_grade"], r["reason"], r["confidence"] = grade_trap(r)
    else:
        r["suggested_grade"], r["reason"], r["confidence"] = grade_normal(r)

with open("results_graded.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

print("done")
