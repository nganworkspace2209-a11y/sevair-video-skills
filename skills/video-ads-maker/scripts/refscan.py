#!/usr/bin/env python3
"""Soi video MẪU của đối thủ (tải từ Instagram bằng skill ig-reel-download) để học NHỊP DỰNG — không dùng hình của họ.

    .venv/bin/python scripts/refscan.py video1.mp4 [video2.mp4 ...] --out projects/<tên>/ref

Mỗi video: số cảnh, mốc cắt cảnh, độ dài trung bình mỗi cảnh, hook.jpg (0–3.2s), sheet.jpg (12 khung hình cả video).
In ra tóm tắt nhịp để agent đặt số cảnh cho mỗi câu thoại trong plan.json.
"""
import json
import re
import sys
from pathlib import Path

from common import FFMPEG, ff, probe, run, save_json


def cuts(video, thr=0.32):
    r = run([FFMPEG, "-v", "info", "-i", str(video), "-vf", f"select='gt(scene,{thr})',showinfo", "-an", "-f", "null", "-"], check=False)
    return [round(float(x), 2) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    out = Path(a[a.index("--out") + 1]) if "--out" in a else Path("ref")
    vids = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--out")]
    out.mkdir(parents=True, exist_ok=True)
    res = []
    cell = "scale=216:384:force_original_aspect_ratio=decrease,pad=216:384:(ow-iw)/2:(oh-ih)/2"
    for k, v in enumerate(vids, 1):
        p = probe(v)
        c = cuts(v)
        n = len(c) + 1
        d = p["duration"]
        tag = f"ref{k:02d}"
        ff("-t", 4, "-i", v, "-vf", f"fps=1.25,{cell},tile=5x1", "-frames:v", 1, out / f"{tag}-hook.jpg")
        ff("-i", v, "-vf", f"fps={12 / max(d, 1):.4f},{cell},tile=6x2", "-frames:v", 1, out / f"{tag}-sheet.jpg")
        first = c[0] if c else d
        res.append({"file": str(v), "duration": round(d, 1), "size": f"{p['width']}x{p['height']}", "shots": n,
                    "avg_shot": round(d / n, 2), "first_cut": first, "cuts": c,
                    "hook_jpg": str(out / f"{tag}-hook.jpg"), "sheet_jpg": str(out / f"{tag}-sheet.jpg")})
        print(f"{tag}: {d:.1f}s, {n} cảnh, TB {d / n:.2f}s/cảnh, cắt cảnh đầu ở {first:.1f}s — {v}")
    if res:
        avg = sum(r["avg_shot"] for r in res) / len(res)
        print(f"Nhịp trung bình các video mẫu: {avg:.2f}s/cảnh -> video 25s nên có khoảng {round(25 / max(avg, 0.8))} cảnh.")
    save_json(out / "ref.json", res)
    print(f"Xem ảnh: {out}/*-hook.jpg, *-sheet.jpg")


if __name__ == "__main__":
    main()
