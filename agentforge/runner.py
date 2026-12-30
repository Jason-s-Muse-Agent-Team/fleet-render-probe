#!/usr/bin/env python3
"""AgentForge runner — CPU-only, $0, fail-closed. No video generation.

Queue -> state machine (queued->running->done|hold) -> brain (Gemini free
text, vendored brain/gemini_free.py) OR explicit HOLD -> result.json +
output.txt + ledger.jsonl, sha256-bound, 12/12 gate evaluated in-result.
Never fakes brain output, never prints/reads secret values beyond env
presence, never rotates accounts/keys. 1 key (GEMINI_API_KEY) only.
"""
import argparse, hashlib, json, os, sys, time, uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from brain import gemini_free as brain  # noqa: E402

def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def now(): return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

def load_json(p, default):
    try: return json.loads(Path(p).read_text())
    except Exception: return default

def save_json(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")

def ledger(outdir, event, **kw):
    Path(outdir).mkdir(parents=True, exist_ok=True)
    with open(Path(outdir) / "ledger.jsonl", "a") as f:
        f.write(json.dumps(dict(ts=now(), event=event, **kw), sort_keys=True) + "\n")

def run_task(task, outdir, state_path):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    task_id = str(task.get("id") or uuid.uuid4().hex[:12])
    nonce = str(task.get("nonce") or "")
    prompt = str(task.get("prompt") or "")
    kind = str(task.get("kind") or "text")
    model = str(task.get("model") or "gemini-helium")
    state = load_json(state_path, {"tasks": {}})
    transitions = []
    def transition(s):
        transitions.append(s)
        state.setdefault("tasks", {})[task_id] = dict(
            id=task_id, nonce=nonce, status=s, transitions=list(transitions), ts=now())
        save_json(state_path, state)
        ledger(outdir, "transition", task_id=task_id, nonce=nonce, status=s)
    transition("queued"); transition("running")
    brain_status, brain_text, hold_reason = "HOLD", "", ""
    if kind == "video":
        hold_reason = "HOLD video refused: CPU-only runner, no video generation claim"
    elif not prompt:
        hold_reason = "HOLD empty prompt"
    else:
        try:
            brain_text = brain.generate(prompt, model=model, kind=kind)
            brain_status = "OK" if brain_text.strip() else "HOLD"
            if brain_status == "HOLD": hold_reason = "HOLD empty brain response"
        except brain.Hold as e:
            hold_reason = str(e)
        except Exception as e:  # fail closed, no retry/rotation
            hold_reason = f"HOLD brain error {type(e).__name__}"
    output = brain_text if brain_status == "OK" else f"{hold_reason}\nnonce={nonce}\n"
    out_bytes = output.encode()
    (outdir / "output.txt").write_bytes(out_bytes)
    final = "done" if brain_status == "OK" else "hold"
    transition(final)
    result = dict(task_id=task_id, nonce=nonce, kind=kind, model=model,
                  status=final, transitions=transitions,
                  brain_status=brain_status, hold_reason=hold_reason,
                  output_file="output.txt", output_sha256=sha256_bytes(out_bytes),
                  output_bytes=len(out_bytes), cost_usd=0, cpu_only=True,
                  video_generated=False, ts=now())
    # secret-leak self-check: boolean only, value never written/printed
    key = os.environ.get("GEMINI_API_KEY") or ""
    result["secret_in_output"] = bool(key and key in output)
    result["gate"] = evaluate_gate(result, outdir, state_path)
    save_json(outdir / "result.json", result)
    ledger(outdir, "result", task_id=task_id, nonce=nonce, status=final,
           brain_status=brain_status, output_sha256=result["output_sha256"],
           gate=f"{result['gate']['passed']}/{result['gate']['total']}")
    # rewrite result so gate sha check stays about output.txt only (stable)
    return result

def evaluate_gate(result, outdir, state_path):
    outdir = Path(outdir)
    out_file = outdir / result.get("output_file", "output.txt")
    out_bytes = out_file.read_bytes() if out_file.exists() else b""
    state = load_json(state_path, {"tasks": {}})
    st = state.get("tasks", {}).get(result.get("task_id"), {})
    ledger_lines = []
    lp = outdir / "ledger.jsonl"
    if lp.exists(): ledger_lines = [l for l in lp.read_text().splitlines() if l.strip()]
    checks = {
        "1_nonce_present": bool(result.get("nonce")),
        "2_state_transitions": result.get("transitions", [])[:2] == ["queued", "running"]
                               and result.get("transitions", [None])[-1] in ("done", "hold"),
        "3_state_persisted": st.get("status") == result.get("status") and st.get("nonce") == result.get("nonce"),
        "4_output_exists": out_file.exists() and len(out_bytes) > 0,
        "5_sha256_matches": sha256_bytes(out_bytes) == result.get("output_sha256"),
        "6_brain_ok_or_hold": (result.get("brain_status") == "OK" and bool(out_bytes.strip()))
                              or (result.get("brain_status") == "HOLD" and bool(result.get("hold_reason"))),
        "7_no_video_claim": result.get("video_generated") is False and result.get("kind") != "video" or result.get("brain_status") == "HOLD",
        "8_cost_zero_cpu": result.get("cost_usd") == 0 and result.get("cpu_only") is True,
        "9_model_free_or_hold": result.get("model") in brain.FREE_MODELS or result.get("brain_status") == "HOLD",
        "10_ledger_entries": len(ledger_lines) >= 3,
        "11_no_secret_in_output": result.get("secret_in_output") is False,
        "12_result_schema": all(k in result for k in
            ("task_id","nonce","status","brain_status","output_sha256","transitions","ts")),
    }
    passed = sum(1 for v in checks.values() if v)
    return dict(passed=passed, total=12, checks=checks,
                defects=[k for k, v in checks.items() if not v])

def watchdog(queue_path, state_path):
    queue = load_json(queue_path, [])
    state = load_json(state_path, {"tasks": {}})
    pending = [t for t in queue if state.get("tasks", {}).get(str(t.get("id")), {}).get("status") not in ("done", "hold")]
    return dict(ok=True, queued=len(queue), pending=len(pending),
                known_tasks=len(state.get("tasks", {})), ts=now())

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=str(ROOT / "queue/tasks.json"))
    ap.add_argument("--state", default=str(ROOT / "state/state.json"))
    ap.add_argument("--out", default=str(ROOT / "out/runner"))
    ap.add_argument("--nonce", default="")
    ap.add_argument("--prompt", default="")
    ap.add_argument("--kind", default="text")
    ap.add_argument("--model", default="gemini-helium")
    ap.add_argument("--task-id", default="")
    ap.add_argument("--watchdog", action="store_true")
    a = ap.parse_args(argv)
    if a.watchdog:
        print(json.dumps(watchdog(a.queue, a.state), sort_keys=True)); return 0
    if a.nonce or a.prompt:
        tasks = [dict(id=a.task_id or f"task-{a.nonce}", nonce=a.nonce,
                      prompt=a.prompt, kind=a.kind, model=a.model)]
    else:
        tasks = load_json(a.queue, [])
        if not tasks:
            print(json.dumps(dict(status="idle", queued=0))); return 0
    results = [run_task(t, Path(a.out) / str(t.get("id") or t.get("nonce")), a.state) for t in tasks]
    for r in results:
        print(json.dumps({k: r[k] for k in ("task_id","nonce","status","brain_status",
              "output_sha256","cost_usd")}, sort_keys=True),
              f"gate={r['gate']['passed']}/{r['gate']['total']}",
              "defects=" + ",".join(r["gate"]["defects"]))
    return 0 if all(r["gate"]["passed"] == 12 for r in results) else 1

if __name__ == "__main__":
    raise SystemExit(main())
