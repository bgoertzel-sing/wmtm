"""Same replay as replay_sti.py, with two repeated computations stored. The WMTM checkout is not changed.
1. SentenceTransformer.encode: kept on disk by the EXACT call (texts in order + arguments + versions). Clock ticks used inside
   the call are stored and repeated on a hit, so the counter clock advances the same.
2. The bridge's _tokenize: kept in memory by text; the same set object is returned, so its iteration order is the same.
   A stored set that a caller changed is an error (checked at the end).
Usage: fast_replay.py CACHE_DIR <replay arguments>. Trust it only after cmp with an unwrapped run."""
import collections, hashlib, os, pickle, runpy, sys, time
sys.path.insert(0, os.getcwd())
import numpy, sentence_transformers, torch
from tools.memgen import replay as rp
cache = sys.argv[1]; os.makedirs(cache, exist_ok=True)
ST = sentence_transformers.SentenceTransformer
orig_encode, n, toks = ST.encode, collections.Counter(), {}
VER = (sentence_transformers.__version__, torch.__version__, numpy.__version__, os.environ.get("HF_HOME"))

def encode(self, sentences, **kw):
    key = hashlib.sha256(repr((VER, torch.get_num_threads(), sentences, sorted(kw.items()))).encode()).hexdigest()
    p = os.path.join(cache, key + ".pkl")
    if os.path.exists(p):
        with open(p, "rb") as f:
            out, k = pickle.load(f)
        for _ in range(k):
            time.time()
        n["hit"] += 1
        return out
    c0 = rp._CLOCK[0]
    out = orig_encode(self, sentences, **kw)
    k = round((rp._CLOCK[0] - c0) / 0.001)
    tmp = f"{p}.{os.getpid()}.tmp"          # two replays may write the same key side by side
    with open(tmp, "wb") as f:
        pickle.dump((out, k), f)
    os.replace(tmp, p)
    n["miss"] += 1; n["ticks"] += k
    return out
ST.encode = encode
inner = rp.replay

def replay(recs, plants=None, topic=""):
    import wmtm.recall_bridge as rb
    cls = [c for c in vars(rb).values() if isinstance(c, type) and "_tokenize" in vars(c)]
    assert len(cls) == 1, cls
    raw = cls[0]._tokenize
    def tok(text):
        v = toks.get(text)
        if v is None:
            v = toks[text] = raw(text)
        return v
    cls[0]._tokenize = staticmethod(tok)
    out = inner(recs, plants, topic)
    bad = sum(v != raw(t) for t, v in toks.items())
    if bad:
        raise RuntimeError(f"{bad} stored token sets were changed by a caller")
    return out
rp.replay = replay
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "replay_sti.py")
sys.argv = [script] + sys.argv[2:]
runpy.run_path(script, run_name="__main__")
print("encode", dict(n), "token texts", len(toks))
