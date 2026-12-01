import sys
src = open("tool/m03_replay.py").read()
anchor = "    writes = []\n"
assert src.count(anchor) == 1
patch = anchor + '''    created = []                # t-2026-12-01-wmtm-writeback-once diagnostic: item lifetimes (new ids in a store)
    _orig_admit = WMTMStore.admit

    def _adm(self, item_id, *aa, **kw):
        new = item_id not in self._items
        out = _orig_admit(self, item_id, *aa, **kw)
        if new and item_id in self._items:
            created.append({"turn": turn_now[0], "id": item_id})
        return out
    WMTMStore.admit = _adm
    _orig_from = WMTMStore.from_dict.__func__

    def _from(cls, d, *aa, **kw):
        return _orig_from(cls, d, *aa, **kw)
    WMTMStore.from_dict = classmethod(_from)
'''
src = src.replace(anchor, patch)
a2 = '"parse_budget_files": n_parse}'
assert src.count(a2) == 1
src = src.replace(a2, '"parse_budget_files": n_parse, "created": created}')
open("tool/m03_replay_lifetimes.py", "w").write(src)
