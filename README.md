# llm-hallucination-sec-filings
[README.md](https://github.com/user-attachments/files/36472781/README.md)
# LLM Hallucination Analysis on SEC Filings

**Status:** In progress. Pilot complete on Gemini; full run on 4 models underway.

## Question

How do prompt quality, question difficulty and AI thinking mode affect how often AI models make things up when answering finance questions?

## Why

Analysts are starting to use AI to pull numbers from company filings. Earlier research ([FinanceBench](https://arxiv.org/abs/2311.11944), 2023) found that GPT-4-Turbo with retrieval got most finance questions wrong or refused them. This project checks how today's models do, and which parts of a prompt actually reduce errors.

## Design

20 questions from the FinanceBench dataset, each with a verified answer from a company's 10-K.

**4 prompt versions.** Each one adds one thing, so any change in results can be tied to that thing.

| Version | What it adds | Example |
| --- | --- | --- |
| V1 Vague | Company, year, metric | "What was 3M's capex in 2018?" |
| V2 Specific | Exact fiscal year, units, formulas, rounding | "What was 3M's capital expenditure for fiscal year 2018, in USD millions?" |
| V3 Source | V2 + the relevant section of the 10-K | |
| V4 Guardrail | V3 + "Only use the text above. If the answer is not in the text, say you can't find it. Show your math." | |

**4 difficulty levels, 5 questions each.** Set before testing.

- Easy: pull one number
- Medium: one calculation
- Hard: multi-step formula
- Trap: the correct answer is "none" or "zero"

**2 thinking modes:** fast (thinking off or lowest) and thinking (high). Thinking mode runs on V1 and V4 only.

**4 models:** Gemini, Claude, GPT and DeepSeek, all called through their APIs.

Each answer is graded as correct, wrong, hallucinated, refused, or wrong period/definition.

## Pilot findings (Gemini, 2 questions)

These are early observations, not results.

- **A prompt that mentions a missing document causes refusals.** The original FinanceBench wording says things like "using the income statement." With no statement attached, Gemini refused to answer. V2 was rewritten to remove those phrases so each version changes only one thing.
- **The same prompt can get different answers on different runs.** Gemini refused one vague question in thinking mode on the first run, then answered it correctly on the second. Because of this, the full experiment will run each test more than once.
- **Response time is noisy.** One call took 214 seconds and the rest took 3 to 12, so time is not used as the main measure of thinking.

## Known limitations

- 20 questions is a small sample
- The filings are from 2015 to 2023, so models may recall answers from training instead of reading them
- Models handle thinking mode differently (Gemini can't turn it fully off; Claude decides how much to think on its own)
- One person grades the answers

## How to run

```
pip install openai anthropic google-genai python-dotenv
```

1. Copy `.env.example` to `.env` and add your API keys
2. In `run_tests.py`, set `MODELS_TO_RUN` to the models you have keys for
3. Run `python run_tests.py` (starts in dry-run mode, which prints prompts without calling any API)
4. Set `DRY_RUN = False` to collect answers into `results.csv`

## Files

- `run_tests.py`: sends each prompt version to each model and saves the answers
- `questions.csv`: the 20 questions, all prompt versions, verified answers and filing excerpts
- `results.csv`: model answers, ready for grading
- `.env.example`: template for API keys

## Credit

Questions, answers and filing excerpts come from [FinanceBench](https://github.com/patronus-ai/financebench) by Patronus AI (Islam et al., 2023), used under its CC BY-NC 4.0 license.
