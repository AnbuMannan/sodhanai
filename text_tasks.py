"""Ask Sarvam 105B short questions in Tamil. Each has one exact answer.

    python text_tasks.py          shows the cost only
    python text_tasks.py --go     runs the tasks
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from normaliser import _contains, normalise
from sarvam_api import ROOT, ApiError
from token_factory import CHAT_MODEL, MAX_REPLY_TOKENS, chat, chat_cost, is_answered

sys.stdout.reconfigure(encoding="utf-8")

WORKERS = 4  # the limit is 60 requests a minute
FORMATS = {
    "amount": "தொகையை இலக்கங்களில் மட்டும் எழுதுங்கள். உதாரணம்: 150000",
    "number": "விடையை இலக்கங்களில் மட்டும் எழுதுங்கள். உதாரணம்: 1500",
    "date": "தேதியை DD/MM/YYYY வடிவில் மட்டும் எழுதுங்கள். உதாரணம்: 25/08/2025",
    "time": "நேரத்தை 24 மணி நேர HH:MM வடிவில் மட்டும் எழுதுங்கள். உதாரணம்: 16:20",
    "place": "ஊரின் பெயரை மட்டும் எழுதுங்கள். உதாரணம்: மதுரை (மதுரையில் என்று எழுத வேண்டாம்)",
}


def make_prompt(task):
    return (f"செய்தியைப் படித்துக் கேள்விக்குப் பதில் சொல்லுங்கள்.\n\nசெய்தி: {task['message']}\n"
            f"கேள்வி: {task['question']}\n\n{FORMATS[task['kind']]}\n"
            "விளக்கம் வேண்டாம். பதிலை மட்டும் எழுதுங்கள்.")


def judge_reply(reply, answer):
    """"pass" = only the answer. "wordy" = right answer inside extra words. "fail" = wrong."""
    reply, answer = normalise(reply), normalise(answer)
    if reply.removesuffix(" ரூபாய்") == answer:
        return "pass"
    return "wordy" if _contains(reply, answer) else "fail"


def run_task(task):
    try:
        reply = chat(make_prompt(task)) or ""
    except ApiError as error:
        return {**task, "result": "error", "reply": str(error)}
    return {**task, "model": CHAT_MODEL, "reply": reply, "result": judge_reply(reply, task["answer"])}


def main():
    lines = (ROOT / "text_tasks.jsonl").read_text(encoding="utf-8").splitlines()
    tasks = [json.loads(line) for line in lines if line]
    new = [make_prompt(task) for task in tasks if not is_answered(make_prompt(task))]
    # Worst case: every letter is a token and every reply uses the full limit
    most = chat_cost(sum(map(len, new)), len(new) * MAX_REPLY_TOKENS)
    print(f"{len(tasks)} tasks on {CHAT_MODEL}: {len(tasks) - len(new)} already saved, "
          f"{len(new)} new API calls, at most about ₹{most:.2f} before GST")
    if "--go" not in sys.argv:
        return

    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(run_task, tasks))
    for r in results:
        print(f"{r['result'].upper()} {r['id']}: expected {r['answer']}, got {r['reply']}")
    print({name: sum(r["result"] == name for r in results) for name in ("pass", "wordy", "fail", "error")})
    if any(r["result"] == "error" for r in results):
        sys.exit("Some calls failed, so nothing was saved. Run it again: finished calls are free.")
    text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
    (ROOT / "results" / "text_tasks.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
