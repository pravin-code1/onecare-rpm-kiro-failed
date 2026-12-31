"""
extract_palette.py

One-off developer utility (not shipped with the page) that extracts the
dominant brand colors from the OneCare logo PNG so the site's color tokens
are verified against the real asset instead of guessed.

Usage:
    python tools/extract_palette.py assets/brand/onecare-logo.png

Approach:
    1. Decode the PNG (Pillow if installed, else a small stdlib zlib-based
       decoder for 8-bit RGB/RGBA/Gray+Alpha images with filter types 0-4).
    2. Drop fully/mostly transparent pixels and near-white / near-black
       pixels (background + neutral text), which are not "brand color".
    3. Quantize remaining pixels to reduce noise, then bucket by exact
       quantized color and rank by frequency.
    4. Merge visually-close buckets (small Euclidean distance in RGB) so
       anti-aliasing edges don't fragment one logo color into many rows.
    5. Print a ranked list of hex colors with coverage percentage.
"""

import sys
import zlib
import struct
from collections import defaultdict

try:
    from PIL import Image
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def load_pixels_pillow(path):
    img = Image.open(path).convert("RGBA")
    w, h = img.size
    return list(img.getdata()), w, h


def paeth_predictor(a, b, c):
    p = a + b - c
    pa = abs(p - a)
    pb = abs(p - b)
    pc = abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def unfilter_scanlines(raw, width, height, bpp):
    stride = width * bpp
    out = bytearray(height * stride)
    prev = bytearray(stride)
    pos = 0
    for y in range(height):
        filter_type = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if filter_type == 0:
            pass
        elif filter_type == 1:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + a) & 0xFF
        elif filter_type == 2:
            for i in range(stride):
                b = prev[i]
                line[i] = (line[i] + b) & 0xFF
        elif filter_type == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                line[i] = (line[i] + ((a + b) >> 1)) & 0xFF
        elif filter_type == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + paeth_predictor(a, b, c)) & 0xFF
        else:
            raise ValueError(f"Unsupported PNG filter type: {filter_type}")
        out[y * stride:(y + 1) * stride] = line
        prev = line
    return bytes(out)


def load_pixels_stdlib(path):
    with open(path, "rb") as f:
        data = f.read()

    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a PNG file")

    pos = 8
    width = height = bit_depth = color_type = None
    idat_chunks = []
    palette = None

    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        cdata = data[pos + 8:pos + 8 + length]
        pos += 8 + length + 4  # skip CRC

        if ctype == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", cdata[:10])
        elif ctype == b"PLTE":
            palette = cdata
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break

    if bit_depth != 8:
        raise ValueError(f"Unsupported bit depth: {bit_depth} (only 8-bit supported)")

    raw = zlib.decompress(b"".join(idat_chunks))

    channels_by_type = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
    if color_type not in channels_by_type:
        raise ValueError(f"Unsupported PNG color type: {color_type}")
    channels = channels_by_type[color_type]
    bpp = channels  # 8-bit depth => 1 byte per channel per pixel

    unfiltered = unfilter_scanlines(raw, width, height, bpp)

    pixels = []
    stride = width * bpp
    for y in range(height):
        row = unfiltered[y * stride:(y + 1) * stride]
        for x in range(width):
            off = x * bpp
            if color_type == 2:  # RGB
                r, g, b = row[off], row[off + 1], row[off + 2]
                a = 255
            elif color_type == 6:  # RGBA
                r, g, b, a = row[off], row[off + 1], row[off + 2], row[off + 3]
            elif color_type == 0:  # Gray
                g_ = row[off]
                r, g, b, a = g_, g_, g_, 255
            elif color_type == 4:  # Gray+Alpha
                g_, a = row[off], row[off + 1]
                r, g, b = g_, g_, g_
            elif color_type == 3:  # Palette
                idx = row[off]
                r = palette[idx * 3]
                g = palette[idx * 3 + 1]
                b = palette[idx * 3 + 2]
                a = 255
            pixels.append((r, g, b, a))

    return pixels, width, height


def is_near_white_or_black_or_gray(r, g, b, white_thresh=235, black_thresh=25, gray_tolerance=14):
    if r >= white_thresh and g >= white_thresh and b >= white_thresh:
        return True
    if r <= black_thresh and g <= black_thresh and b <= black_thresh:
        return True
    # low-saturation gray (r,g,b all close together) is treated as neutral,
    # not a brand color, regardless of lightness.
    if max(r, g, b) - min(r, g, b) <= gray_tolerance:
        return True
    return False


def quantize(value, step=8):
    return (value // step) * step


def rgb_distance(c1, c2):
    return sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5


def extract_palette(pixels, width, height, alpha_thresh=128, quant_step=8, merge_dist=28):
    buckets = defaultdict(int)
    total_considered = 0

    for (r, g, b, a) in pixels:
        if a < alpha_thresh:
            continue
        if is_near_white_or_black_or_gray(r, g, b):
            continue
        key = (quantize(r, quant_step), quantize(g, quant_step), quantize(b, quant_step))
        buckets[key] += 1
        total_considered += 1

    if total_considered == 0:
        return []

    ranked = sorted(buckets.items(), key=lambda kv: kv[1], reverse=True)

    merged = []  # list of [color, count]
    for color, count in ranked:
        placed = False
        for m in merged:
            if rgb_distance(color, m[0]) <= merge_dist:
                # weighted merge into existing cluster color
                new_count = m[1] + count
                m[0] = tuple(
                    round((m[0][i] * m[1] + color[i] * count) / new_count)
                    for i in range(3)
                )
                m[1] = new_count
                placed = True
                break
        if not placed:
            merged.append([color, count])

    merged.sort(key=lambda m: m[1], reverse=True)

    results = []
    for color, count in merged:
        pct = 100.0 * count / total_considered
        hex_code = "#{:02X}{:02X}{:02X}".format(*color)
        results.append((hex_code, color, pct))
    return results


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "assets/brand/onecare-logo.png"

    if HAVE_PIL:
        pixels, width, height = load_pixels_pillow(path)
        decoder = "Pillow"
    else:
        pixels, width, height = load_pixels_stdlib(path)
        decoder = "stdlib zlib decoder"

    print(f"Decoded with: {decoder}")
    print(f"Image size: {width}x{height} ({len(pixels)} pixels)")
    print()

    palette = extract_palette(pixels, width, height)

    if not palette:
        print("No non-neutral, non-transparent pixels found.")
        return

    print("Ranked brand colors (excluding transparent/white/black/gray pixels):")
    print(f"{'Rank':<5}{'Hex':<10}{'RGB':<18}{'Coverage':>10}")
    for i, (hex_code, rgb, pct) in enumerate(palette[:12], start=1):
        print(f"{i:<5}{hex_code:<10}{str(rgb):<18}{pct:>9.2f}%")


if __name__ == "__main__":
    main()
