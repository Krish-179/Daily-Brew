# AGENTS.md

Take-home for a made-up coffee brand, Daily Brew. Two parts:

- Part B: make the Brew Buddy support bot cheaper without making answers worse, and measure it (baseline vs mine).
- Part C: a small internal tool so support can look up orders and answer "where is my order" tickets.

I have to be able to explain every line, so keep the code short and boring. No clever abstractions.

## Files

- `kb/`: knowledge base, one entry per file (made by `make_kb.py`)
- `eval/questions.txt`: 15 questions, one per line, no numbering (`baseline.py` reads every non-empty line)
- `eval/expected.md`: what a good answer contains
- `baseline.py`: the assignment's starter, `call_llm` wired to Groq
- `mine.py`: the cheaper version, imports `baseline.py`
- `results_baseline.json`, `results_mine.json`: raw outputs, don't edit by hand
- `make_data.py`, `tool.py`, `app.py`, `test_tool.py`: Part C

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add GROQ_API_KEY
python baseline.py          # ~4 min, it pauses 15 s between questions
python mine.py
python make_data.py && python test_tool.py && streamlit run app.py
```

## Rules

- Both versions use the same model (`openai/gpt-oss-120b` on Groq) so the comparison is fair.
- `baseline.py` stays the starter. I only touched `call_llm`, the pause between questions, SDK retries (off, they hide latency), utf-8 output and forcing IPv4. New behaviour goes in `mine.py`.
- Token counts come from the API usage field, never estimated.
- Cost = (avg input × $0.33 + avg output × $0.71) / 1,000,000 × 1,000 × 92.7. Check Groq's current price before using it.
- Answers come only from `kb/`. If it's not there, say you're not sure and offer the support team. Never give medical advice. The health entry is always sent.
- Hinglish gets Hinglish in English letters, no Devanagari.
- Secrets go in `.env` only. Don't commit `.env`, `.venv/`, `__pycache__/`, `*.db` or `sent_replies.csv`.

## Don't

- Don't change `questions.txt` or `expected.md` after looking at results.
- Don't hand-edit results files. Rerun the script.
- Don't tune synonyms or regexes on the test questions without saying so in the README.
- Don't let the order-status shortcut catch cancel, damaged, wrong, broken or refund messages. Those need the KB.
- Don't wire up real sending in Part C. "Mark as sent" only logs.
- Don't add a dependency without adding it to `requirements.txt`.

## Part C assumptions

- The data has no shipped date, so `created_at` stands in for it. Delayed = shipped and older than 7 days.
- The reference date defaults to 2026-11-28 because the sample data is from Nov 2026.