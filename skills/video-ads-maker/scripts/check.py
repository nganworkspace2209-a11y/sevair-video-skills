#!/usr/bin/env python3
"""Soát video đã dựng: độ dài, kích thước, âm lượng, và ảnh soát (khung hình mỗi ~1.2s, kẻ vùng an toàn).

    .venv/bin/python scripts/check.py projects/<tên>/out/<file>.mp4 [--profile facebook|tiktok]

Kết quả: <file>-check.jpg (lưới khung hình có kẻ vùng an toàn) — agent mở bằng Read để soát:
logo lạ, chữ lạ, chữ bị che/cắt, chữ lấn vùng nút, cảnh lặp, khung cuối.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from common import FFMPEG, PROFILES, ff, probe, run


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    v = Path(a[0])
    prof = a[a.index("--profile") + 1] if "--profile" in a else ("tiktok" if "tiktok" in v.name else "facebook")
    p = probe(v)
    r = run([FFMPEG, "-nostats", "-i", str(v), "-af", "ebur128", "-f", "null", "-"], check=False)
    lufs = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr)
    d = p["duration"]
    n = 20
    tmp = v.with_name(v.stem + "-frames.jpg")
    # chọn khung đầu tiên tại/sau mỗi mốc i*d/n (fps= lấy lệch muộn ~0.5 nhịp, nhãn giờ bị sai)
    sel = f"select='isnan(prev_selected_t)+gte(t-prev_selected_t\\,{d / n - 0.02:.4f})'"
    ff("-i", v, "-vf", f"{sel},scale=270:480,tile=10x2", "-fps_mode", "vfr", "-frames:v", 1, tmp)
    im = Image.open(tmp).convert("RGB")
    dr = ImageDraw.Draw(im)
    s = 270 / 1080
    z = PROFILES[prof]
    for i in range(n):
        ox, oy = (i % 10) * 270, (i // 10) * 480
        dr.rectangle([ox + z["left"] * s, oy + z["top"] * s, ox + (1080 - z["right"]) * s, oy + (1920 - z["bottom"]) * s],
                     outline=(255, 0, 80), width=2)
        rc = z["right_column"]
        dr.rectangle([ox + rc["x"] * s, oy + rc["y0"] * s, ox + 1080 * s, oy + rc["y1"] * s], outline=(255, 170, 0), width=2)
        dr.text((ox + 6, oy + 4), f"{i * d / n:.1f}s", fill=(255, 255, 0))
    out = v.with_name(v.stem + "-check.jpg")
    im.save(out, quality=88)
    tmp.unlink()
    print(f"{v.name}: {d:.2f}s, {p['width']}x{p['height']}, âm thanh {'có' if p['has_audio'] else 'KHÔNG'}, "
          f"loudness {lufs[-1] if lufs else '?'} LUFS")
    print(f"Ảnh soát (đỏ = vùng an toàn {prof}, cam = cột nút bên phải): {out}")
    ok = 1070 <= (p["width"] or 0) <= 1090 and 1910 <= (p["height"] or 0) <= 1930 and p["has_audio"]
    print("ĐẠT kỹ thuật" if ok else "CHƯA ĐẠT kỹ thuật")


if __name__ == "__main__":
    main()
