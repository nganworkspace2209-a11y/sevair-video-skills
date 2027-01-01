#!/usr/bin/env python3
"""Đọc trang sản phẩm Shopify: tên, mô tả, công dụng, giá gốc / giá giảm, % giảm hôm nay, ảnh.

    .venv/bin/python scripts/product.py "https://shop.com/products/ten-san-pham?variant=123" [--project ten]

Dùng endpoint công khai của Shopify (<link>.js, dự phòng <link>.json) — không cần đăng nhập.
Kết quả: projects/<tên>/product.json + projects/<tên>/images/01.jpg …
discount_pct = làm tròn xuống (giá gốc - giá bán) / giá gốc. Không có giá gốc (compare_at) -> null: hỏi người dùng.
"""
import html
import json
import re
import sys
import urllib.parse

from common import PROJECTS, download, fetch, save_json, slug


def strip_html(s):
    s = re.sub(r"(?i)<br\s*/?>|</p>|</li>|</h\d>", "\n", s or "")
    s = re.sub(r"(?i)<li[^>]*>", "• ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return "\n".join(re.sub(r"[ \t]+", " ", l).strip() for l in s.splitlines() if l.strip())


def from_html(page):
    """Dự phòng: đọc JSON-LD Product + og:image + giá gạch ngang trong HTML trang sản phẩm."""
    prod = None
    for blk in re.findall(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S):
        try:
            j = json.loads(blk)
        except Exception:
            continue
        for x in (j if isinstance(j, list) else j.get("@graph", [j])):
            if isinstance(x, dict) and x.get("@type") in ("Product", ["Product"]):
                prod = x
                break
        if prod:
            break
    if not prod:
        raise ValueError("không có JSON-LD Product")
    offers = prod.get("offers") or []
    offers = offers if isinstance(offers, list) else [offers]
    comp = re.search(r'compare[_-]?at[_-]?price[^0-9]{0,40}([0-9]+[.,][0-9]{2})', page, re.I)
    imgs = prod.get("image") or []
    imgs = imgs if isinstance(imgs, list) else [imgs]
    imgs = [i if isinstance(i, str) else i.get("url") for i in imgs] + re.findall(r'<meta property="og:image" content="([^"]+)"', page)
    return {
        "title": prod.get("name"), "description": prod.get("description", ""), "vendor": (prod.get("brand") or {}).get("name"),
        "images": list(dict.fromkeys(i for i in imgs if i)),
        "variants": [{"id": re.sub(r"\D", "", str(o.get("url", ""))) or str(i), "title": o.get("name", ""),
                      "price": o.get("price"), "compare_at_price": comp.group(1).replace(",", ".") if comp else None,
                      "available": "InStock" in str(o.get("availability", ""))} for i, o in enumerate(offers)],
    }


def money(v, cents):
    if v in (None, "", 0, "0", "0.00"):
        return None
    v = float(v)
    return round(v / 100, 2) if cents else round(v, 2)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    url = a[0]
    proj = a[a.index("--project") + 1] if "--project" in a else None
    u = urllib.parse.urlparse(url)
    m = re.search(r"/products/([^/?#]+)", u.path)
    if not m:
        sys.exit("Link không phải trang sản phẩm Shopify (cần dạng .../products/<tên>)")
    handle = m.group(1)
    base = f"{u.scheme}://{u.netloc}"
    want_variant = urllib.parse.parse_qs(u.query).get("variant", [None])[0]

    data, cents, errs = None, True, []
    for attempt in ("js", "json", "html"):
        try:
            if attempt == "js":
                data = json.loads(fetch(f"{base}/products/{handle}.js"))
            elif attempt == "json":
                data, cents = json.loads(fetch(f"{base}/products/{handle}.json"))["product"], False
            else:
                data, cents = from_html(fetch(f"{base}/products/{handle}")), False
            break
        except Exception as e:
            errs.append(f"{attempt}: {e}")
    if not data:
        sys.exit("Không đọc được sản phẩm:\n  " + "\n  ".join(errs) +
                 "\nShopify có thể đang tạm chặn (429) — đợi vài phút rồi chạy lại, hoặc kiểm tra link.")

    variants = []
    for v in data.get("variants", []):
        variants.append({
            "id": str(v.get("id")), "title": v.get("title") or v.get("public_title") or "",
            "price": money(v.get("price"), cents), "compare_at": money(v.get("compare_at_price"), cents),
            "available": v.get("available", True),
        })
    chosen = next((v for v in variants if v["id"] == want_variant), None) \
        or next((v for v in variants if v["available"]), None) or (variants[0] if variants else {})
    price, compare = chosen.get("price"), chosen.get("compare_at")
    pct = int((compare - price) / compare * 100) if price and compare and compare > price else None
    # % giảm lớn nhất trong các biến thể (để biết "up to")
    pcts = [int((v["compare_at"] - v["price"]) / v["compare_at"] * 100) for v in variants
            if v["price"] and v["compare_at"] and v["compare_at"] > v["price"]]

    desc_html = data.get("description") or data.get("body_html") or ""
    desc = strip_html(desc_html)
    bullets = [l[2:].strip() for l in desc.splitlines() if l.startswith("• ")]
    imgs = []
    for im in data.get("images", []):
        src = im if isinstance(im, str) else im.get("src")
        if src:
            imgs.append(("https:" + src) if src.startswith("//") else src)

    name = proj or slug(data.get("title") or handle, 40)
    out = PROJECTS / name
    (out / "images").mkdir(parents=True, exist_ok=True)
    saved = []
    for i, src in enumerate(imgs[:12], 1):
        clean = re.sub(r"\?.*$", "", src)
        ext = (re.search(r"\.(jpe?g|png|webp)$", clean, re.I) or [None, "jpg"])[1].lower()
        try:
            saved.append(str(download(src, out / "images" / f"{i:02d}.{ext}")))
        except Exception as e:
            print(f"  bỏ ảnh {i}: {e}", file=sys.stderr)

    info = {
        "url": url, "shop": base, "handle": handle, "title": data.get("title"), "vendor": data.get("vendor"),
        "product_type": data.get("type") or data.get("product_type"), "tags": data.get("tags"),
        "options": data.get("options"), "variants": variants, "chosen_variant": chosen,
        "price": price, "compare_at": compare, "discount_pct": pct, "max_discount_pct": max(pcts) if pcts else None,
        "currency_hint": "USD", "description": desc, "bullets": bullets, "images": saved,
        "project_dir": str(out),
    }
    save_json(out / "product.json", info)
    print(json.dumps({k: info[k] for k in ("title", "price", "compare_at", "discount_pct", "max_discount_pct")}, ensure_ascii=False))
    print(f"OK {len(saved)} ảnh, {len(bullets)} gạch đầu dòng mô tả -> {out / 'product.json'}")


if __name__ == "__main__":
    main()
