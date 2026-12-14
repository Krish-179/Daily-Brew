# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob, time, json, httpx

from dotenv import load_dotenv
from groq import Groq

load_dotenv()  # reads GROQ_API_KEY from .env
# max_retries=0: a silent SDK retry would be counted as model latency
client = Groq(max_retries=0, http_client=httpx.Client(
    transport=httpx.HTTPTransport(local_address="0.0.0.0")))  # forces IPv4

MODEL = "openai/gpt-oss-120b"
PAUSE_S = 15  # keeps us under the free tier's tokens-per-minute cap


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}
"""


def call_llm(system, user):
    """Returns: (answer_text, input_tokens, output_tokens)."""
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    usage = response.usage
    return (response.choices[0].message.content,
            usage.prompt_tokens, usage.completion_tokens)


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2)}


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = []
    for number, question in enumerate(questions, start=1):
        if number > 1:
            time.sleep(PAUSE_S)  # outside answer(), so not in latency
        results.append(answer(question))
        print(f"{number}/{len(questions)} done")
    with open("results_baseline.json", "w", encoding="utf-8") as output:
        json.dump(results, output, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")