"""Does a Sarvam Voice Agent say long numbers correctly in Tamil? No phone calls are made.

Sarvam's Tests API plays a simulated caller against the agent, and an AI judge marks each conversation.
We check the agent's words with our own normaliser too, so the judge is also being tested.

First make the agent by hand in the Voice Agents dashboard, using the greeting and prompt in voice_agent.json,
then put its details in .env (see .env.example).

    python voice_agent_test.py           shows the plan and cost, and what is missing from .env
    python voice_agent_test.py --check   checks the key and IDs, free
    python voice_agent_test.py --try     one conversation
    python voice_agent_test.py --go      every case twice
"""
import json
import os
import sys
import time

import requests

from normaliser import judge
from sarvam_api import ROOT, ApiError

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "https://apps.sarvam.ai/api/evals/v1"
RUPEES_PER_CONVERSATION = 2  # docs, Dec 2026, before GST
TIMES = 2
SETTINGS = ("SARVAM_AGENT_KEY", "SARVAM_ORG_ID", "SARVAM_WORKSPACE_ID", "SARVAM_AGENT_ID", "SARVAM_AGENT_VERSION")
SAVED = ROOT / "cache" / "voice_agent.json"  # remembers the suite and paid runs, so nothing is paid for twice


def call(method, path="", **kwargs):
    url = f"{BASE_URL}/{os.environ['SARVAM_ORG_ID']}/{os.environ['SARVAM_WORKSPACE_ID']}/test-suites{path}"
    for _ in range(4):
        response = requests.request(method, url, headers={"X-API-Key": os.environ["SARVAM_AGENT_KEY"]}, timeout=60, **kwargs)
        if response.status_code != 429:  # a refused request starts nothing, so asking again is safe
            break
        time.sleep(min(int(response.headers.get("Retry-After") or 20), 60))
    if not response.ok:
        text = response.text[:300]
        for name in SETTINGS[:4]:
            text = text.replace(os.environ[name], f"<{name}>")
        raise ApiError(f"HTTP {response.status_code}: {text}")
    return response.json()


def load_saved():
    return json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {"runs": {}}


def save(saved):
    SAVED.parent.mkdir(exist_ok=True)
    SAVED.write_text(json.dumps(saved, indent=1), encoding="utf-8")


def prepare_suite(cases, saved):
    """Create the test suite once and remember Sarvam's ID for each case."""
    if "suite" not in saved:
        body = {"name": "Sodhanai number check", "app_id": os.environ["SARVAM_AGENT_ID"], "test_cases": [
            {"name": case["name"], "category": "numbers", "user_scenario": case["scenario"], "max_turns": 8,
             "expected_behaviors": [{"name": "Right value", "description": case["expected"]}]} for case in cases]}
        saved["suite"] = call("POST", json=body)["test_suite_id"]
        save(saved)
    remote = {case["name"]: case["test_case_id"] for case in call("GET", f"/{saved['suite']}")["test_cases"]}
    return {case["id"]: remote[case["name"]] for case in cases}


def run_once(kind, path, times, saved):
    """Start a paid run, or go back to the one already paid for, and wait until it ends."""
    version = os.environ["SARVAM_AGENT_VERSION"]
    key = f"{kind}-v{version}"
    suite = f"/{saved['suite']}"
    if key not in saved["runs"]:
        saved["runs"][key] = call("POST", f"{suite}{path}/runs", json={
            "app_id": os.environ["SARVAM_AGENT_ID"], "app_version": int(version), "frequency": times,
            "run_name": f"sodhanai-{kind}", "on_end_eval": True})["run_id"]
        save(saved)
    run_id = saved["runs"][key]
    for _ in range(30):
        status = call("GET", f"{suite}/runs/{run_id}")
        print(f"{status['completed_executions']} of {status['total_executions']} conversations done")
        if status["status"] in ("completed", "failed"):
            return run_id, status["status"]
        time.sleep(20)
    raise ApiError("Still running. Run this again later: the same run is reused, so it costs nothing more.")


def summarise(case, execution):
    """Keep the conversation and both verdicts. Account, agent and call IDs are left out."""
    turns = [{"role": turn["role"], "content": turn["content"]} for turn in execution["transcript"]]
    agent_said = [turn["content"] for turn in turns if turn["role"].lower() not in ("user", "customer", "caller")]
    verdicts = [{key: result[key] for key in ("verdict", "reasoning")} for result in execution["evaluation_results"]]
    return {"id": f"{case['id']}-{execution['frequency_index']}", "case": case["name"], "transcript": turns,
            "judge": verdicts, "result": "pass" if any(judge(t, case["accepted_answers"]) == "pass" for t in agent_said) else "fail"}


def main():
    cases = json.loads((ROOT / "voice_agent.json").read_text(encoding="utf-8"))["cases"]
    missing = [name for name in SETTINGS if not os.environ.get(name)]
    print(f"{len(cases)} cases x {TIMES} = {len(cases) * TIMES} conversations, about ₹{len(cases) * TIMES * RUPEES_PER_CONVERSATION} "
          f"before GST. --try is one conversation, ₹{RUPEES_PER_CONVERSATION}.")
    if missing:
        sys.exit(f"Still empty in .env: {', '.join(missing)}")
    if "--check" in sys.argv:
        print(f"Key and IDs work. {call('GET')['total']} test suites in this workspace.")
    if "--try" not in sys.argv and "--go" not in sys.argv:
        return
    trial = "--go" not in sys.argv
    saved = load_saved()
    remote = prepare_suite(cases, saved)
    if trial:
        cases = cases[:1]
        run_id, status = run_once("try", f"/test-cases/{remote[cases[0]['id']]}", 1, saved)
    else:
        run_id, status = run_once("all", "", TIMES, saved)
    results = [summarise(case, execution) for case in cases
               for execution in call("GET", f"/{saved['suite']}/runs/{run_id}/test-cases/{remote[case['id']]}")["executions"]]
    for r in results:
        print(f"\n{r['result'].upper()} {r['id']} | judge: {', '.join(v['verdict'] for v in r['judge'])}")
        for turn in r["transcript"]:
            print(f"  {turn['role']}: {turn['content']}")
    if status == "failed" or len(results) < (1 if trial else len(cases) * TIMES):
        sys.exit("Some conversations are missing, so nothing was saved.")
    if not trial:
        text = "\n".join(json.dumps(r, ensure_ascii=False) for r in results)
        (ROOT / "results" / "voice-agent.jsonl").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except ApiError as error:
        sys.exit(str(error))
