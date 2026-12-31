"""
check_connectors.py

Verifies that each Use Cases connector curve's END point (drawn in the
1000x680 SVG viewBox with preserveAspectRatio="none") lines up with the
CENTER of its paired card (positioned by --x/--y as percentages of the
same-aspect stage). Because preserveAspectRatio="none" makes the SVG
stretch exactly to the stage box, viewBox coords map linearly to stage
percentages: x% = vbX/1000, y% = vbY/680.

The hub sits at stage center (50%,50%) = viewBox (500,340), which is
where every curve starts -- confirmed below too.
"""

VB_W = 1000.0
VB_H = 680.0

# Card center positions from the HTML inline styles (--x, --y in %)
cards = {
    "postdischarge": (50, 7),
    "fever": (12, 31),
    "recovery": (88, 31),
    "chronic": (17, 86),
    "home": (83, 86),
}

# Curve END points (last coordinate pair of each path's final C command)
curve_ends = {
    "postdischarge": (500, 96),
    "fever": (120, 210),
    "recovery": (880, 210),
    "chronic": (175, 566),
    "home": (825, 566),
}

# Curve START points (M command) -- should all be the hub at (500,340)
curve_starts = {
    "postdischarge": (500, 340),
    "fever": (500, 340),
    "recovery": (500, 340),
    "chronic": (500, 340),
    "home": (500, 340),
}

print("Hub center in viewBox coords: (500, 340) == stage (50%, 50%):",
      abs(500 / VB_W * 100 - 50) < 0.01 and abs(340 / VB_H * 100 - 50) < 0.01)
print()

print(f"{'use case':<15}{'card %':<14}{'curve-end %':<16}{'dx%':>7}{'dy%':>7}  status")
all_ok = True
for key, (cx, cy) in cards.items():
    ex, ey = curve_ends[key]
    end_x_pct = ex / VB_W * 100
    end_y_pct = ey / VB_H * 100
    dx = end_x_pct - cx
    dy = end_y_pct - cy
    # Allow small intentional offset so the line meets the card EDGE, not
    # dead center (cards are ~220px wide / ~130px tall). We flag only if
    # the endpoint lands far from the card region.
    ok = abs(dx) <= 8 and abs(dy) <= 12
    all_ok = all_ok and ok
    print(f"{key:<15}({cx},{cy})".ljust(29)
          + f"({end_x_pct:.1f},{end_y_pct:.1f})".ljust(16)
          + f"{dx:>7.1f}{dy:>7.1f}  {'OK' if ok else 'CHECK'}")

# Verify starts
print()
starts_ok = all(s == (500, 340) for s in curve_starts.values())
print("All curves start at hub (500,340):", starts_ok)
print()
print("Overall endpoint alignment acceptable:", all_ok)
