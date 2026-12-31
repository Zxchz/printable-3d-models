#!/usr/bin/env python3
"""Keeps the original targets, so that a check can't be weakened without anyone noticing.

  python3 lock_checks.py lock requirements.json spec.json assembly.json slam.test.txt    before modelling; any text file works
  python3 lock_checks.py show                                                            what changed since, and why
  python3 lock_checks.py accept spec.json --reason "they asked for 5 mm more height"     when a target really had to change

The originals are kept in checks.lock.json beside each file. check_print.py (--expect) and check_assembly.py lock their file
on first use, and FAIL when a target in it changes without a reason. A change with a reason stays on every later report as a
WARN with the old value, the new value and the reason, so it reaches the person. Adding checks is always fine.
Not counted as targets in assembly.json, because they describe the design: a part's "at", "turn" and "file", a press fit's
"hole", and a snap's own measurements.
If a check fails, the model is wrong until shown otherwise. Don't edit or delete the lock file.
"""
import argparse, datetime, difflib, glob, json, os, sys

LOCK = "checks.lock.json"
DESIGN = {"parts": {"at", "turn", "file"}, "press": {"hole"}, "snaps": {"length", "thick", "hook", "gap"}}  # shape, not target
MAY_GROW = {"parts", "clear", "press", "snaps", "moves", "hold"}  # an extra entry here only makes the check stricter


def tidy(v):
    """Lists of named things become dicts, so that reordering them is not a change."""
    if isinstance(v, dict): return {k: tidy(x) for k, x in v.items()}
    if isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
        out = {}
        for i, x in enumerate(v):
            k = x.get("name") or (f"{x['a']} to {x['b']}" if "a" in x and "b" in x else f"#{i + 1}")
            out[k if k not in out else f"{k} #{i + 1}"] = tidy(x)
        return out
    return v


def differ(old, new, path=()):
    if isinstance(old, dict) and isinstance(new, dict):
        for k in [*old, *(k for k in new if k not in old)]:
            here = (*path, k)
            if len(path) == 2 and k in DESIGN.get(path[0], ()): continue
            if k not in old:
                if isinstance(new[k], dict) and (not path or path[0] in MAY_GROW and len(path) == 1): continue
                yield " > ".join(here), "not there", new[k]
            elif k not in new: yield " > ".join(here), old[k], "removed"
            else: yield from differ(old[k], new[k], here)
    elif old != new: yield " > ".join(path), old, new


def changes(old, new):
    """Readable list of what differs between two versions of a file."""
    try: a, b = tidy(json.loads(old)), tidy(json.loads(new))
    except ValueError:
        return [l for l in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
    short = lambda v: v if isinstance(v, str) else json.dumps(v)
    return [f"{k}: {short(x)} -> {short(y)}" for k, x, y in differ(a, b)]


def store(path):
    f = os.path.join(os.path.dirname(os.path.abspath(path)), LOCK)
    return f, (json.load(open(f)) if os.path.exists(f) else {})


def now():
    return datetime.datetime.now().isoformat(" ", "seconds")


def lock(path):
    """Records the file if it is new. Returns its entry."""
    f, J = store(path); k = os.path.basename(path)
    if k not in J:
        J[k] = {"since": now(), "original": open(path).read(), "accepted": []}
        json.dump(J, open(f, "w"), indent=1)
    return J[k]


def status(path):
    """[(level, text)] for a file that may have changed since it was locked."""
    e = lock(path); k = os.path.basename(path); text = open(path).read() if os.path.exists(path) else ""
    last = e["accepted"][-1]["text"] if e["accepted"] else e["original"]
    out = [("FAIL", f"{k}, {c}. Put it back and change the model, or run lock_checks.py accept with a reason") for c in changes(last, text)]
    before = e["original"]
    for a in e["accepted"]:
        out += [("WARN", f"{k}, {c}. Reason given: {a['reason']}. Tell the person") for c in changes(before, a["text"])]; before = a["text"]
    return out


def report(R, path):
    """Adds the status of path to a Report."""
    for level, text in status(path): R.add(level, "check changed", text)


def looser(R, P, a, lower=(), higher=()):
    """Warns about limits that were relaxed on the command line."""
    for names, worse in ((lower, lambda v, d: v < d), (higher, lambda v, d: v > d)):
        for n in names:
            v, d = getattr(a, n), P.get_default(n)
            if worse(v, d): R.add("WARN", "looser limit", f"--{n.replace('_', '-')} is {v:g} instead of {d:g}; say why in the reply")


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    P.add_argument("do", choices=["lock", "show", "accept"]); P.add_argument("files", nargs="*"); P.add_argument("--reason")
    a = P.parse_args(); bad = False
    if a.do != "show" and not a.files: P.error("name the files")
    if a.do == "accept" and len((a.reason or "").split()) < 3: P.error("--reason needs a real reason, in a sentence")
    if a.do == "show" and not a.files:
        a.files = [os.path.join(os.path.dirname(f), k) for f in glob.glob(f"**/{LOCK}", recursive=True) for k in json.load(open(f))]
        if not a.files: sys.exit("nothing is locked here")
    for f in a.files:
        if a.do == "show" and os.path.basename(f) not in store(f)[1]: print(f"{f}: not locked"); continue
        if a.do != "show" and not os.path.exists(f): P.error(f"{f} not found")
        e = lock(f)
        if a.do == "accept":
            where, J = store(f); J[os.path.basename(f)]["accepted"].append({"when": now(), "reason": a.reason, "text": open(f).read()}); json.dump(J, open(where, "w"), indent=1)
        s = status(f); bad |= any(l == "FAIL" for l, _ in s)
        print(f"{f}: locked since {e['since']}, {'unchanged' if not s else 'changed'}")
        for l, t in s: print(f"  {l}  check changed: {t}")
    sys.exit(bad)
