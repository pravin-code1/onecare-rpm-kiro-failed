"""
compare_single_weights.py

Reads the 5 single-weight CSS2 responses (fetched individually, one
weight per request) and extracts the 'latin' woff2 URL from each, to
get a trustworthy, unambiguous per-weight URL set -- avoiding any
ambiguity from the combined multi-weight request (which appears to
collapse onto a single variable-font file for the 'latin' block).
"""
import re

weights = [400, 500, 600, 700, 800]
result = {}

for w in weights:
    path = f"tools/single-{w}.css.txt"
    with open(path, "r", encoding="utf-8") as f:
        css = f.read()
    blocks = re.findall(r"/\*\s*(\S+)\s*\*/\s*@font-face\s*\{([^}]*)\}", css)
    latin_url = None
    for subset, body in blocks:
        if subset != "latin":
            continue
        url_m = re.search(r"url\((https://[^)]+)\)", body)
        if url_m:
            latin_url = url_m.group(1)
    result[w] = latin_url

print("=== Per-weight latin URL (from independent single-weight requests) ===")
for w in weights:
    print(f"weight {w}: {result[w]}")

print()
urls = list(result.values())
print(f"unique URLs: {len(set(urls))} / total: {len(urls)}")
if len(set(urls)) == len(urls):
    print("OK: every weight now has a genuinely distinct file.")
else:
    print("STILL DUPLICATED -- needs further investigation.")
