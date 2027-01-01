"""Hàm dùng chung cho các script của video-ads-maker."""
import json
import os
import re
import shutil
import subprocess
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # thư mục skill
BRAND_DIR = ROOT / "brand"
LIB = ROOT / "library"
PROJECTS = ROOT / "projects"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

# Vùng an toàn khung 1080x1920 (px). right_column: cột nút tim/bình luận/chia sẻ bên phải (x từ ... trong dải y).
PROFILES = {
    "facebook": {"top": 220, "bottom": 420, "left": 40, "right": 40,
                 "right_column": {"x": 940, "y0": 1000, "y1": 1500}},
    "tiktok": {"top": 108, "bottom": 320, "left": 60, "right": 120,
               "right_column": {"x": 940, "y0": 900, "y1": 1600}},
}
W, H, FPS = 1080, 1920, 30


def brand():
    b = json.loads((BRAND_DIR / "brand.json").read_text())
    b["font_path"] = str(BRAND_DIR / b["font"])
    b["logo_path"] = str(BRAND_DIR / b["logo"])
    b["icon_path"] = str(BRAND_DIR / b["icon"])
    return b


def find_bin(name):
    for c in (os.environ.get(name.upper()), str(Path.home() / ".video-tools/bin" / name),
              "/opt/homebrew/bin/" + name, "/usr/local/bin/" + name, shutil.which(name)):
        if c and Path(c).exists():
            return c
    raise SystemExit(f"Chưa có {name}. Cài: brew install ffmpeg")


FFMPEG, FFPROBE = find_bin("ffmpeg"), find_bin("ffprobe")


def run(args, check=True, quiet=True):
    r = subprocess.run(args, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"Lệnh lỗi: {' '.join(map(str, args[:6]))} …\n{r.stderr[-1500:]}")
    return r


def ff(*args):
    return run([FFMPEG, "-y", "-v", "error", *map(str, args)])


def probe(path):
    r = run([FFPROBE, "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", str(path)])
    j = json.loads(r.stdout)
    v = next((s for s in j.get("streams", []) if s.get("codec_type") == "video"), {})
    a = any(s.get("codec_type") == "audio" for s in j.get("streams", []))
    return {"duration": float(j["format"].get("duration", 0) or 0), "width": v.get("width"),
            "height": v.get("height"), "has_audio": a}


def fetch(url, binary=False, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read()
    return data if binary else data.decode("utf-8", "replace")


def download(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(fetch(url, binary=True, timeout=180))
    return dest


def slug(s, n=50):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:n] or "x"


def load_json(p, default=None):
    p = Path(p)
    return json.loads(p.read_text()) if p.exists() else default


def save_json(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2))
    return p
