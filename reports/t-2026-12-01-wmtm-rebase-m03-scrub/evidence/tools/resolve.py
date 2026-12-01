
import re,sys
def resolve(path, fn):
    s=open(path).read()
    pat=re.compile(r'<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> be2a272[^\n]*\n', re.S)
    i=[0]
    def rep(m):
        i[0]+=1
        return fn(i[0], m.group(1), m.group(2))
    s2=pat.sub(rep,s)
    assert '<<<<<<<' not in s2 and '>>>>>>>' not in s2
    open(path,'w').write(s2); print(path, i[0], 'hunks')
ours=lambda n,a,b:a
resolve('wmtm/context.py', ours)
resolve('wmtm/pc_admit.py', ours)
def orch(n,a,b):
    if n==1:
        return ("        self._wb_cfg = None                # M-03 (ii) / M-11: eviction_writeback thresholds (None = switch off)\n"+a)
    if n==2:
        return ("        if self._wb_cfg is None:                                # M-03 switch off: writeback-once as on main\n"
                "            self.writeback.prune(self.store._items)             # writeback-once: only resident ids (bounded by capacity)\n"
                "        if self.writeback._written_back or self._wb_restored or self._wb_cfg is not None:\n"
                "            snap[\"writeback\"] = self.writeback.to_dict()        # writeback-once + M-03 (ii): one key, survives the per-turn restart\n")
    if n==3:
        return a
    raise Exception(n)
resolve('wmtm/orchestrator.py', orch)
def wb(n,a,b):
    if n==1:
        return a+("        # M-03 (ii) / M-11 (eviction_writeback on): decided at eviction, not yet written (no append_fn on that path,\n"
                  "        # e.g. the automated fast path).  Persisted with _written_back (to_dict), so each id is written once.\n"
                  "        self.pending: list[dict] = []\n")
    if n==2:
        # main's prune, then M-03 select/queue/flush, then one to_dict/load_dict
        mprune=a[:a.index('    def to_dict')]
        m03=b[:b.index('    def to_dict')]
        return (mprune + m03 +
'''    def to_dict(self) -> dict:
        """Persisted state (orchestrator snapshot key "writeback"): the written ids, sorted; plus M-03's queue
        ("pending") only when it is non-empty, so with eviction_writeback off the state is exactly writeback-once's."""
        d = {"written": sorted(self._written_back)}
        if self.pending:
            d["pending"] = [dict(p) for p in self.pending]
        return d

    def load_dict(self, d) -> None:
        """Restore to_dict() output (a malformed part is ignored)."""
        if not isinstance(d, dict):
            return
        if isinstance(d.get("written"), list):
            self._written_back = {str(x) for x in d["written"]}
        if isinstance(d.get("pending"), list):
            self.pending = [dict(p) for p in d["pending"]
                            if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("metta"), str)]
''')
    raise Exception(n)
resolve('wmtm/writeback.py', wb)

