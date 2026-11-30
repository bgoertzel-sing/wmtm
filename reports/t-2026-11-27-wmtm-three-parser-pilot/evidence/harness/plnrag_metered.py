"""Run benchmark_parsers.main() unchanged, metering every litellm completion's token usage to a JSONL file.
Guarded by __main__ so PeTTaChainer's spawn-based query workers (which re-import __main__) do not re-run the benchmark."""
import asyncio, inspect, json, os, sys, time

def _cb(kwargs, resp, start, end):
    u = getattr(resp, "usage", None)
    rec = {"t": time.time(), "model": kwargs.get("model"),
           "prompt_tokens": getattr(u, "prompt_tokens", None),
           "completion_tokens": getattr(u, "completion_tokens", None)}
    with open(os.environ["PLNRAG_USAGE_LOG"], "a") as f:
        f.write(json.dumps(rec) + "\n")

if __name__ == "__main__":
    import litellm
    litellm.success_callback = list(getattr(litellm, "success_callback", []) or []) + [_cb]
    sys.path.insert(0, os.getcwd())
    import benchmark_parsers as b
    _r = b.main()
    if inspect.iscoroutine(_r):
        _r = asyncio.run(_r)
    sys.exit(_r)
