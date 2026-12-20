#!/usr/bin/env python3
"""Ben's labelling viewer (terminal). One case at a time: the message, then each candidate note.
Keys: y = needed, n = not needed, b = back one note, s = skip case for now, q = save and quit.
`viewer.py --review`: review mode, shows the judge's y/n per note; a = agree, d = disagree (marks in review_ben.jsonl).
Every answer is appended at once to the label file (default: labels_ben.jsonl next to cases.jsonl), so quitting
anywhere loses nothing; rerunning resumes at the first unlabelled pair. No network, nothing leaves pop-os."""
import json, os, sys, textwrap, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.environ.get("NJ_CASES", os.path.join(HERE, "cases.jsonl"))
LABELS = os.environ.get("NJ_LABELS", os.path.join(HERE, "labels_ben.jsonl"))
JUDGE = os.environ.get("NJ_JUDGE", os.path.join(HERE, "judge40.jsonl"))          # ids + booleans only (run 1)
REVIEW = os.environ.get("NJ_REVIEW", os.path.join(HERE, "review_ben.jsonl"))     # Ben's agree/disagree marks
W = min(110, shutil.get_terminal_size((100, 40)).columns - 2)
def wrap(t, ind=""): return "\n".join(textwrap.fill(x, W, initial_indent=ind, subsequent_indent=ind) or ind for x in t.splitlines())
def load():
    done = {}
    if os.path.exists(LABELS):
        for l in open(LABELS):
            try: r = json.loads(l); done[(r["record_id"], r["note_id"])] = r["needed"]
            except Exception: pass
    return done
def main():
    cases = [json.loads(l) for l in open(CASES)]; done = load()
    total = sum(len(c["notes"]) for c in cases)
    new_file = not os.path.exists(LABELS)
    out = open(LABELS, "a")
    if new_file:  # only tighten a file this run created; never fail on a pre-existing file owned by someone else
        try: os.chmod(LABELS, 0o640)
        except PermissionError: pass
    for c in cases:
        todo = [n for n in c["notes"] if (c["record_id"], n["note_id"]) not in done]
        if not todo: continue
        k = c["notes"].index(todo[0])
        while k < len(c["notes"]):
            n = c["notes"][k]
            print("\033[2J\033[H", end="")
            print(f"CASE {c['case']}/{len(cases)}   note {k+1}/{len(c['notes'])}   labelled {len(done)}/{total}")
            print("=" * W); print("USER MESSAGE:"); print(wrap(c["message"], "  ")); print("=" * W)
            print(f"CANDIDATE NOTE {n['key']}:"); print(wrap(n["text"], "  ")); print("-" * W)
            prev = done.get((c["record_id"], n["note_id"]))
            a = input(f"Does this message NEED this note (judged on meaning)? [y/n, b=back, s=skip case, q=quit]"
                      f"{' (was ' + ('y' if prev else 'n') + ')' if prev is not None else ''}: ").strip().lower()
            if a == "q": out.close(); print(f"Saved. {len(done)}/{total} labelled in {LABELS}"); return
            if a == "s": break
            if a == "b": k = max(0, k - 1); continue
            if a not in ("y", "n"): continue
            done[(c["record_id"], n["note_id"])] = a == "y"
            out.write(json.dumps({"case": c["case"], "record_id": c["record_id"], "note_id": n["note_id"], "key": n["key"],
                                  "needed": a == "y", "t": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n"); out.flush()
            k += 1
    out.close(); print(f"All done or skipped. {len(done)}/{total} labelled in {LABELS} (last answer per pair counts).")
def review():
    """Review mode (stage 2a, Do 4): per case, the message and every note with the judge's y/n. Ben presses
    a = agree, d = disagree (b back, s skip case, q quit). Each mark is appended at once to REVIEW and also
    stores his implied label (needed = judge if agree else not judge), so marks count as Ben's own labels."""
    cases = [json.loads(l) for l in open(CASES)]
    J = {}
    for l in open(JUDGE):
        r = json.loads(l)
        if r.get("run") == 1 and r.get("status") == "ok": J[r["record_id"]] = r["labels_by_note"]
    done = {}
    if os.path.exists(REVIEW):
        for l in open(REVIEW):
            try: r = json.loads(l); done[(r["record_id"], r["note_id"])] = r["agree"]
            except Exception: pass
    total = sum(len(c["notes"]) for c in cases if c["record_id"] in J)
    new_file = not os.path.exists(REVIEW); out = open(REVIEW, "a")
    if new_file:
        try: os.chmod(REVIEW, 0o640)
        except PermissionError: pass
    for c in cases:
        if c["record_id"] not in J: continue
        jl = J[c["record_id"]]
        todo = [n for n in c["notes"] if (c["record_id"], n["note_id"]) not in done]
        if not todo: continue
        k = c["notes"].index(todo[0])
        while k < len(c["notes"]):
            n = c["notes"][k]; jy = jl[n["note_id"]]
            print("\033[2J\033[H", end="")
            print(f"REVIEW  CASE {c['case']}/{len(cases)}   note {k+1}/{len(c['notes'])}   marked {len(done)}/{total}"
                  f"   judge says needed for {sum(jl.values())}/{len(jl)} notes in this case")
            print("=" * W); print("USER MESSAGE:"); print(wrap(c["message"], "  ")); print("=" * W)
            print(f"CANDIDATE NOTE {n['key']}:   JUDGE: {'NEEDED (y)' if jy else 'not needed (n)'}"); print(wrap(n["text"], "  ")); print("-" * W)
            prev = done.get((c["record_id"], n["note_id"]))
            a = input(f"Do you agree with the judge? [a=agree, d=disagree, b=back, s=skip case, q=quit]"
                      f"{' (was ' + ('a' if prev else 'd') + ')' if prev is not None else ''}: ").strip().lower()
            if a == "q": out.close(); print(f"Saved. {len(done)}/{total} marked in {REVIEW}"); return
            if a == "s": break
            if a == "b": k = max(0, k - 1); continue
            if a not in ("a", "d"): continue
            done[(c["record_id"], n["note_id"])] = a == "a"
            out.write(json.dumps({"case": c["case"], "record_id": c["record_id"], "note_id": n["note_id"], "key": n["key"],
                                  "judge": jy, "agree": a == "a", "needed": jy if a == "a" else (not jy),
                                  "t": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n"); out.flush()
            k += 1
    out.close(); print(f"All done or skipped. {len(done)}/{total} marked in {REVIEW} (last mark per pair counts).")
if __name__ == "__main__":
    review() if "--review" in sys.argv[1:] else main()
