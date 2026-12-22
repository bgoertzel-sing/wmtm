# Drive items: the interface between WMTM and `wmtm/drive/` (T4)

Status: interface for T4. Everything here is behind one flag, `agenda_items`
(env `WMTM_AGENDA_ITEMS`, default **off**). With the flag off nothing below is
created, nothing is called, and WMTM output is unchanged.

## 1. Item types

An agenda item is an ordinary `WMTMItem` in the agent's own WMTM store (same
STI, decay and eviction as every other item). Its agenda data lives next to it
in `WMTM.agenda` (an `AgendaIndex`, module `wmtm/agenda_items.py`). The
`WMTMItem` dataclass itself is not changed. The index (types, links, open/closed
state) and the current per-round credit totals are saved in the WMTM snapshot
under the key `agenda` and reloaded on restart, so a WMTM built per turn (live
adapters, `python -m wmtm`) keeps its agenda. The key is written only with the
flag on (or when a saved agenda was restored), so flag-off snapshots are unchanged.

| type           | meaning                                        | mirrors omega-collapse `agenda.py` |
|----------------|------------------------------------------------|------------------------------------|
| `Proposal`     | a claim or plan put forward by a speaker        | `(Proposal p a t)`                 |
| `OpenQuestion` | a question that is still unanswered             | `(OpenQuestion q)`                 |
| `Objection`    | an objection to another item                    | `(Objection o p)`                  |
| `Prediction`   | a checkable prediction derived from an item     | `(Prediction r p)`                 |
| `DeadEnd`      | a line judged not worth pursuing                | `(DeadEnd p)`                      |

`Link` from omega-collapse is not an item type here; it becomes a link (below).

Every agenda item records: `item_id`, `type`, `text`, `speaker`, `round`,
`turn`, `status` (`open` / `closed`), `closed_by`, `closed_round`,
`close_reason`, and `links` (list of `(kind, target_id)`).
Item ids are caller-chosen strings (the omega harness uses its own atom ids,
e.g. `P144`); the WMTM store id is `agenda:<item_id>`.

## 2. Link kinds

| kind        | from -> to                     | effect                                  |
|-------------|--------------------------------|-----------------------------------------|
| `about`     | any -> item it refers to        | none (reference only)                   |
| `objects`   | Objection -> its target         | none                                    |
| `predicts`  | Prediction -> its source item   | none                                    |
| `connects`  | any <-> any (stored both ways, also when the target is added later) | none (omega `Link t1 t2`)               |
| `answers`   | any -> OpenQuestion             | closes the question                     |
| `meets`     | any -> Objection                | closes the objection                    |
| `abandons`  | DeadEnd -> Proposal             | closes the proposal                     |

Links to an id that is not (yet) an agenda item are kept; they resolve when
that item is added.

## 3. Closure

`status` is `open` at creation. An item closes when a closing link
(`answers`, `meets`, `abandons`) points at it, or by an explicit
`AgendaIndex.close(item_id, by, round, reason)`. Closing is one-way (a closed
item is not reopened; a new item is added instead) and idempotent. Closing does
not evict: a closed item still decays and is evicted like any other.
`open_items(type=None)` is what T4 targets choose from.

## 4. `credit()`: the wage

```python
WMTM.credit(item_ids: list[str], amount: float, round: int | None = None) -> dict
```

- `amount > 0` (the outcome was good): each id that is in the store gets
  `AttentionValue.boost(b)` with
  `b = min(amount, per_round_cap - already_credited[id, round], sti_ceiling - sti)`
  (never negative), plus one `UtilityTracker.record_use(id, tick)`.
- `amount <= 0` (no improvement): each id gets one
  `UtilityTracker.record_miss(id, tick)` and **no** boost.
- Caps (config `agenda_credit_cap`, default 5.0 per item per round;
  `agenda_sti_ceiling`, default 100.0): STI from credit never exceeds the
  ceiling, and one item gets at most the cap in one round however many
  calls credit it. `round=None` uses the store tick.
- Ids not in the store are skipped and reported. Non-finite `amount` raises
  `ValueError`.
- Returns `{"boosted": {id: b}, "used": [...], "missed": [...], "skipped": [...]}`.
- With the flag off `credit()` returns `{"disabled": True}` and does nothing.

The wage is tied to the outcome by the caller via
`agenda_items.wage(need_before, need_after, gain)`:
`amount = gain * (need_before - need_after)` if the need fell, else `0`
(so a miss). T4 sensors supply the need readings; credit is never a flat
reward for being used (that is `_reinforce`, which is unchanged).

Who is credited after a move: the move's target item(s) and the memory items
shown in that turn's context.

## Progress

- DAY 1 (2026-12-21): interface above committed (d23d02f); code + tests (2fd066b);
  replay on omega-collapse 43b0b76 `results/s1_oa_arms/runs/Dthin_s0`, `Dthin_s1` (c3f290c):
  `tools/t3_agenda_replay.py`, `tools/t3_agenda_compare.py`, outputs in `results/t3_agenda_replay/`.
  Replay note: only the Dthin arms carry structured moves; the tool pins wall-clock time so flag-off
  snapshots hash identically on this branch and on main eb34fb6.
