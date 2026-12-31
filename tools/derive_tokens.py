"""
derive_tokens.py

Takes the swatches confirmed by extract_palette.py and derives the full
color-token set for the site (strong/soft variants, ink, muted ink,
borders), then prints WCAG 2.1 contrast ratios for every foreground/
background pairing the design actually uses. This is a sanity-check
report to review before hand-committing the values into
assets/css/tokens.css -- nothing here is guessed, every value is computed
and every pairing that matters is measured.

Usage:
    python tools/derive_tokens.py
"""

import colorsys


# Confirmed dominant swatches from tools/extract_palette.py output
# (rank, hex, rgb, coverage%):
#   1  #C072C2  (192,114,194)  32.74%  -- orchid / magenta
#   2  #6263E2  (98, 99,226)   30.58%  -- blue-violet
#   3  #9069D3  (144,105,211)  20.01%  -- mid purple (gradient bridge)
#   4  #EC78B3  (236,120,179)  14.70%  -- pink
#   5  #3459F1  (52, 89,241)    1.97%  -- pure blue (gradient start edge)

PRIMARY = (98, 99, 226)       # #6263E2 - blue-violet, main brand color
SECONDARY = (144, 105, 211)   # #9069D3 - purple bridge tone
ACCENT = (192, 114, 194)      # #C072C2 - orchid/magenta
ACCENT_SOFT = (236, 120, 179)  # #EC78B3 - pink, lightest brand tone
PRIMARY_ALT = (52, 89, 241)   # #3459F1 - pure blue, gradient sweep edge

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)


def rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*(round(c) for c in rgb))


def rgb_to_hsl01(rgb):
    r, g, b = (c / 255 for c in rgb)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h, s, l


def hsl01_to_rgb(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return (r * 255, g * 255, b * 255)


def adjust(rgb, sat_mult=1.0, light=None, light_delta=None):
    h, s, l = rgb_to_hsl01(rgb)
    s = max(0.0, min(1.0, s * sat_mult))
    if light is not None:
        l = light
    if light_delta is not None:
        l = max(0.0, min(1.0, l + light_delta))
    return hsl01_to_rgb(h, s, l)


def mix(rgb_a, rgb_b, t):
    """t=0 -> rgb_a, t=1 -> rgb_b"""
    return tuple(a + (b - a) * t for a, b in zip(rgb_a, rgb_b))


def relative_luminance(rgb):
    def chan(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def contrast_ratio(rgb1, rgb2):
    l1 = relative_luminance(rgb1) + 0.05
    l2 = relative_luminance(rgb2) + 0.05
    return max(l1, l2) / min(l1, l2)


def verdict(ratio, large_text=False):
    aa_threshold = 3.0 if large_text else 4.5
    aaa_threshold = 4.5 if large_text else 7.0
    if ratio >= aaa_threshold:
        return "AAA"
    if ratio >= aa_threshold:
        return "AA"
    return "fail"


# --- Derive the full token set -------------------------------------------

primary_strong = adjust(PRIMARY, sat_mult=1.05, light_delta=-0.16)
primary_soft = mix(PRIMARY, WHITE, 0.90)          # light tinted section wash
primary_softer = mix(PRIMARY, WHITE, 0.95)        # near-white card tint

accent_strong = adjust(ACCENT, sat_mult=1.05, light_delta=-0.14)

h_primary, _, _ = rgb_to_hsl01(PRIMARY)
ink = hsl01_to_rgb(h_primary, 0.30, 0.135)         # near-black, brand-tinted
ink_muted = hsl01_to_rgb(h_primary, 0.16, 0.42)    # secondary body text
border = hsl01_to_rgb(h_primary, 0.35, 0.885)      # hairline borders
border_strong = hsl01_to_rgb(h_primary, 0.35, 0.78)

surface = (255, 255, 255)
surface_tint = mix(PRIMARY, WHITE, 0.955)          # section background wash

tokens = {
    "--oc-primary": PRIMARY,
    "--oc-primary-strong": primary_strong,
    "--oc-primary-soft": primary_soft,
    "--oc-primary-softer": primary_softer,
    "--oc-primary-alt": PRIMARY_ALT,
    "--oc-secondary": SECONDARY,
    "--oc-accent": ACCENT,
    "--oc-accent-strong": accent_strong,
    "--oc-accent-soft": ACCENT_SOFT,
    "--oc-ink": ink,
    "--oc-ink-muted": ink_muted,
    "--oc-border": border,
    "--oc-border-strong": border_strong,
    "--oc-surface": surface,
    "--oc-surface-tint": surface_tint,
}

print("=== Derived token values ===")
for name, rgb in tokens.items():
    print(f"{name:<22} {rgb_to_hex(rgb):<10} rgb{tuple(round(c) for c in rgb)}")

print()
print("=== Contrast checks (WCAG 2.1) ===")
pairs = [
    ("ink on surface (body text)", ink, surface, False),
    ("ink-muted on surface (secondary text)", ink_muted, surface, False),
    ("primary text on surface (links)", PRIMARY, surface, False),
    ("primary-strong text on surface", primary_strong, surface, False),
    ("white text on primary (buttons)", WHITE, PRIMARY, False),
    ("white text on primary-strong (hover)", WHITE, primary_strong, False),
    ("white text on secondary (gradient mid)", WHITE, SECONDARY, False),
    ("white text on accent (gradient end)", WHITE, ACCENT, False),
    ("white large-text on accent (gradient end)", WHITE, ACCENT, True),
    ("accent text on surface (large/icons only)", ACCENT, surface, True),
    ("ink on primary-soft (card on tint)", ink, primary_soft, False),
    ("ink-muted on primary-soft", ink_muted, primary_soft, False),
    ("ink on surface-tint (section bg)", ink, surface_tint, False),
    ("border vs surface (visibility, informal)", border, surface, False),
    ("white text on primary-alt (CTA corner)", WHITE, PRIMARY_ALT, False),
    ("ink on accent-soft (tinted chip bg)", ink, ACCENT_SOFT, False),
    ("white text on ink (dark chip alt)", WHITE, ink, False),
    ("accent-strong text/icon on surface", accent_strong, surface, False),
    ("accent-strong large text on surface", accent_strong, surface, True),
]

for label, fg, bg, large in pairs:
    ratio = contrast_ratio(fg, bg)
    v = verdict(ratio, large)
    print(f"{label:<45} {ratio:5.2f}:1  {v}")

print()
print("=== CTA gradient sweep (logo-direction blue -> violet -> magenta) ===")
print(f"start (primary-alt): {rgb_to_hex(PRIMARY_ALT)}")
print(f"mid   (primary):     {rgb_to_hex(PRIMARY)}")
print(f"mid2  (secondary):   {rgb_to_hex(SECONDARY)}")
print(f"end   (accent):      {rgb_to_hex(ACCENT)}")

print()
print("=== Candidate CTA background gradient: worst-case white-text contrast ===")
print("(sampling t=0..1 across primary-alt -> primary -> primary-strong)")
cta_stops = [PRIMARY_ALT, PRIMARY, primary_strong]


def sample_multistop(stops, t):
    n = len(stops) - 1
    seg = min(int(t * n), n - 1)
    local_t = (t * n) - seg
    return mix(stops[seg], stops[seg + 1], local_t)


worst_ratio = None
worst_t = None
for i in range(21):
    t = i / 20
    color = sample_multistop(cta_stops, t)
    ratio = contrast_ratio(WHITE, color)
    if worst_ratio is None or ratio < worst_ratio:
        worst_ratio = ratio
        worst_t = t
print(f"worst-case white-text contrast along ramp: {worst_ratio:.2f}:1 at t={worst_t:.2f} -> {verdict(worst_ratio)}")

print()
print("=== Candidate CTA background gradient B: primary -> secondary -> accent (rejected if fails) ===")
cta_stops_b = [PRIMARY, SECONDARY, ACCENT]
worst_ratio_b = None
worst_t_b = None
for i in range(21):
    t = i / 20
    color = sample_multistop(cta_stops_b, t)
    ratio = contrast_ratio(WHITE, color)
    if worst_ratio_b is None or ratio < worst_ratio_b:
        worst_ratio_b = ratio
        worst_t_b = t
print(f"worst-case white-text contrast along ramp: {worst_ratio_b:.2f}:1 at t={worst_t_b:.2f} -> {verdict(worst_ratio_b)}")

print()
print("=== CTA plan: full logo sweep as decorative bg + dark scrim under text column ===")
print("Full sweep: primary-alt -> primary -> secondary -> accent -> accent-soft")
full_sweep = [PRIMARY_ALT, PRIMARY, SECONDARY, ACCENT, ACCENT_SOFT]


def composite_over(fg_rgb, alpha, bg_rgb):
    return tuple(fg_rgb[i] * alpha + bg_rgb[i] * (1 - alpha) for i in range(3))


for scrim_alpha in (0.35, 0.45, 0.55, 0.65):
    worst = None
    worst_t = None
    for i in range(41):
        t = i / 40
        base = sample_multistop(full_sweep, t)
        scrimmed = composite_over(ink, scrim_alpha, base)
        ratio = contrast_ratio(WHITE, scrimmed)
        if worst is None or ratio < worst:
            worst = ratio
            worst_t = t
    print(f"scrim alpha={scrim_alpha:.2f} (ink over gradient): worst white-text contrast {worst:.2f}:1 at t={worst_t:.2f} -> {verdict(worst)}")

print()
print("=== Non-text (UI component) contrast, WCAG 1.4.11 needs >=3:1 ===")
ui_pairs = [
    ("border-strong vs surface (card default border)", border_strong, surface),
    ("primary vs surface (focus ring / active border)", PRIMARY, surface),
    ("border vs surface-tint (hairline on tinted bg)", border, surface_tint),
]
for label, fg, bg in ui_pairs:
    ratio = contrast_ratio(fg, bg)
    tag = "OK (>=3:1)" if ratio >= 3.0 else "below 3:1 (fine ONLY if purely decorative, not a required boundary)"
    print(f"{label:<48} {ratio:5.2f}:1  {tag}")
