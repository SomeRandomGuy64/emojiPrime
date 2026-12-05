"""Proper names that show as their own logo (names.json in the skill folder), e.g. にじさんじ, which the tokenizer
splits into 虹 + さん + 時 and transcripts often write as 2時3時 (shown as 2️⃣ 3️⃣ before this). Matches come out in the
shape of set-phrase matches, plus "img", "title" and "scale", so they flow through the set-phrase path."""
import json, os, re

NAMES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "names.json")


def load():
    try:
        with open(NAMES, encoding="utf-8") as f:
            return json.load(f)["names"]
    except (OSError, ValueError, KeyError):
        return []


def _evident(n, texts):
    words = [*n.get("forms", []), *n.get("evidence", [])]
    return any(w in t for t in texts for w in words)


def match_names(cues, names=None):
    """{cue: [match]} for cues with "text" and "bounds". A maybe-form needs evidence of the name somewhere in the video
    and no time word right next to it; the cue before is read too, for 夜中の / 2時3時."""
    names = load() if names is None else names
    texts = [c["text"] for c in cues if c.get("text")]
    out = {}
    for n in names:
        sure = set(n.get("forms", []))
        maybe = set(n.get("maybe", [])) if _evident(n, texts) else set()
        before = re.compile(n["not_before"]) if n.get("not_before") else None
        after = re.compile(n["not_after"]) if n.get("not_after") else None
        prev = ""
        for c in cues:
            text = c.get("text") or ""
            bounds = set(c.get("bounds") or range(len(text) + 1))
            taken = out.get(str(c["cue"]), [])
            for f in sorted(sure | maybe, key=len, reverse=True):
                for m in re.finditer(re.escape(f), text):
                    a, b = m.span()
                    if a not in bounds or b not in bounds or any(a < t["end"] and b > t["start"] for t in taken):
                        continue
                    if f not in sure and ((before and before.search(prev + text[:a])) or
                                          (after and after.search(text[b:]))):
                        continue  # 夜中の2時3時, 2時3時ぐらい: the time
                    taken.append({"phrase": n["name"], "form": f, "start": a, "end": b, "emoji": n["emoji"],
                                  "gloss": n.get("gloss", ""), "img": n.get("img"), "title": n.get("title"),
                                  "scale": n.get("scale", 1)})
            if taken:
                out[str(c["cue"])] = sorted(taken, key=lambda t: t["start"])
            prev = text
    return out
