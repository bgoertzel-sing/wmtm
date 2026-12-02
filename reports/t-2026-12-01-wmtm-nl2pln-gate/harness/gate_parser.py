"""Review 2 harness: the ORDERED path. Calls PLN-RAG parsers/canonical_pln_parser.py CanonicalPLNParser.parse_batch
unmodified (its _build_parser_inputs_batch known-predicates hook, canonicalisation, filters, post-filter hook all run).
Harness-only changes: (a) the parser's LM is swapped after construction for the native Anthropic route with provider
prompt caching (litellm cache_control_injection_points on the system message), because the OpenAI-compatible route
returns no cache fields (runs/cacheprobe.json); (b) ChatAdapter JSON fallback off and missing-reasoning reply accepted
(as gate_batch.py). Every call is metered with the full usage dict; hard cap. Note text never written out.
Args: <in.jsonl|CANARY> <outdir> <cap_usd>. cwd = plnrag dir, its .venv."""
import json, os, sys, time, hashlib
import dspy, litellm
import dspy.adapters.chat_adapter as _ca
STATS = {"missing_reasoning": 0}
_oi = _ca.ChatAdapter.__init__
def _init(self, *a, **k):
    k["use_json_adapter_fallback"] = False; _oi(self, *a, **k)
_ca.ChatAdapter.__init__ = _init
_op = _ca.ChatAdapter.parse
def _parse(self, signature, completion):
    try: return _op(self, signature, completion)
    except Exception:
        if "reasoning" in signature.output_fields and "[[ ## reasoning ## ]]" not in completion:
            STATS["missing_reasoning"] += 1
            out = _op(self, signature.delete("reasoning"), completion); out["reasoning"] = ""; return out
        raise
_ca.ChatAdapter.parse = _parse
IN, OUT, CAP = sys.argv[1], sys.argv[2], float(sys.argv[3])
os.makedirs(OUT, exist_ok=True); USAGE = os.path.join(OUT, "usage.jsonl")
def usd(u):
    p = u.get("prompt_tokens") or 0; c = u.get("completion_tokens") or 0
    cr = u.get("cache_read_input_tokens") or 0; cw = u.get("cache_creation_input_tokens") or 0
    return (p - cr - cw) * 4e-6 + cr * 0.2e-6 + cw * 5e-6 + c * 20e-6
def spent():
    return sum(usd(json.loads(l)) for l in open(USAGE)) if os.path.exists(USAGE) else 0.0
TASK_RUNS = "/srv/hive-evidence/t-2026-12-01-wmtm-nl2pln-gate/runs"
def spent_task():
    """Cumulative spend over every usage.jsonl of this task (all runs), not just this run (review 3, finding 5)."""
    import glob
    fs = set(glob.glob(TASK_RUNS + "/*/usage.jsonl")) | ({USAGE} if os.path.exists(USAGE) else set())
    return sum(usd(json.loads(l)) for f in fs for l in open(f) if l.strip() and "prompt_tokens" in l)
def _cb(kwargs, resp, start, end):
    u = getattr(resp, "usage", None); raw = u.model_dump() if hasattr(u, "model_dump") else dict(u or {})
    with open(USAGE, "a") as f:
        f.write(json.dumps({"t": time.time(), "model": kwargs.get("model"), "prompt_tokens": raw.get("prompt_tokens"),
            "completion_tokens": raw.get("completion_tokens"), "cache_read_input_tokens": raw.get("cache_read_input_tokens"),
            "cache_creation_input_tokens": raw.get("cache_creation_input_tokens"), "usage_raw": raw}, default=str) + "\n")
litellm.success_callback = list(litellm.success_callback or []) + [_cb]
key = [l.split("=", 1)[1].strip().strip('"').strip("'") for l in open(os.path.expanduser("~/.config/wmtm/anthropic.env")) if l.startswith("ANTHROPIC_API_KEY=")][0]
os.environ.setdefault("OPENAI_API_KEY", "unused-replaced-below")
from parsers.canonical_pln_parser import CanonicalPLNParser
P = CanonicalPLNParser()
lm = dspy.LM("anthropic/claude-opus-5-5", api_key=key, cache=False, max_tokens=8000,
             cache_control_injection_points=[{"location": "message", "role": "system"}])
lm.kwargs.pop("temperature", None)
P._module.set_lm(lm)
VOCAB = [l.rstrip("\n") for l in open(os.environ["VOCAB_FILE"]) if l.strip()][1:]
context = ["Use these predicate heads when they fit; each line gives name, arity counts and examples:"] + VOCAB
# record what the hook actually passes as preferred heads (no LM call)
_, prep_ctx = P._build_parser_inputs_batch(["x"], context, is_query=False, concepts=[])
json.dump({"extracted_predicates": P._extract_context_predicates(context), "hint_lines": prep_ctx[len(context):]},
          open(os.path.join(OUT, "hook_inputs.json"), "w"), indent=1)
if IN == "CANARY":
    docs = {"canary": [{"id": "canary.s01", "text": "Grace is a person."}]}
else:
    docs = {}
    for l in open(IN):
        if l.strip(): r = json.loads(l); docs.setdefault(r["doc"], []).append(r)
with open(os.path.join(OUT, "parses.jsonl"), "a") as f:
    for doc, rs in docs.items():
        if spent_task() + 0.6 > CAP:
            f.write(json.dumps({"doc": doc, "cap_stop": True, "spent": spent()}) + "\n"); break
        t0 = time.time(); n0 = sum(1 for _ in open(USAGE)) if os.path.exists(USAGE) else 0; err = None; st = q = []
        try:
            res = P.parse_batch([r["text"] for r in rs], context); st, q = res.statements, res.queries
        except Exception as e: err = repr(e)[:400]
        f.write(json.dumps({"doc": doc, "ids": [r["id"] for r in rs],
            "text_sha256": [hashlib.sha256(r["text"].encode()).hexdigest() for r in rs], "statements": st, "queries": q,
            "error": err, "secs": round(time.time() - t0, 1),
            "usage_rows": [n0, sum(1 for _ in open(USAGE)) if os.path.exists(USAGE) else 0], "spent_after": round(spent(), 6)}) + "\n"); f.flush()
json.dump({"stats": STATS, "spent": spent(), "spent_task": spent_task(), "cap_usd": CAP, "rates": "in 4, cache read 0.2, cache write 5, out 20 USD/M"}, open(os.path.join(OUT, "run_meta.json"), "w"))
print("done", STATS, round(spent(), 4))
