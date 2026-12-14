# mine.py: baseline + retrieval + no-LLM handoff for order status.
import glob, json, re, time

from rank_bm25 import BM25Okapi

import baseline  # reuses its client, model, prompt and pause

TOP_K = 3
STOPWORDS = set("a an and any are at be can do does for how i if in is it me my of on or "
                "our the there this to we what with you your".split())
SYNONYMS = {"din": ["day"], "chalega": ["last"], "discount": ["offer", "code"],
            "price": ["cost", "mrp"]}

SYSTEM_PROMPT = baseline.SYSTEM_PROMPT.replace(
    "Never give medical advice.",
    "Never give medical advice.\n"
    "Reply in the customer's language and script. For Hinglish (Hindi typed in English "
    "letters), reply in Hinglish using English letters only.\n"
    "Never mention the knowledge base or entry IDs.",
)

ORDER_STATUS = re.compile(
    r"where.*\b(order|parcel|package)\b"
    r"|\border\b.*(not|n't|n’t).*(arrive|come|deliver|receive)"
    r"|\border\b.*\b(status|late|delayed|kahan)\b"
    r"|\b(track|status of)\b.*\border\b")
POLICY_WORDS = re.compile(r"cancel|damage|broken|wrong|refund")
HANDOFF = ("I'm sorry about the trouble with your order. Please share your order number "
           "and I'll hand this over to our support team.")


def tokenize(text):
    words = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s"):
            word = word[:-1]
        words += [word, *SYNONYMS.get(word, [])]
    return words


def load_entries():
    entries = []
    for path in sorted(glob.glob("kb/*")):
        with open(path, encoding="utf-8") as file:
            entries.append(dict(line.split(": ", 1)
                                for line in file.read().splitlines() if ": " in line))
    return entries


ENTRIES = load_entries()
INDEX = BM25Okapi([tokenize(f"{e['topic']} {e['text']}") for e in ENTRIES])


def is_order_status(question):
    q = question.lower()
    return bool(ORDER_STATUS.search(q)) and not POLICY_WORDS.search(q)


def retrieve(question):
    scores = INDEX.get_scores(tokenize(question))
    ranked = sorted(range(len(ENTRIES)), key=lambda i: scores[i], reverse=True)
    found = [ENTRIES[i] for i in ranked[:TOP_K] if scores[i] > 0]
    # the safety rule is always sent: it must not depend on keyword matching
    found += [e for e in ENTRIES if e["topic"] == "health-safety" and e not in found]
    return found


def call_llm(system, user):
    response = baseline.client.chat.completions.create(
        model=baseline.MODEL,
        reasoning_effort="low",  # fewer billed reasoning tokens
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
    )
    usage = response.usage
    return (response.choices[0].message.content,
            usage.prompt_tokens, usage.completion_tokens)


def answer(question):
    start = time.time()
    if is_order_status(question):
        text, tok_in, tok_out, ids = HANDOFF, 0, 0, []
    else:
        found = retrieve(question)
        ids = [e["id"] for e in found]
        kb = "\n".join(e["text"] for e in found)
        text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text, "retrieved": ids,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2)}


if __name__ == "__main__":
    with open("eval/questions.txt", encoding="utf-8") as file:
        questions = [q.strip() for q in file if q.strip()]
    results = []
    for number, question in enumerate(questions, start=1):
        if number > 1:
            time.sleep(baseline.PAUSE_S)
        results.append(answer(question))
        print(f"{number}/{len(questions)} done")
    with open("results_mine.json", "w", encoding="utf-8") as output:
        json.dump(results, output, indent=2, ensure_ascii=False)