#!/usr/bin/env python3
"""Thư viện hook: gom mọi hook video từ kết quả của skill meta-ads-library, bỏ trùng, đếm.

    .venv/bin/python scripts/hooks.py             gom + in thống kê (số hook khác nhau, kiểu hook)
    .venv/bin/python scripts/hooks.py --list 40   in 40 hook tốt nhất (xếp theo ngày chạy + biến thể)
    .venv/bin/python scripts/hooks.py --niche "wall art"   ưu tiên hook cùng ngách (khớp page/caption/script)

Nguồn: ../meta-ads-library/output/scripts-*/hooks.json (do video-scripts.js tạo).
Lưu cộng dồn vào library/hooks/hooks.json (giữ cả khi output của meta-ads-library bị xoá).
Dưới 30 hook khác nhau -> in "CẦN THÊM HOOK": chạy meta-ads-library (scrape + video-scripts) trước.
"""
import glob
import json
import re
import sys
from datetime import date

from common import LIB, ROOT, load_json, save_json

MIN_HOOKS = 30
LIB_FILE = LIB / "hooks" / "hooks.json"


def norm(s):
    return re.sub(r"[^a-z0-9 ]", "", (s or "").lower()).strip()


def collect():
    lib = load_json(LIB_FILE, {"hooks": {}})
    added = 0
    src = ROOT.parent / "meta-ads-library" / "output"
    for f in glob.glob(str(src / "scripts-*" / "hooks.json")):
        d = json.loads(open(f).read())
        for a in d.get("ads", []):
            spoken = (a.get("first_line") or a.get("spoken_3s") or "").strip()
            onscreen = (a.get("on_screen_hook") or "").strip()
            text = spoken or onscreen
            if not text or a.get("error"):
                continue
            key = a.get("ad_id") or norm(text)
            if key in lib["hooks"]:
                lib["hooks"][key].update({k: a[k] for k in ("days_running", "variants") if a.get(k)})
                continue
            lib["hooks"][key] = {
                "ad_id": a.get("ad_id"), "page_name": a.get("page_name"), "spoken": spoken, "on_screen": onscreen,
                "opening_visual": a.get("opening_visual", ""), "hook_type": a.get("hook_type", ""),
                "structure": a.get("structure", ""), "days_running": a.get("days_running") or 0,
                "variants": a.get("variants") or 1, "duration": a.get("duration"), "caption": (a.get("caption") or "")[:300],
                "script": (a.get("script") or "")[:1200], "library_url": a.get("library_url"),
                "source_file": f, "added": str(date.today()),
            }
            added += 1
    save_json(LIB_FILE, lib)
    return lib, added


def score(h):
    return (h.get("days_running") or 0) + 2 * min(h.get("variants") or 1, 30)


def main():
    a = sys.argv[1:]
    lib, added = collect()
    hooks = list(lib["hooks"].values())
    distinct = {norm(h["spoken"] or h["on_screen"]) for h in hooks}
    niche = a[a.index("--niche") + 1].lower() if "--niche" in a else None
    if niche:
        words = [w for w in re.split(r"\W+", niche) if len(w) > 2]
        same = lambda h: any(w in f"{h['page_name']} {h['caption']} {h['script']}".lower() for w in words)
        hooks.sort(key=lambda h: (not same(h), -score(h)))
    else:
        hooks.sort(key=lambda h: -score(h))
    types = {}
    for h in hooks:
        t = (h.get("hook_type") or "chưa phân loại").split("(")[0].strip()
        types[t] = types.get(t, 0) + 1
    print(f"Thư viện hook: {len(distinct)} hook khác nhau ({added} mới thêm) — {LIB_FILE}")
    print("Kiểu hook:", ", ".join(f"{k}: {v}" for k, v in sorted(types.items(), key=lambda x: -x[1])))
    if len(distinct) < MIN_HOOKS:
        print(f"CẦN THÊM HOOK: mới {len(distinct)}/{MIN_HOOKS}. Chạy meta-ads-library (scrape.js + video-scripts.js) "
              f"với 2-4 từ khóa ngách rồi chạy lại lệnh này.")
    if "--list" in a:
        n = int(a[a.index("--list") + 1])
        for i, h in enumerate(hooks[:n], 1):
            print(f"{i}. [{h['page_name']}, {h['days_running']} ngày, {h['variants']} biến thể] "
                  f"NÓI: {h['spoken'][:110]!r} | CHỮ: {h['on_screen'][:80]!r} | MỞ: {h['opening_visual'][:80]} | KIỂU: {h['hook_type'][:50]}")
    show_po()



def show_po():
    """In thư viện hook của PO: công thức, hook mẫu, hook đã viết (kèm trạng thái), câu mồi, khẩu hiệu."""
    po = load_json(LIB / "hooks" / "po-hooks.json", {})
    if not po:
        return
    print("\n=== Hook của PO (library/hooks/po-hooks.json) ===")
    for f in po.get("formulas", []):
        print(f"  CT{f['id']} {f['name']}: {f['pattern']}")
    for h in po.get("reference", []):
        print(f"  [mẫu PO, CT{h['formula']}] {h['text']}")
    for h in po.get("generated", []):
        print(f"  [{h['product']}, CT{h['formula']}, {h['status']}] {h['text']} {h.get('note','')}")
    print("  Câu mồi giữa video:", " | ".join(po.get("mid_hooks", [])))
    print("  Khẩu hiệu:", " | ".join(t["text"] for t in po.get("taglines", [])))
    for u in po.get("used", []):
        print(f"  Đã dùng {u['date']} {u['product']}: {u['hook']} -> {u.get('result','')}")

if __name__ == "__main__":
    main()
