#!/usr/bin/env python3
"""Copy decks edited in the app back into the catalog in index.html.

Usage: python3 -I tools/pull_deck_edits.py <state.json> [index.html]

<state.json> is the owner's saved state (the `data/users/me/state` document
of the artifact database). For every deck that is noSync in the catalog or
was edited by hand in the app (`userEdited`), the catalog's word list is
replaced with the saved one, so the code, git and friends' copies follow the
edits. Only one-line `DEFAULT_DECKS["id"] = {...};` entries can be rewritten;
any other edited deck is reported so it can be updated by hand.
"""
import json
import re
import sys

state_path = sys.argv[1]
html_path = sys.argv[2] if len(sys.argv) > 2 else "index.html"

state = json.load(open(state_path, encoding="utf-8"))
decks = state.get("decks", {})
lines = open(html_path, encoding="utf-8").read().split("\n")
line_re = re.compile(r'^DEFAULT_DECKS\["([^"]+)"\] = (\{.*\});$')

changed, one_line_ids = [], set()
for i, line in enumerate(lines):
    m = line_re.match(line)
    if not m:
        continue
    deck_id = m.group(1)
    one_line_ids.add(deck_id)
    catalog = json.loads(m.group(2))
    mine = decks.get(deck_id)
    if not mine or not (catalog.get("noSync") or mine.get("userEdited")):
        continue
    if mine["words"] == catalog["words"]:
        continue
    old = {json.dumps(w, ensure_ascii=False) for w in catalog["words"]}
    new = {json.dumps(w, ensure_ascii=False) for w in mine["words"]}
    catalog["words"] = mine["words"]
    lines[i] = 'DEFAULT_DECKS["%s"] = %s;' % (deck_id, json.dumps(catalog, ensure_ascii=False))
    changed.append(deck_id)
    print("%s (%s):" % (deck_id, catalog.get("name")))
    for w in sorted(old - new):
        print("  - " + w)
    for w in sorted(new - old):
        print("  + " + w)

for deck_id, deck in decks.items():
    if deck.get("userEdited") and deck_id not in one_line_ids:
        print("NOT a one-line catalog entry, update by hand if needed: %s (%s)" % (deck_id, deck.get("name")))

if changed:
    open(html_path, "w", encoding="utf-8").write("\n".join(lines))
print("updated: %s" % (", ".join(changed) or "nothing"))
