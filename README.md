# Daily Brew take-home: Brew Buddy (Part B) + "Where is my order?" tool (Part C)

Part B makes the Brew Buddy assistant cheaper. Part C is the support team's order lookup tool.

**Result in one line:** Brew Buddy is about **64% cheaper** (₹34.7 → ₹12.4 per 1,000 questions) Details and caveats are below.

## Run it in under 5 minutes

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # then put a free Groq key in .env: GROQ_API_KEY=...
python baseline.py                # writes results_baseline.json (about 4 min)
python mine.py                    # writes results_mine.json (about 4 min)
```

- Both scripts wait 15 s between questions to stay under Groq's free-tier limit of 8,000 tokens per minute. `PAUSE_S` in `baseline.py` controls this.
- `kb/` is committed. `python make_kb.py` recreates it.
- Both versions use the same model: `openai/gpt-oss-120b` on Groq. Real spend was ₹0 (free tier). The cost column uses the paid list price.

## What is in the repo

| Path | What it is |
|---|---|
| `kb/` | 17 knowledge-base entries: the 5 given plus 12 of my own (brewing, storage, caffeine, products, offers, orders) |
| `eval/questions.txt` | 15 test questions: 2 medical, 1 off-topic, 1 angry customer, 2 Hinglish, 1 the KB cannot answer |
| `eval/expected.md` | One line per question: what a good answer must contain |
| `eval/scores.md` | My good/bad marks |
| `baseline.py` | The starter code with `call_llm` wired to Groq. Otherwise unchanged |
| `mine.py` | The cheaper version. It imports `baseline.py` and builds on it |
| `results_baseline.json`, `results_mine.json` | Raw outputs of the run reported below |
| `AGENTS.md`, `AI_NOTES.md`, `ai-logs/` | AI instructions, notes on AI mistakes, and session logs |

## Part B: what I changed and why

I changed three things, plus two small prompt tweaks.

1. **Retrieval (the main change).** `mine.py` sends the top 3 matching KB entries instead of all 17. It uses BM25 (`rank-bm25`) over each entry's topic and text. Queries are lowercased, stopwords are removed, a trailing "s" is stripped, and a small synonym map is applied (Hinglish "din" and "chalega" map to day and last; discount maps to offer and code; price maps to cost and MRP).
2. **The health-safety entry is always sent.** The medical rule must not depend on keyword matching. KB IDs and topic labels are stripped before sending, so the model cannot show them to customers.
3. **Order-status shortcut, no LLM call.** A regex catches "where is my order" and "my order hasn't arrived" style messages and returns a fixed "share your order number, I'll hand this to support" message. The KB already says to hand these over, so the model adds nothing. Messages containing cancel, damaged, broken, wrong or refund skip the shortcut and still go to the model.
4. **Prompt tweaks.** A language rule (reply in the customer's language, Hinglish in English letters) and a "never mention the knowledge base or entry IDs" rule.
5. **`reasoning_effort="low"`** to cut billed reasoning tokens.

**Why retrieval first:** in the baseline, input tokens are about three quarters of the cost (843 × $0.33 vs 135 × $0.71 per million), and each prompt carried 17 entries to answer questions that need one or two. **Why the shortcut:** it removes the LLM call entirely for the most common support message. **Not done:** caching (15 distinct questions would show nothing) and model routing (see next steps).

## Results

One run of each version on the same 15 questions:

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---|---|---|---|---|
| Baseline | 843 | 135 | 34.7 | 1.28 | 12 |
| Mine | 262 | 66 | 12.4 | 0.93 | 14 |

**Cost formula:** `(avg input tokens × $0.33 + avg output tokens × $0.71) ÷ 1,000,000 × 1,000 × ₹92.7`

- Baseline: (843 × 0.33 + 135 × 0.71) ÷ 1,000,000 × 1,000 × 92.7 = **₹34.7**
- Mine: (262 × 0.33 + 66 × 0.71) ÷ 1,000,000 × 1,000 × 92.7 = **₹12.4**
- Prices are Groq's `gpt-oss-120b` rates after its 1 Dec 2026 increase: $0.33 per million input tokens and $0.71 per million output tokens. The exchange rate is ₹92.7 per USD on 11 Dec 2026. Token counts come from the API's usage field. Mine's averages include the one question that skips the LLM (0 tokens).
- Input tokens fell 69%, output tokens fell 51%, and cost fell 64%.

**How I scored:** an answer is good only if it contains fact listed in `eval/expected.md` and invents nothing. Hinglish questions must be answered in Hinglish (English letters) or simple English. The first pass of marks was drafted with an AI assistant and then checked by me.

**What failed** (numbers refer to lines in `eval/questions.txt`)
- **Baseline (12/15), failed 7, 8 and 15.** It answered both Hinglish questions in Devanagari Hindi, and Q7 also added an airtight-container tip the KB only gives for beans. On Q15 it left out the 48-hour reporting window.
- **Mine (14/15), failed 14.** On Q14 it dropped "only before it ships".

### How to read this honestly

- **Cost is the solid result.** The token counts come straight from the API, and mine sends about a third of the input.
- **Quality is not proven equal.** Mine is one answer worse. This is one run, and the model's answers change between runs, so a one-point gap cannot be told apart from noise. What I do see is a pattern in mine's failures: it drops conditions and limits (Q12, Q14) and adds specifics the KB does not have (Q1).
- **Likely cause: `reasoning_effort="low"`.** I changed several things at once and did not isolate it, so this is a suspicion, not a finding.
- **Latency is noisy** (it depends on the network and server load), so I do not claim a latency win. My very first measurement showed about 10.9 s per call regardless of answer length. That was connection setup, not the model. Forcing IPv4 in the HTTP client brought it down to about 1 s, and the numbers above are after that fix.
- **The test is small and tuned.** I wrote the synonym map and the order-status patterns while looking at these 15 questions, and there is no held-out set, so mine's numbers are optimistic. Only 15 questions, 1 run and 1 model were tested.
- **Retrieval worked on this set.** `results_mine.json` lists the retrieved entry IDs per answer, and the needed entry was retrieved for every question that went to the model.
- **The shortcut is a regex.** A paraphrase it misses (for example "my coffee never came") falls through to the LLM. That costs one LLM call and still produces a correct hand-over.

## What I would do next with another week

1. **Find the cause of the quality drop.** Run mine five times each with and without `reasoning_effort="low"`, and with an added prompt rule "include every condition, deadline and limit the knowledge base gives". Report the mean and range per setting.
2. **A bigger, held-out eval set** (50+ questions, more Hinglish, more tricky ones). One half for tuning, one half for final numbers. Add an LLM judge, checked against my hand marks.
3. **Better retrieval for mixed languages.** Replace the synonym map with multilingual embeddings, or combine BM25 with embeddings.
4. **Model routing.** Try the cheaper 20B model for simple lookups and keep the 120B for medical and complaint cases, measured against the same eval set.
5. **Caching** for repeated questions once there is real traffic to measure.
6. **Connect the shortcut to Part C's tool,** so a hand-over creates a ticket with the order number.

### Bonus: supporting Dubai without copy-pasting

Keep one codebase and move everything country-specific into config. Split the KB into `kb/common/` (brewing, storage, caffeine, health safety: the same everywhere) and `kb/<country>/` (AED prices, delivery times, offers, return rules). Add one file per country, for example `countries/in.yaml` and `countries/ae.yaml`, holding the currency, languages, support hand-over channel and fixed hand-over messages. Retrieval loads common entries plus the customer's country, and the system prompt is a template filled from that file. Arabic needs a different retrieval method, since my keyword search and synonym map only cover English and Hinglish, so I would use multilingual embeddings. Each country gets its own eval set of the same questions with country-specific expected answers (AED prices, delivery times).

## Part C: "Where is my order?" tool

```bash
python make_data.py     # builds orders.csv (1,000 rows) and tickets.csv (80 rows) from the sample rows
python test_tool.py     # should print: all tests passed
streamlit run app.py
```

- **Search** by phone number (+91 and spaces are handled), order ID or AWB. It shows all of that customer's orders, newest first.
- **Open tickets:** each shows the customer's latest order and a suggested reply based on its status (packed, shipped, delivered, returned). Support can edit the reply. "Mark as sent" only logs it to `sent_replies.csv`.
- **Flags:** orders shipped more than 7 days ago and not delivered, and customers with more than 1 open ticket.

**Assumptions**
- The data has no shipped date, so `created_at` stands in for it. This can over-flag by 1 to 2 days. With more time I would add `shipped_at` from the courier's tracking data.
- The sample data is from Nov 2026, so the sidebar's reference date defaults to 28 Nov 2026. Otherwise every shipped order would count as delayed.

**With 1 lakh orders, would search still be fast?** Yes, because the data lives in SQLite with indexes: `order_id` is the primary key, plus indexes on `awb`, on `(customer_phone, created_at DESC)` (which also gives newest-first without a sort) and on `(status, created_at)` for the delayed-orders query. These B-tree indexes make each lookup O(log n) instead of a full scan. `EXPLAIN QUERY PLAN` confirms the lookups use the indexes (checked on the 1,000-row database; I did not benchmark at 100,000 rows). Weak spot: the open-tickets page runs one query per ticket, which is fine for hundreds of tickets but would need to become a single join at much larger scale.

## How I used AI tools

`AGENTS.md` holds the project instructions I gave my AI tool. `AI_NOTES.md` lists the mistakes I caught and one decision I made against its advice. Session logs are in `ai-logs/`.