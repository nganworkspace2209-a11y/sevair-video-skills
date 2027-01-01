#!/usr/bin/env python3
"""Kho NHẠC và kho VIDEO STOCK không bản quyền (nguồn Mixkit — Free License: được dùng cho quảng cáo online,
không cần ghi nguồn; xem https://mixkit.co/license/). Tải về rồi lưu lại để lần sau dùng tiếp.

  Nhạc:
    .venv/bin/python scripts/media_library.py music list [--tag upbeat]
    .venv/bin/python scripts/media_library.py music fetch --tag upbeat [--n 5]     tags gợi ý: upbeat, happy, corporate,
                                                                                    energetic, fashion, pop, electronic, chill
  Video stock (cảnh phụ: phòng khách, treo tranh, quà tặng…):
    .venv/bin/python scripts/media_library.py stock list [--q "living room"]
    .venv/bin/python scripts/media_library.py stock fetch --q "living room" [--n 4] [--vertical]

  Hiệu ứng âm thanh (SFX, Mixkit Sound Effects Free License — được dùng trong quảng cáo online):
    .venv/bin/python scripts/media_library.py sfx list [--tag whoosh]
    .venv/bin/python scripts/media_library.py sfx fetch --tag whoosh [--n 6]     tags gợi ý: whoosh, zipper, air, click,
                                                                                    lock, water, splash, pop, cash-register,
                                                                                    notification, swoosh, impact, transition

  Máy mới (clone từ GitHub, chưa có file media): tải lại mọi bài/SFX/video có trong index.json mà máy chưa có
    .venv/bin/python scripts/media_library.py restore

Lưu: library/music/*.mp3 + index.json, library/sfx/*.mp3 + index.json, library/stock/*.mp4 + index.json (git bỏ qua file media).
Video stock chỉ nhận trang ghi "Free License" (bỏ "Restricted License").
"""
import re
import sys
from datetime import date

from common import LIB, download, fetch, load_json, probe, save_json, slug

MK = "https://mixkit.co"


def idx_path(kind):
    return LIB / kind / "index.json"


def load_idx(kind):
    return load_json(idx_path(kind), {"items": []})


def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a else d


def parse_music(page):
    """Mỗi thẻ bài nhạc: id, tên, tác giả, thể loại/tâm trạng."""
    out = {}
    for chunk in page.split('data-audio-player-item-id-value="')[1:]:
        i = chunk.split('"', 1)[0]
        t = re.search(r'item-grid-card__title">\s*([^<]+?)\s*<', chunk)
        au = re.search(r'item-grid-music-preview__author">\s*by\s*([^<]+?)\s*<', chunk)
        tags = re.findall(r'class="meta-links__link"[^>]*href="/free-stock-music/(?:mood/|tag/|instrument/)?([a-z0-9-]+)/"', chunk[:6000])
        if i.isdigit() and i not in out:
            out[i] = {"title": t.group(1) if t else f"mixkit {i}", "author": au.group(1) if au else "",
                      "moods": list(dict.fromkeys(tags))[:8]}
    return out


def music_fetch(tag, n):
    idx = load_idx("music")
    have = {i["id"] for i in idx["items"]}
    found = {}
    for u in (f"{MK}/free-stock-music/tag/{slug(tag)}/", f"{MK}/free-stock-music/mood/{slug(tag)}/",
              f"{MK}/free-stock-music/{slug(tag)}/", f"{MK}/free-stock-music/"):
        try:
            found.update({k: v for k, v in parse_music(fetch(u)).items() if k not in found})
        except Exception:
            pass
        if len([k for k in found if k not in have]) >= n:
            break
    got = 0
    for i, meta in found.items():
        if i in have or got >= n:
            continue
        f = LIB / "music" / f"mixkit-{i}.mp3"
        try:
            download(f"https://assets.mixkit.co/music/{i}/{i}.mp3", f)
        except Exception as e:
            print(f"  bỏ bài {i}: {e}", file=sys.stderr)
            continue
        d = probe(f)["duration"]
        item = {"id": i, "file": f.name, "title": meta["title"], "author": meta["author"],
                "tags": list(dict.fromkeys([tag] + meta["moods"])), "duration": round(d, 1),
                "source": f"{MK}/free-stock-music/{slug(meta['title'])}-{i}/",
                "license": "Mixkit Stock Music Free License", "added": str(date.today()), "used": 0}
        idx["items"].append(item)
        got += 1
        print(f"  + {item['title']} — {item['author']} ({item['duration']}s; {', '.join(item['tags'][:5])}) -> {f}")
    save_json(idx_path("music"), idx)
    print(f"OK thêm {got} bài nhạc '{tag}'. Kho có {len(idx['items'])} bài.")


def sfx_fetch(tag, n):
    """Tải SFX theo tag từ trang Mixkit free-sound-effects; lưu tên, độ dài để chọn đúng tiếng cho hành động."""
    (LIB / "sfx").mkdir(parents=True, exist_ok=True)
    idx = load_idx("sfx")
    have = {i["id"] for i in idx["items"]}
    found = {}
    for u in (f"{MK}/free-sound-effects/{slug(tag)}/", f"{MK}/free-sound-effects/search/?q={slug(tag)}"):
        try:
            page = fetch(u)
        except Exception:
            continue
        for chunk in page.split('data-audio-player-item-id-value="')[1:]:
            i = chunk.split('"', 1)[0]
            t = re.search(r'item-grid-card__title">\s*([^<]+?)\s*<', chunk)
            if i.isdigit() and i not in found:
                found[i] = t.group(1) if t else f"sfx {i}"
        if found:
            break
    got = 0
    for i, title in found.items():
        if i in have or got >= n:
            continue
        f = LIB / "sfx" / f"mixkit-sfx-{i}.mp3"
        try:
            download(f"https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3", f)
        except Exception as e:
            print(f"  bỏ {i}: {e}", file=sys.stderr)
            continue
        item = {"id": i, "file": f.name, "title": title, "tags": [tag], "duration": round(probe(f)["duration"], 2),
                "source": f"{MK}/free-sound-effects/{slug(tag)}/", "license": "Mixkit Sound Effects Free License",
                "added": str(date.today()), "used": 0}
        idx["items"].append(item)
        got += 1
        print(f"  + {title} ({item['duration']}s) -> {f}")
    save_json(idx_path("sfx"), idx)
    print(f"OK thêm {got} SFX '{tag}'. Kho có {len(idx['items'])} SFX.")


def thumb(video, out):
    """Ảnh 4 khung hình để agent xem nhanh video stock trước khi dùng."""
    from common import ff
    d = probe(video)["duration"] or 4
    ff("-i", video, "-vf", f"fps={4 / max(d, 1):.4f},scale=320:-2,tile=4x1", "-frames:v", 1, "-q:v", 4, out)


def stock_fetch(q, n, vertical):
    idx = load_idx("stock")
    have = {i["id"] for i in idx["items"]}
    url = f"{MK}/free-stock-video/{slug(q)}/"
    page = fetch(url)
    links = list(dict.fromkeys(re.findall(r'href="(/free-stock-video/[a-z0-9-]+-(\d+)/)"', page)))
    if vertical:
        try:
            vpage = fetch(f"{MK}/free-stock-video/vertical/")
            vids = {i for _, i in re.findall(r'href="(/free-stock-video/[a-z0-9-]+-(\d+)/)"', vpage)}
            links = [l for l in links if l[1] in vids] or links
        except Exception:
            pass
    got = 0
    for path, i in links:
        if i in have or got >= n:
            continue
        try:
            p = fetch(MK + path)
        except Exception:
            continue
        if "Restricted License" in p or "Free License" not in p:
            print(f"  bỏ {i}: không phải Free License", file=sys.stderr)
            continue
        mp4s = re.findall(rf'https://assets\.mixkit\.co/videos/{i}/{i}-(\d+)\.mp4', p)
        if not mp4s:
            continue
        f = LIB / "stock" / f"mixkit-{i}.mp4"
        ok = False
        for res in ("1080", max(mp4s, key=int)):  # bản 1080p có sẵn dù trang chỉ hiện 720p
            try:
                download(f"https://assets.mixkit.co/videos/{i}/{i}-{res}.mp4", f)
                ok = True
                break
            except Exception:
                continue
        if not ok:
            print(f"  bỏ {i}: không tải được", file=sys.stderr)
            continue
        pr = probe(f)
        title = path.strip("/").split("/")[-1].rsplit("-", 1)[0].replace("-", " ")
        try:
            thumb(f, f.with_suffix(".jpg"))
        except Exception:
            pass
        item = {"id": i, "file": f.name, "thumb": f.with_suffix(".jpg").name, "title": title, "query": q, "duration": round(pr["duration"], 1),
                "size": f"{pr['width']}x{pr['height']}", "source": MK + path,
                "license": "Mixkit Stock Video Free License", "added": str(date.today()), "used": 0}
        idx["items"].append(item)
        got += 1
        print(f"  + {title} ({item['size']}, {item['duration']}s) -> {f}")
    save_json(idx_path("stock"), idx)
    print(f"OK thêm {got} video '{q}'. Kho có {len(idx['items'])} video.")


def show(kind, flt):
    items = load_idx(kind)["items"]
    if flt:
        f = flt.lower()
        items = [i for i in items if f in (i.get("title", "") + " " + " ".join(i.get("tags", [])) + " " + i.get("query", "")).lower()]
    for i in items:
        print(f"{LIB / kind / i['file']} | {i['title']} | {i.get('duration')}s | {i.get('size', '')} | "
              f"{','.join(i.get('tags', [])) or i.get('query', '')} | dùng {i.get('used', 0)} lần")
    print(f"{len(items)} mục trong kho {kind}.")


def restore():
    """Tải lại file media còn thiếu theo index.json (dùng khi clone kho skill sang máy khác)."""
    url = {"music": lambda i: f"https://assets.mixkit.co/music/{i['id']}/{i['id']}.mp3",
           "sfx": lambda i: f"https://assets.mixkit.co/active_storage/sfx/{i['id']}/{i['id']}-preview.mp3",
           "stock": lambda i: f"https://assets.mixkit.co/videos/{i['id']}/{i['id']}-1080.mp4"}
    for kind, mk in url.items():
        (LIB / kind).mkdir(parents=True, exist_ok=True)
        got = miss = 0
        for it in load_idx(kind)["items"]:
            f = LIB / kind / it["file"]
            if f.exists() and f.stat().st_size > 0:
                continue
            try:
                download(mk(it), f)
                if kind == "stock" and it.get("thumb"):
                    thumb(f, LIB / kind / it["thumb"])
                got += 1
            except Exception as e:
                miss += 1
                print(f"  bỏ {kind} {it['id']}: {e}", file=sys.stderr)
        print(f"OK {kind}: tải lại {got} file" + (f", lỗi {miss}" if miss else ""))


def main():
    a = sys.argv[1:]
    if a[:1] == ["restore"]:
        return restore()
    if len(a) < 2:
        sys.exit(__doc__)
    kind, cmd = a[0], a[1]
    if kind == "music" and cmd == "fetch":
        music_fetch(opt(a, "--tag", "upbeat"), int(opt(a, "--n", 5)))
    elif kind == "music" and cmd == "list":
        show("music", opt(a, "--tag"))
    elif kind == "stock" and cmd == "fetch":
        stock_fetch(opt(a, "--q", "living room"), int(opt(a, "--n", 4)), "--vertical" in a)
    elif kind == "sfx" and cmd == "fetch":
        sfx_fetch(opt(a, "--tag", "whoosh"), int(opt(a, "--n", 6)))
    elif kind == "sfx" and cmd == "list":
        show("sfx", opt(a, "--tag"))
    elif kind == "stock" and cmd == "list":
        show("stock", opt(a, "--q"))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
