#!/usr/bin/env python3
"""Ben's labelling viewer (terminal). One case at a time: the message, then each candidate note.
Keys: y = needed, n = not needed, b = back one note, s = skip case for now, q = save and quit.
Every answer is appended at once to the label file (default: labels_ben.jsonl next to cases.jsonl), so quitting
anywhere loses nothing; rerunning resumes at the first unlabelled pair. No network, nothing leaves pop-os."""
import json, os, sys, textwrap, time, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.environ.get("NJ_CASES", os.path.join(HERE, "cases.jsonl"))
LABELS = os.environ.get("NJ_LABELS", os.path.join(HERE, "labels_ben.jsonl"))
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
if __name__ == "__main__": main()
