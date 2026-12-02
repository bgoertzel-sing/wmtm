import os, json, litellm
key=[l.split("=",1)[1].strip().strip('"').strip("'") for l in open(os.path.expanduser("~/.config/wmtm/anthropic.env")) if l.startswith("ANTHROPIC_API_KEY=")][0]
pre=("Reference vocabulary line number %d: Agent Bearer Because PartOf LocatedIn Member. " * 1)
sysmsg="".join(pre % i for i in range(400))  # ~ 8k tokens
out={}
for route,kw in [("compat",dict(model="openai/claude-opus-5-5",api_base="https://api.anthropic.com/v1/")),
                 ("native",dict(model="anthropic/claude-opus-5-5"))]:
    for i in range(2):
        r=litellm.completion(api_key=key,max_tokens=5,messages=[{"role":"system","content":sysmsg},{"role":"user","content":"Say ok."}],
            cache_control_injection_points=[{"location":"message","role":"system"}],**kw)
        u=r.usage.model_dump() if hasattr(r.usage,"model_dump") else dict(r.usage)
        out[f"{route}{i}"]={k:u.get(k) for k in ["prompt_tokens","completion_tokens","cache_read_input_tokens","cache_creation_input_tokens","prompt_tokens_details"]}
        print(route,i,json.dumps(out[f"{route}{i}"],default=str)[:400],flush=True)
json.dump(out,open("/tmp/cacheprobe.json","w"),default=str,indent=1)
