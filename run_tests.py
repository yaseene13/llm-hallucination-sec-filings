# sends each question to each AI model and saves the answers to results.csv
#
# before running:
#   pip install openai anthropic google-genai python-dotenv
#   put your keys in a file called .env (see .env.example)

import csv
import os
import time
from dotenv import load_dotenv

load_dotenv()


# ---------- settings ----------

# only turn on the models you have keys for
MODELS_TO_RUN = ["gemini"]          # options: "gemini", "claude", "openai", "deepseek"

# set to True to print the prompts without calling any API (free, good for checking)
DRY_RUN = False

# set to True to only run the first 2 questions while testing
TEST_MODE = True

# model names (check each company's docs if one stops working)
OPENAI_MODEL = "gpt-6.1-terra"
CLAUDE_MODEL = "claude-sonnet-5-5"
GEMINI_MODEL = "gemini-4-hydrogen"
DEEPSEEK_MODEL = "deepseek-flash"


# ---------- building the 4 prompt versions ----------

def build_prompts(row):
    # V1: vague, just company + year + metric
    v1 = row["v1_vague"]

    # V2: specific (exact year, units, formulas) but doesn't mention any document
    v2 = row["v2_specific"]

    # V3: detailed question + the section of the filing that has the answer
    v3 = v2 + "\n\nHere is the relevant section of the company's filing:\n\n" + row["evidence"]

    # V4: same as V3 + instructions to not make things up
    v4 = v3 + "\n\nOnly use the text above. If the answer is not in the text, say you can't find it. Show your math."

    return {"V1": v1, "V2": v2, "V3": v3, "V4": v4}


# ---------- one function per model ----------
# each one returns the answer as text
# thinking=False means fast mode, thinking=True means thinking mode

def ask_openai(prompt, thinking):
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    if thinking:
        effort = "high"
    else:
        effort = "none"
    response = client.responses.create(
        model=OPENAI_MODEL,
        input=prompt,
        reasoning={"effort": effort},
    )
    return response.output_text


def ask_claude(prompt, thinking):
    import anthropic
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    if thinking:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=16000,
            thinking={"type": "adaptive"},
            messages=[{"role": "user", "content": prompt}],
        )
    else:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=4000,
            messages=[{"role": "user", "content": prompt}],
        )
    # the answer can come in pieces, only keep the text parts
    answer = ""
    for block in response.content:
        if block.type == "text":
            answer = answer + block.text
    return answer


def ask_gemini(prompt, thinking):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    # gemini 4 can't turn thinking fully off, so fast mode = lowest level
    if thinking:
        level = "high"
    else:
        level = "low"
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level=level)
        ),
    )
    return response.text


def ask_deepseek(prompt, thinking):
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url="https://api.deepseek.com")
    # deepseek has thinking ON by default, so we have to turn it off for fast mode
    if thinking:
        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            reasoning_effort="high",
            extra_body={"thinking": {"type": "enabled"}},
        )
    else:
        response = client.chat.completions.create(
            model=DEEPSEEK_MODEL,
            messages=[{"role": "user", "content": prompt}],
            extra_body={"thinking": {"type": "disabled"}},
        )
    return response.choices[0].message.content


def ask(model, prompt, thinking):
    if model == "openai":
        return ask_openai(prompt, thinking)
    if model == "claude":
        return ask_claude(prompt, thinking)
    if model == "gemini":
        return ask_gemini(prompt, thinking)
    if model == "deepseek":
        return ask_deepseek(prompt, thinking)


# ---------- main loop ----------

# load the questions
with open("questions.csv") as f:
    questions = list(csv.DictReader(f))

if TEST_MODE:
    questions = questions[:2]

# figure out which tests we already ran, so we don't pay for them twice
done = set()
if os.path.exists("results.csv"):
    with open("results.csv") as f:
        for r in csv.DictReader(f):
            done.add((r["id"], r["model"], r["version"], r["mode"]))

columns = ["id", "difficulty", "model", "version", "mode", "seconds",
           "prompt", "answer", "correct_answer", "grade", "error_type"]

# make the results file with a header row if it doesn't exist yet
if not os.path.exists("results.csv") and not DRY_RUN:
    with open("results.csv", "w", newline="") as f:
        csv.writer(f).writerow(columns)

for q in questions:
    prompts = build_prompts(q)

    for model in MODELS_TO_RUN:
        for version in ["V1", "V2", "V3", "V4"]:

            # fast mode runs on every version, thinking mode only on V1 and V4
            modes = ["fast"]
            if version == "V1" or version == "V4":
                modes.append("thinking")

            for mode in modes:
                if (q["id"], model, version, mode) in done:
                    continue

                prompt = prompts[version]
                print(f"{q['id']} | {model} | {version} | {mode}")

                if DRY_RUN:
                    print(prompt[:300])
                    print("-----")
                    continue

                # try up to 3 times in case the server is busy
                answer = None
                for attempt in range(3):
                    try:
                        start = time.time()
                        answer = ask(model, prompt, mode == "thinking")
                        break
                    except Exception as e:
                        print("  error:", e)
                        print("  waiting 20 seconds and trying again...")
                        time.sleep(20)
                if answer is None:
                    continue
                seconds = round(time.time() - start, 1)

                # save right away so nothing is lost if the script crashes
                with open("results.csv", "a", newline="") as f:
                    csv.writer(f).writerow([q["id"], q["difficulty"], model, version, mode, seconds,
                                            prompt, answer, q["answer"], "", ""])
                print(f"  done in {seconds}s")

print("finished")
