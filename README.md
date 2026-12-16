[README.md](https://github.com/user-attachments/files/36472857/README.md)
# LLM Hallucination Analysis on SEC Filings

**Status:** In progress. Pilot complete on Gemini; full run on 4 models underway.

## Question

How do prompt quality, question difficulty and AI thinking mode affect how often AI models make things up when answering finance questions?

## Why I'm doing this

I'm an economics senior at Binghamton University with a minor in Digital and Data Studies, and I want to work as an analyst. I've been fascinated by AI for a while, and I also evaluate AI outputs as part of my job at Handshake. What I enjoy most is finding trends and spotting where things don't add up, and this project started as an idea that tickled my brain: how often does AI get finance numbers wrong, and why?

Analysts are starting to use AI to pull numbers from company filings. In 2023 the [FinanceBench](https://arxiv.org/abs/2311.11944) paper found GPT-4-Turbo with retrieval got most finance questions wrong or refused them. I wanted to see how today's models do, and which parts of a prompt actually cut down on errors.

## Design

I picked 20 questions from the FinanceBench dataset, each with a verified answer from a company's 10-K.

I wrote 4 versions of each question. Each version adds one thing, so if results change I know what caused it.

| Version | What it adds | Example |
| --- | --- | --- |
| V1 Vague | Company, year, metric | "What was 3M's capex in 2018?" |
| V2 Specific | Exact fiscal year, units, formulas, rounding | "What was 3M's capital expenditure for fiscal year 2018, in USD millions?" |
| V3 Source | V2 + the relevant section of the 10-K | |
| V4 Guardrail | V3 + "Only use the text above. If the answer is not in the text, say you can't find it. Show your math." | |

I sorted the questions into 4 difficulty levels (5 each) before running anything:

- Easy: pull one number
- Medium: one calculation
- Hard: multi-step formula
- Trap: the correct answer is "none" or "zero"

I also test 2 thinking modes: fast (thinking off or lowest) and thinking (high). Thinking mode only runs on V1 and V4.

The models are Gemini, Claude, GPT and DeepSeek, all called through their APIs.

I grade each answer as correct, wrong, hallucinated, refused, or wrong period/definition.

## Pilot findings (Gemini, 2 questions)

Only a few answers so far, so these are early notes.

- My first version of V2 used the original FinanceBench wording, which says things like "using the income statement." There was no statement attached, so Gemini refused to answer. I rewrote V2 to take those phrases out, so each version only changes one thing.
- The same prompt gave different answers on different runs. Gemini refused one vague question in thinking mode the first time, then answered it correctly the next time. Because of that, I'm going to run each test more than once.
- Response time jumps around a lot. One call took 214 seconds and the rest took 3 to 12, so I'm not using time as the main measure of thinking.

## Known limitations

- 20 questions is a small sample
- The filings are from 2015 to 2023, so models may recall answers from training instead of reading them
- Models handle thinking mode differently (Gemini can't turn it fully off; Claude decides how much to think on its own)
- I'm the only one grading the answers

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
