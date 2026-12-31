"""
parse_font_urls.py

Parses the Google Fonts CSS2 response (saved by the earlier fetch) and
extracts, per requested weight, the "latin" subset woff2 URL -- the one
covering standard English text (unicode-range starting U+0000-00FF).

This exists because manually reading near-identical base64-like URLs in
a wall of @font-face blocks is error-prone; parsing structurally removes
that risk.
"""
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "tools/manrope.css.txt"

with open(path, "r", encoding="utf-8") as f:
    css = f.read()

# Split into individual @font-face blocks
blocks = re.findall(r"/\*\s*(\S+)\s*\*/\s*@font-face\s*\{([^}]*)\}", css)

print(f"Total @font-face blocks found: {len(blocks)}")
print()

latin_by_weight = {}
all_by_weight = {}

for subset, body in blocks:
    weight_m = re.search(r"font-weight:\s*(\d+)", body)
    url_m = re.search(r"url\((https://[^)]+\.woff2)\)", body)
    if not weight_m or not url_m:
        continue
    weight = weight_m.group(1)
    url = url_m.group(1)
    all_by_weight.setdefault(weight, []).append((subset, url))
    if subset == "latin":
        latin_by_weight[weight] = url

print("=== Latin-subset URL per weight ===")
for w in sorted(latin_by_weight, key=int):
    print(f"weight {w}: {latin_by_weight[w]}")

print()
print("=== Sanity check: are latin URLs distinct across weights? ===")
values = list(latin_by_weight.values())
print(f"unique URLs: {len(set(values))} / total weights: {len(values)}")
if len(set(values)) != len(values):
    print("WARNING: duplicate URLs detected across different weights.")
else:
    print("OK: every weight has a distinct latin woff2 URL.")

print()
print("=== Full detail (all subsets) for weight 400, to double check parsing ===")
for subset, url in all_by_weight.get("400", []):
    print(f"  {subset:<14} {url}")
