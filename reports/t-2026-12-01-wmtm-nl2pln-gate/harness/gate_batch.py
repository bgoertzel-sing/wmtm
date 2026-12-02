"""NL2PLN gate harness, BATCH mode (review 1 finding 3): one nl2pln call per note via the same path as
PLN-RAG NL2PLNParser.parse_batch (sentences=[all sentences of the note]). Full usage dict logged (cache read/write).
Priced at published Opus 5.5 rates USD 4/20 per M. Note text is read from a private scratch file and never written out.
Original header: NL2PLN gate harness (t-2026-12-01-wmtm-nl2pln-gate). Built on plnrag_metered_v3 (957ee71ac86b).
Run with cwd = plnrag dir and its .venv. Args: <in.jsonl> <outdir> <cap_usd>.
Changes vs the stock wrapper (Fable's review): ChatAdapter JSON fallback off; reply without `reasoning`
is accepted (filled empty, counted); statements inside ``` fences are unwrapped; dspy cache on;
vocabulary card passed through the `context` input. Every call is metered; hard cap stops the run."""
import json, os, re, sys, time
import dspy, litellm
import dspy.adapters.chat_adapter as _ca

STATS = {"missing_reasoning": 0, "fence_unwrapped": 0}
_orig_init = _ca.ChatAdapter.__init__
def _init(self, *a, **k):
    k["use_json_adapter_fallback"] = False
    _orig_init(self, *a, **k)
_ca.ChatAdapter.__init__ = _init
_orig_parse = _ca.ChatAdapter.parse
def _parse(self, signature, completion):
    try:
        return _orig_parse(self, signature, completion)
    except Exception:
        if "reasoning" in signature.output_fields and "[[ ## reasoning ## ]]" not in completion:
            STATS["missing_reasoning"] += 1
            sig2 = signature.delete("reasoning")
            out = _orig_parse(self, sig2, completion)
            out["reasoning"] = ""
            return out
        raise
_ca.ChatAdapter.parse = _parse

def unfence(xs):
    out = []
    for x in xs or []:
        if "```" in x:
            STATS["fence_unwrapped"] += 1
            x = re.sub(r"```[a-z]*", "", x)
        out += [l.strip() for l in x.split("\n") if l.strip()] if "```" not in x and x.count("\n") else [x.strip()]
    return [x for x in out if x]

IN, OUT, CAP = sys.argv[1], sys.argv[2], float(sys.argv[3])
os.makedirs(OUT, exist_ok=True)
USAGE = os.path.join(OUT, "usage.jsonl")
def spent():
    s = 0.0
    if os.path.exists(USAGE):
        for l in open(USAGE):
            d = json.loads(l)
            if "prompt_tokens" in d:
                s += (d["prompt_tokens"] or 0) * 4e-6 + (d["completion_tokens"] or 0) * 20e-6
    return s
def usd(d):
    """Same pricing as spent() in this script (4e-6/20e-6 per token, no cache terms)."""
    return (d.get("prompt_tokens") or 0) * 4e-6 + (d.get("completion_tokens") or 0) * 20e-6
TASK_RUNS = "/srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/runs"
def spent_task():
    """Cumulative spend over every usage.jsonl of this task (all runs), not just this run (review 3, finding 5)."""
    import glob
    fs = set(glob.glob(TASK_RUNS + "/*/usage.jsonl")) | ({USAGE} if os.path.exists(USAGE) else set())
    return sum(usd(json.loads(l)) for f in fs for l in open(f) if l.strip() and "prompt_tokens" in l)
def _cb(kwargs, resp, start, end):
    u = getattr(resp, "usage", None)
    with open(USAGE, "a") as f:
        f.write(json.dumps({"t": time.time(), "model": kwargs.get("model"),
            "prompt_tokens": getattr(u, "prompt_tokens", None),
            "completion_tokens": getattr(u, "completion_tokens", None),
            "usage_raw": (u.model_dump() if hasattr(u, "model_dump") else dict(u or {}))}, default=str) + "\n")
litellm.success_callback = list(litellm.success_callback or []) + [_cb]

key = None
for l in open(os.path.expanduser("~/.config/wmtm/anthropic.env")):
    if l.startswith("ANTHROPIC_API_KEY="):
        key = l.split("=", 1)[1].strip().strip('"').strip("'")
assert key, "no key"
lm = dspy.LM("openai/claude-opus-5-5", api_key=key, base_url="https://api.anthropic.com/v1/",
             cache=True, max_tokens=8000)
lm.kwargs.pop("temperature", None)  # endpoint rejects temperature for this model (canary 1, 19:36)
from nl2pln import NL2PLNModule, pln_spec
m = NL2PLNModule(); m.load("data/simba_all.json"); m.set_lm(lm)
VOCAB = [l.rstrip("\n") for l in open(os.environ["VOCAB_FILE"]) if l.strip()][1:]
context = ["Use these predicate heads (name {arity: count} | examples) when they fit:"] + VOCAB

import hashlib
rows = [json.loads(l) for l in open(IN) if l.strip()]
docs = {}
for r in rows: docs.setdefault(r["doc"], []).append(r)
with open(os.path.join(OUT, "parses.jsonl"), "a") as f:
    for doc, rs in docs.items():
        if spent_task() + 0.6 > CAP:
            f.write(json.dumps({"doc": doc, "cap_stop": True, "spent": spent()}) + "\n"); break
        t0 = time.time(); err = None; st = q = []; reasoning = None; n0 = sum(1 for _ in open(USAGE)) if os.path.exists(USAGE) else 0
        try:
            res = m.nl2pln(sentences=[r["text"].strip() for r in rs], context=context, pln_spec=pln_spec)
            st, q, reasoning = unfence(res.statements), unfence(res.queries), getattr(res, "reasoning", None)
        except Exception as e:
            err = repr(e)[:400]
        f.write(json.dumps({"doc": doc, "ids": [r["id"] for r in rs], "text_sha256": [hashlib.sha256(r["text"].encode()).hexdigest() for r in rs],
            "statements": st, "queries": q, "reasoning_len": len(reasoning or ""), "error": err,
            "secs": round(time.time() - t0, 1), "usage_rows": [n0, sum(1 for _ in open(USAGE)) if os.path.exists(USAGE) else 0],
            "spent_after": round(spent(), 6)}) + "\n"); f.flush()
json.dump({"stats": STATS, "spent": spent(), "spent_task": spent_task(), "cap_usd": CAP, "rates": "4e-6/20e-6"}, open(os.path.join(OUT, "run_meta.json"), "w"))
print("done", STATS, round(spent(), 4))
