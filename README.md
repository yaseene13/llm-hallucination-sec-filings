[README.md](https://github.com/user-attachments/files/36741069/README.md)
# LLM Hallucination Analysis on SEC Filings

**Status:** Complete (December 2026). 1,080 answers collected and graded.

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

The models are Claude (Sonnet 5.5), GPT (6.1) and DeepSeek (Flash), all called through their APIs. Every test runs 3 times, which comes to 1,080 answers. I ran an early pilot on Gemini but left it out of the full run because the API needed a $50 prepay.

A script auto-grades the number questions (`grade.py`). A second script suggests a grade for everything it can't match (`suggest_grades.py`), and I check those by hand. The grades are:

- correct
- wrong definition: used a different formula or period
- wrong: had the filing but made a math error
- hallucinated: stated a number or fact that isn't real
- refused: said it couldn't answer
- over-refused: had what it needed but still said it couldn't answer

## Results

**Main finding: giving the model the filing matters far more than how you word the question.** With nothing but their memory, GPT and DeepSeek made up an answer more than 1 in 3 times. With the filing pasted in, made-up answers dropped to about zero for all three models.

Accuracy on the number questions (traps not included):

| | V1 Vague | V2 Specific | V3 Source | V4 Guardrail |
| --- | --- | --- | --- | --- |
| Claude | 79% | 84% | 100% | 100% |
| DeepSeek | 64% | 67% | 100% | 100% |
| GPT | 46% | 47% | 100% | 99% |

Share of all answers that were hallucinated:

| | V1 Vague | V2 Specific | V3/V4 with filing |
| --- | --- | --- | --- |
| Claude | 5% | 3% | 0% |
| GPT | 36% | 42% | 0% |
| DeepSeek | 36% | 35% | 0% |

What I found:

- **Making the question more specific barely helped.** Accuracy rose only a few points for each model, and GPT and DeepSeek made up answers just as often.
- **The models get things wrong in different ways.** When Claude didn't know, it usually said so or used a different formula. GPT and DeepSeek gave confident, specific numbers that were wrong, and often a different wrong number on each run (for example, 3M's capex came back anywhere from $1.5B to $1.84B).
- **Trap questions caught the most made-up answers.** When the real answer was "none," GPT and DeepSeek invented restructuring costs ($28M to $88M), bond listings and acquisitions that don't exist. With the filing included, they mostly got these right.
- **Thinking mode helped on vague prompts.** Accuracy went from 49% to 59%, mostly from GPT (36% to 51%) and DeepSeek (53% to 67%). This goes against my Gemini pilot, where thinking mode caused a refusal.
- **The guardrail had side effects.** "Only use the text" made a few answers say "I can't tell" when the filing clearly said no. "Show your math" made some models do pointless math, like counting how many times a word appears.
- **Some misses aren't hallucinations.** On multi-step questions (days payable outstanding, cash conversion cycle) the models often used a different but reasonable formula. I count those separately. Many inputs the models "remembered" turned out to be made up, so most misses on these questions still count as hallucinations.
- **GPT was the slowest.** Answers averaged 23 seconds, compared with about 4 to 5 for the others. In thinking mode on vague prompts, it often took over 100 seconds.

- **One trap question didn't work on vague prompts.** The vague PepsiCo question asked about "major lawsuits," so models listed real-world cases instead of what the 10-K calls material. I count those as wrong definition, not hallucination.
- **One model talked itself out of a hallucination.** On the Ulta question, DeepSeek started naming acquisitions, kept correcting itself ("No... No..."), and ended at the right answer: none.

How I graded: a script made the first pass. Then every answer it wasn't sure about was reviewed one by one with help from Claude, plus a spot-check of 30 it was sure about. The review agreed with 28 of the 30 spot-checks, and with 80% of the script's guesses overall. Most of the changes were "wrong definition" guesses that turned out to use made-up inputs.

What this means: better prompts alone won't fix hallucination in finance. The model needs the actual document, and a model that says "I'm not sure" is safer than one that guesses.

## Pilot findings (Gemini, 2 questions)

Only a few answers so far, so these are early notes.

- My first version of V2 used the original FinanceBench wording, which says things like "using the income statement." There was no statement attached, so Gemini refused to answer. I rewrote V2 to take those phrases out, so each version only changes one thing.
- The same prompt gave different answers on different runs. Gemini refused one vague question in thinking mode the first time, then answered it correctly the next time. Because of that, I'm going to run each test more than once.
- Response time jumps around a lot. One call took 214 seconds and the rest took 3 to 12, so I'm not using time as the main measure of thinking.

## Known limitations

- 20 questions is a small sample
- The filings are from 2015 to 2023, so models may recall answers from training instead of reading them
- Models handle thinking mode differently (Gemini can't turn it fully off; Claude decides how much to think on its own)
- I'm the only one grading the answers, and the first pass of grades came from a script
- It's one version of each model, and results could change with newer versions

## How to run

```
pip install openai anthropic google-genai python-dotenv
```

1. Copy `.env.example` to `.env` and add your API keys
2. In `run_tests.py`, set `MODELS_TO_RUN` to the models you have keys for
3. Run `python run_tests.py` (starts in dry-run mode, which prints prompts without calling any API)
4. Set `DRY_RUN = False` to collect answers into `results.csv`
5. Run `python grade.py`, then `python suggest_grades.py`, to make `results_graded.csv`

## Files

- `run_tests.py`: sends each prompt version to each model and saves the answers
- `questions.csv`: the 20 questions, all prompt versions, verified answers and filing excerpts
- `results.csv`: raw model answers (1,080 rows)
- `grade.py`: auto-grades the answers that match the verified number
- `suggest_grades.py`: suggests a grade for everything else
- `results_graded.csv`: answers with auto grades, suggested grades and my final grades
- `.env.example`: template for API keys

## Credit

Questions, answers and filing excerpts come from [FinanceBench](https://github.com/patronus-ai/financebench) by Patronus AI (Islam et al., 2023), used under its CC BY-NC 4.0 license.
