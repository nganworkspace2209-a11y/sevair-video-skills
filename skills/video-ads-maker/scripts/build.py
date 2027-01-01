#!/usr/bin/env python3
"""Dựng video quảng cáo 1080x1920 từ plan.json: cảnh (ảnh sản phẩm / video), giọng đọc, nhạc, chữ theo vùng an toàn,
logo Sevair Deco, khung cuối có % giảm + CTA. Xuất bản Facebook Reels và bản TikTok.

    .venv/bin/python scripts/build.py projects/<tên>/plan.json                 dựng cả 2 bản
    .venv/bin/python scripts/build.py projects/<tên>/plan.json --only facebook
    .venv/bin/python scripts/build.py projects/<tên>/plan.json --frames         chỉ xuất ảnh từng cảnh đã khung (soát logo/chữ lạ)

Cần chạy voice.py trước (tạo voice.wav + voice.json). Xem mẫu plan trong SKILL.md.
Đường dẫn ảnh/video trong plan: tương đối theo thư mục của plan.json, hoặc tuyệt đối.
"""
import math
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import FPS, H, PROFILES, W, brand, ff, load_json, probe, save_json

B = brand()


# ---------------- chữ (Pillow) ----------------
def font(size, weight):
    f = ImageFont.truetype(B["font_path"], size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def wrap(text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(text, size, weight, maxw, fill, stroke=0, stroke_fill=None, box=None, pad=(34, 20), radius=26,
               line_gap=1.12, accent=None, shadow=True):
    """Ảnh RGBA chứa khối chữ (có thể kèm hộp nền). Trả về Image."""
    f = font(size, weight)
    lines = wrap(text, f, maxw - (2 * pad[0] if box else 0))
    asc, desc = f.getmetrics()
    lh = int((asc + desc) * line_gap)
    tw = int(max(f.getlength(l) for l in lines)) + 2 * stroke
    th = lh * len(lines)
    bw = tw + (2 * pad[0] if box else 0) + 24
    bh = th + (2 * pad[1] if box else 0) + 24
    im = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox, oy = 12, 12
    if box:
        if shadow:
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh).rounded_rectangle([ox + 4, oy + 8, bw - 12 + 4, bh - 12 + 8], radius, fill=(0, 0, 0, 90))
            im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(8)))
            d = ImageDraw.Draw(im)
        d.rounded_rectangle([ox, oy, bw - 12, bh - 12], radius, fill=box)
        if accent:
            d.rounded_rectangle([ox + 28, bh - 12 - 9, bw - 12 - 28, bh - 12 - 3], 3, fill=accent)
        ox, oy = ox + pad[0], oy + pad[1]
    elif shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        for i, l in enumerate(lines):
            x = (bw - f.getlength(l)) / 2
            sd.text((x + 3, oy + i * lh + 5), l, font=f, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(4)))
        d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        x = (bw - f.getlength(l)) / 2 if not box else ox + (tw - f.getlength(l)) / 2 - stroke
        d.text((x, oy + i * lh), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return im


def canvas():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def place(cv, im, cx=None, cy=None, x=None, y=None):
    x = int(cx - im.width / 2) if cx is not None else int(x)
    y = int(cy - im.height / 2) if cy is not None else int(y)
    cv.alpha_composite(im, (max(0, x), max(0, y)))
    return (x, y, im.width, im.height)


# ---------------- bố cục theo vùng an toàn ----------------
def layout(profile):
    p = PROFILES[profile]
    safe_w = W - p["left"] - p["right"]
    return {
        "p": p, "safe_w": safe_w, "cx": p["left"] + safe_w / 2,
        # hook: sát mép trên vùng an toàn (dải 1/3 trên), nhỏ gọn
        "hook_top": p["top"] + 12,
        # phụ đề: thấp, khoảng 1/4 tính từ đáy (trong dải 1/5–2/5), luôn trên vùng đáy an toàn
        "sub_cy": min(H - p["bottom"] - 75, 1440 if profile == "facebook" else 1500),
        # từ khóa: ngay trên phụ đề
        "kw_cy": min(H - p["bottom"] - 190, 1325 if profile == "facebook" else 1385),
        # cảnh ưu đãi: "30% OFF TODAY" đỏ ở giữa trên, sticker Shop now trên phụ đề
        "offer_cy": p["top"] + 260,
        "sticker_cy": min(H - p["bottom"] - 210, 1290 if profile == "facebook" else 1350),
        "logo_xy": (p["left"] + 10, p["top"] + 14),
        # phụ đề không lấn cột nút bên phải
        "text_w": int(min(safe_w, 2 * (p["right_column"]["x"] - (p["left"] + safe_w / 2)) - 30, 820)),
    }


def chunks(text, maxchars=22, maxwords=5):
    """Cụm phụ đề 1 dòng; ưu tiên ngắt ở dấu câu, không để cụm cuối chỉ 1 từ lẻ."""
    import re as _re
    out = []
    for clause in [c.strip() for c in _re.split(r"(?<=[.!?,;:])\s+", text) if c.strip()]:
        out += _chunk_words(clause, maxchars, maxwords)
    return out


def _chunk_words(text, maxchars, maxwords):
    words, out, cur = text.split(), [], []
    if len(" ".join(words)) <= maxchars + 2 and len(words) <= maxwords:
        return [" ".join(words)]
    for w in words:
        if cur and (len(" ".join(cur + [w])) > maxchars or len(cur) >= maxwords):
            out.append(" ".join(cur))
            cur = []
        cur.append(w)
    if cur:
        if out and len(cur) == 1 and len(out[-1].split()) >= 3:
            # tránh cụm cuối 1 từ lẻ: chuyển 1 từ của cụm trước xuống
            prev = out[-1].split()
            out[-1] = " ".join(prev[:-1])
            cur = [prev[-1]] + cur
        out.append(" ".join(cur))
    return out


# ---------------- cảnh ----------------
def motion_expr(m, N):
    N = max(N, 2)
    if m == "zoom_out":
        return f"1.14-0.14*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if m == "pan_left":
        return "1.15", f"(iw-iw/zoom)*(1-on/{N})", "ih/2-(ih/zoom/2)"
    if m == "pan_right":
        return "1.15", f"(iw-iw/zoom)*on/{N}", "ih/2-(ih/zoom/2)"
    if m == "pan_up":
        return "1.15", "iw/2-(iw/zoom/2)", f"(ih-ih/zoom)*(1-on/{N})"
    if m == "push":
        return f"1+0.26*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    if m == "static":
        return "1.0", "0", "0"
    return f"1+0.14*on/{N}", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"   # zoom_in


def render_image(src, dur, vis, out):
    N = int(round(dur * FPS))
    iw, ih = Image.open(src).size
    frame = "fill"  # luôn lấp kín 9:16 — không dùng nền mờ trên/dưới (nhận xét PO)
    if vis.get("frame") == "pad":
        # nguyên hình sản phẩm: ảnh nền trơn (trắng) -> nới nền cùng màu ra đủ 9:16, KHÔNG mờ
        im_ = Image.open(src).convert("RGB")
        px = im_.getpixel((im_.width // 2, 4))  # màu nền lấy ở giữa mép trên (tránh viền đen ở góc)
        col = "0x%02X%02X%02X" % px
        cy = float(vis.get("pad_cy", 0.55))  # vị trí dọc của sản phẩm (0-1)
        z, x, y = motion_expr(vis.get("motion", "push"), N)
        pre_ = ""
        if vis.get("crop"):
            cx_, cy_, cw_, ch_ = vis["crop"]
            pre_ = f"crop=iw*{cw_}:ih*{ch_}:iw*{cx_}:ih*{cy_},"
        # ảnh cao hơn 9:16 thì co theo chiều cao (nới nền 2 bên), ngược lại co theo chiều ngang
        # chừa lề 16% để zoom (tối đa 1.14) không cắt mất mép sản phẩm (nhận xét PO: không cắt xén sản phẩm)
        fit = (f"scale=-2:{int(H * 2 / 1.16) // 2 * 2}" if ih / iw > H / W
               else f"scale={int(W * 2 / 1.16) // 2 * 2}:-2")
        fc = (f"[0:v]{pre_}{fit},pad={W * 2}:{H * 2}:(ow-iw)/2:(oh-ih)*{cy}:color={col},"
              f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v]")
        ff("-loop", 1, "-framerate", FPS, "-t", f"{dur:.3f}", "-i", src, "-filter_complex", fc, "-map", "[v]",
           "-frames:v", N, "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-r", FPS, out)
        return
    if min(iw, ih) < 1000:
        print(f"  CẢNH BÁO: ảnh {Path(src).name} chỉ {iw}x{ih} — lấp kín 1080x1920 sẽ bị mờ, nên dùng ảnh lớn hơn", file=sys.stderr)
    z, x, y = motion_expr(vis.get("motion", "zoom_in"), N)
    pre = ""
    if vis.get("crop"):  # [x, y, w, h] theo tỉ lệ 0-1: chọn vùng ảnh (bỏ chữ infographic, tập trung chi tiết)
        cx_, cy_, cw_, ch_ = vis["crop"]
        pre = f"crop=iw*{cw_}:ih*{ch_}:iw*{cx_}:ih*{cy_},"
        if min(iw * cw_, ih * ch_) < 700:
            print(f"  CẢNH BÁO: vùng cắt của {Path(src).name} chỉ {int(iw * cw_)}x{int(ih * ch_)} — dễ mờ", file=sys.stderr)
    if frame == "fill":
        fc = (f"[0:v]{pre}scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
              f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W}x{H}:fps={FPS},setsar=1,format=yuv420p[v]")
    else:
        fw = W
        fh = int(round(W * ih / iw))
        if fh > 1500:
            fh, fw = 1500, int(round(1500 * iw / ih))
        fw, fh = fw // 2 * 2, fh // 2 * 2
        cy = int(vis.get("fit_cy", 900))
        fc = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=38,"
              f"eq=brightness=-0.10:saturation=1.1[bg];"
              f"[b]scale={fw * 2}:{fh * 2},zoompan=z='{z}':x='{x}':y='{y}':d=1:s={fw}x{fh}:fps={FPS}[fg];"
              f"[bg][fg]overlay=(W-w)/2:{cy}-h/2:shortest=1,setsar=1,format=yuv420p[v]")
    ff("-loop", 1, "-framerate", FPS, "-t", f"{dur:.3f}", "-i", src, "-filter_complex", fc, "-map", "[v]",
       "-frames:v", N, "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-r", FPS, out)


def render_video(src, dur, vis, out):
    N = int(round(dur * FPS))
    zoom = float(vis.get("zoom", 1.0))
    start = float(vis.get("start", 0))
    speed = float(vis.get("speed", 1.0))
    if vis.get("range"):  # [giây đầu, giây cuối] của 1 shot trong video nguồn -> tự giãn/nén cho vừa cảnh
        a_, b_ = vis["range"]
        start, speed = float(a_), max(0.35, min(2.0, (float(b_) - float(a_)) / dur))
    pr = probe(src)
    loop = ["-stream_loop", "-1"] if pr["duration"] - start < dur * speed else []
    frame = "fill"  # luôn lấp kín khung
    if (pr["height"] or 0) < 1000 and (pr["width"] or 0) < 1900:
        print(f"  CẢNH BÁO: video {Path(src).name} chỉ {pr['width']}x{pr['height']} — có thể mờ khi lấp 1080x1920", file=sys.stderr)
    sw, sh = int(W * zoom) // 2 * 2, int(H * zoom) // 2 * 2
    cx = vis.get("crop_x", 0.5)  # 0..1 vị trí cắt ngang
    if frame == "fit":
        fw = int(W * zoom) // 2 * 2
        base = (f"[0:v]setpts=PTS/{speed},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"gblur=sigma=38,eq=brightness=-0.1[bg];[b]scale={fw}:-2[fg];[bg][fg]overlay=(W-w)/2:{int(vis.get('fit_cy', 900))}-h/2[v0]")
    else:
        base = (f"[0:v]setpts=PTS/{speed},scale={sw}:{sh}:force_original_aspect_ratio=increase,"
                f"crop={W}:{H}:(iw-{W})*{cx}:(ih-{H})*{vis.get('crop_y', 0.5)}[v0]")
    chain, last = [base], "v0"
    for k, c in enumerate(vis.get("cover", [])):
        if c.get("mode", "blur") != "blur":
            continue  # banner/logo vẽ ở lớp chữ
        x, y, w, h = [int(v) for v in c["box"]]
        t0, t1 = c.get("t", [0, dur])
        chain.append(f"[{last}]split[m{k}][n{k}];[n{k}]crop={w}:{h}:{x}:{y},boxblur=22:3[b{k}];"
                     f"[m{k}][b{k}]overlay={x}:{y}:enable='between(t,{t0},{t1})'[c{k}]")
        last = f"c{k}"
    chain.append(f"[{last}]fps={FPS},setsar=1,format=yuv420p[v]")
    ff(*loop, "-ss", f"{start:.3f}", "-i", src, "-filter_complex", ";".join(chain), "-map", "[v]", "-an",
       "-frames:v", N, "-c:v", "libx264", "-preset", "veryfast", "-crf", 16, "-r", FPS, out)


# ---------------- lớp chữ / logo / khung cuối ----------------
def watermark(lay):
    lg = Image.open(B["logo_path"]).convert("RGBA")
    w = 290
    lg = lg.resize((w, int(lg.height * w / lg.width)), Image.LANCZOS)
    pill = Image.new("RGBA", (lg.width + 28, lg.height + 18), (0, 0, 0, 0))
    ImageDraw.Draw(pill).rounded_rectangle([0, 0, pill.width - 1, pill.height - 1], 18, fill=(255, 255, 255, 235))
    pill.alpha_composite(lg, (14, 9))
    cv = canvas()
    place(cv, pill, x=lay["logo_xy"][0], y=lay["logo_xy"][1])
    return cv


def offer_text(plan):
    o = plan.get("offer", {})
    return (o.get("text") or (f"{o['pct']}% OFF TODAY" if o.get("pct") else "SHOP NOW")).upper()


def red_caps(text, size, maxw):
    return text_block(text.upper(), size, 900, maxw, hexrgb(B["colors"]["red"]), stroke=9,
                      stroke_fill=hexrgb(B["colors"]["white"]))


def cart_icon(h, color):
    """Icon giỏ hàng vẽ tay (cao h px)."""
    w = int(h * 1.15)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lw = max(3, h // 9)
    d.line([(0, h * .12), (w * .2, h * .12), (w * .33, h * .66), (w * .88, h * .66)], fill=color, width=lw, joint="curve")
    d.polygon([(w * .24, h * .24), (w * .98, h * .24), (w * .86, h * .56), (w * .32, h * .56)], fill=color)
    r = h * .09
    for cx in (w * .4, w * .8):
        d.ellipse([cx - r, h * .84 - r, cx + r, h * .84 + r], fill=color)
    return im


def sticker_frames(text, dur, outdir, size=60):
    """Sticker SHOP NOW thẳng (không nghiêng/méo): viên đỏ viền trắng + giỏ hàng.
    Giỏ chạy từ trái sang phải, chữ hiện dần theo giỏ; giữ, nảy nhẹ; lặp mỗi 2.4s.
    Trả (thư mục khung hình, rộng, cao)."""
    import math
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob("*.png"):
        f.unlink()
    red, white = hexrgb(B["colors"]["red"]), hexrgb(B["colors"]["white"])
    f = font(size, 900)
    label = text.upper()
    tw = int(f.getlength(label))
    asc, desc = f.getmetrics()
    th = asc + desc
    cart = cart_icon(int(size * 0.95), white)
    padx, pady, gap = int(size * .8), int(size * .38), int(size * .35)
    pw, ph = padx * 2 + tw + gap + cart.width, th + pady * 2
    border = 6
    base_w, base_h = pw + border * 2, ph + border * 2
    cw, ch = int(base_w * 1.14) + 20, int(base_h * 1.3) + 20  # chừa chỗ nảy + bóng

    def pill():
        im = Image.new("RGBA", (base_w, base_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, base_w - 1, base_h - 1], base_h // 2, fill=white)
        d.rounded_rectangle([border, border, base_w - 1 - border, base_h - 1 - border], (base_h - 2 * border) // 2, fill=red)
        return im

    P = pill()
    shadow = Image.new("RGBA", (base_w, base_h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle([0, 0, base_w - 1, base_h - 1], base_h // 2, fill=(0, 0, 0, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    tx0 = border + padx
    cart_end = tx0 + tw + gap
    ty = border + pady - 2
    n = max(1, int(round(dur * FPS)))
    cycle, travel = 2.4, 0.75
    for i in range(n):
        t = i / FPS
        tc = t % cycle
        k = min(1.0, tc / travel)
        k = 1 - (1 - k) ** 3  # chạy nhanh rồi chậm lại
        cx = int(tx0 - cart.width * 0.3 + (cart_end - (tx0 - cart.width * 0.3)) * k)
        im = P.copy()
        reveal = max(0, cx - tx0 - 4)
        if reveal > 0:
            tl = Image.new("RGBA", (tw + 8, th + 8), (0, 0, 0, 0))
            ImageDraw.Draw(tl).text((0, 0), label, font=f, fill=white)
            im.alpha_composite(tl.crop((0, 0, min(reveal, tl.width), tl.height)), (tx0, ty))
        im.alpha_composite(cart, (min(cx, cart_end), border + (ph - cart.height) // 2))
        # bật lên lúc xuất hiện + nảy nhẹ sau khi chữ hiện đủ
        sc = 1.0
        if t < 0.18:
            sc = 0.7 + 0.3 * (t / 0.18)
        elif 1.3 < tc < 1.7:
            sc = 1 + 0.07 * math.sin((tc - 1.3) / 0.4 * math.pi)
        fr = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        sw, sh = int(base_w * sc), int(base_h * sc)
        ox, oy = (cw - sw) // 2, (ch - sh) // 2
        fr.alpha_composite(shadow.resize((sw, sh)), (ox, oy + 8))
        fr.alpha_composite(im.resize((sw, sh), Image.LANCZOS), (ox, oy))
        fr.save(outdir / f"{i:04d}.png")
    return outdir, cw, ch


def end_card(plan, prod_img, lay):
    p = lay["p"]
    cv = Image.new("RGBA", (W, H), hexrgb(B["colors"]["cream"]))
    ec = plan.get("end_card", {})
    top, bottom = p["top"], H - p["bottom"]
    lg = Image.open(B["logo_path"]).convert("RGBA")
    lw = 640
    lg = lg.resize((lw, int(lg.height * lw / lg.width)), Image.LANCZOS)
    y = top + 40
    place(cv, lg, cx=W / 2, y=y)
    y += lg.height + 40
    if prod_img:
        pi = Image.open(prod_img).convert("RGBA")
        if ec.get("image_crop"):  # [x, y, w, h] 0-1, vd cắt hàng balo 4 màu
            cx_, cy_, cw_, ch_ = ec["image_crop"]
            pi = pi.crop((int(pi.width * cx_), int(pi.height * cy_), int(pi.width * (cx_ + cw_)), int(pi.height * (cy_ + ch_))))
        side = 520
        if pi.width / pi.height > 1.4:  # ảnh ngang (hàng nhiều màu): cho rộng gần hết vùng an toàn
            pi = pi.resize((lay["safe_w"] - 60, int(pi.height * (lay["safe_w"] - 60) / pi.width)), Image.LANCZOS)
        else:
            pi.thumbnail((side, side), Image.LANCZOS)
        card = Image.new("RGBA", (pi.width + 24, pi.height + 24), (255, 255, 255, 255))
        card.alpha_composite(pi, (12, 12))
        sh = Image.new("RGBA", (card.width + 40, card.height + 40), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([20, 28, card.width + 20, card.height + 28], 24, fill=(0, 0, 0, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(12))
        place(cv, sh, cx=W / 2, y=y - 20)
        mask = Image.new("L", card.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 24, fill=255)
        card.putalpha(mask)
        place(cv, card, cx=W / 2, y=y)
        y += card.height + 40
    head = (ec.get("headline") or offer_text(plan)).upper()
    hb = red_caps(head, 96, lay["safe_w"] - 40)
    place(cv, hb, cx=W / 2, y=y)
    y += hb.height + 4
    if ec.get("sub"):
        sb = text_block(ec["sub"], 44, 600, lay["safe_w"] - 80, hexrgb(B["colors"]["ink"]), shadow=False)
        if y + sb.height + 10 + 200 <= bottom:  # chỉ hiện dòng phụ khi còn đủ chỗ cho nút (không đè nhau)
            place(cv, sb, cx=W / 2, y=y)
            y += sb.height + 10
        else:
            print("  (khung cuối chật: bỏ dòng phụ để nút Shop now không đè chữ)", file=sys.stderr)
    lay["_end_sticker_cy"] = min(y + 100, bottom - 95)
    return cv


def overlays(plan, voice, lay, segdur_total, prod_img, workdir, profile):
    """Trả danh sách (png, t0, t1)."""
    out, k = [], 0

    q = lambda t: round(t * FPS) / FPS  # mốc đúng khung hình: hết chớp 1 khung khi đổi câu

    def save(cv, t0, t1, blink=None, kind="text"):
        nonlocal k
        t0, t1 = q(t0), q(t1)
        if t1 <= t0:
            return
        k += 1
        f = workdir / f"ov-{profile}-{k:02d}.png"
        cv.save(f)
        out.append((f, t0, t1, blink, kind))

    def add_sticker(t0, t1, cy):
        """Sticker SHOP NOW động: giỏ hàng chạy trái->phải, chữ hiện theo."""
        nonlocal k
        t0, t1 = q(t0), q(t1)
        k += 1
        txt = (plan.get("end_card", {}).get("cta") or B["cta_default"])
        d, cw, ch = sticker_frames(txt, t1 - t0, workdir / f"stk-{profile}-{k:02d}")
        out.append((d, t0, t1, {"x": int(lay["cx"] - cw / 2), "y": int(cy - ch / 2)}, "sticker"))

    vdur = voice["duration"]
    hook = plan.get("hook_title") or {}
    hook_until = float(hook.get("until", 2.6))
    segs0 = plan.get("_segments") or []
    if segs0:  # tiêu đề hook chỉ nằm trong cảnh đầu, không kéo sang cảnh 2 (nhận xét PO)
        hook_until = min(hook_until, segs0[0]["t0"] + segs0[0]["dur"])
    # watermark suốt video (trừ khung cuối)
    if plan.get("watermark", False):  # mặc định KHÔNG để logo trên video (nhận xét PO)
        save(watermark(lay), 0, vdur)
    # hook / tiêu đề chính — dải 1/3 trên
    if hook.get("text"):
        cv = canvas()
        hb = text_block(hook["text"].upper() if hook.get("upper", True) else hook["text"], hook.get("size", 52), 800,
                        min(lay["text_w"], 820), hexrgb(B["colors"]["white"]), box=hexrgb(B["colors"]["navy"], 225),
                        accent=hexrgb(B["colors"]["gold"]), pad=(26, 12), radius=18)
        place(cv, hb, cx=lay["cx"], y=lay["hook_top"])
        save(cv, 0, hook_until)
    # phụ đề theo lời + từ khóa
    lines = voice["lines"]
    for i, ln in enumerate(lines):
        pl = plan["lines"][i]
        t0 = ln["start"]
        t1 = lines[i + 1]["start"] if i + 1 < len(lines) else vdur
        sub = pl.get("sub", pl["text"])
        is_offer = pl.get("role") == "offer"
        if is_offer:
            cv = canvas()
            place(cv, red_caps(pl.get("offer_text") or offer_text(plan), 104, lay["text_w"]), cx=lay["cx"], cy=lay["offer_cy"])
            save(cv, t0, t1)
            add_sticker(t0, t1, lay["sticker_cy"])
        if pl.get("show_sub", not is_offer) and sub:
            parts = chunks(sub)
            if len(parts) > 1 and (t1 - t0) / len(parts) < 0.75:  # cụm quá ngắn -> đổi chữ liên tục, trông như nháy
                parts = chunks(sub, maxchars=24, maxwords=5)
            tot = sum(len(p) for p in parts)
            t = t0
            for p in parts:
                d = (t1 - t0) * len(p) / max(tot, 1)
                # không hiện phụ đề khi hook đang hiện (tránh trùng chữ với tiêu đề)
                if not (hook.get("text") and t < hook_until - 0.05):
                    cv = canvas()
                    sb = text_block(p, plan.get("sub_size", 52), 800, lay["text_w"], hexrgb(B["colors"]["white"]),
                                    stroke=6, stroke_fill=(10, 14, 26, 255))
                    place(cv, sb, cx=lay["cx"], cy=lay["sub_cy"])
                    save(cv, max(t, hook_until if hook.get("text") and t0 < hook_until else t), t + d)
                t += d
        if pl.get("keyword") and not is_offer and not (t0 < hook_until and hook.get("text")):
            cv = canvas()
            kb = text_block(pl["keyword"].upper(), 44, 800, lay["text_w"], hexrgb(B["colors"]["navy"]),
                            box=hexrgb(B["colors"]["gold"], 240), radius=16, pad=(22, 10))
            place(cv, kb, cx=lay["cx"], cy=lay["kw_cy"])
            save(cv, t0, t1)
    # banner/logo che chữ lạ trong cảnh (toạ độ khung 1080x1920)
    for seg in plan.get("_segments", []):
        for c in seg["vis"].get("cover", []):
            mode = c.get("mode", "blur")
            if mode == "blur":
                continue
            x, y, w, h = [int(v) for v in c["box"]]
            a, b = c.get("t", [0, seg["dur"]])
            a, b = max(0.0, a), min(b, seg["dur"])  # chỉ trong cảnh của nó
            cv = canvas()
            if mode == "logo":
                plate = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                ImageDraw.Draw(plate).rounded_rectangle([0, 0, w - 1, h - 1], min(w, h) // 4, fill=(255, 255, 255, 240))
                ic = Image.open(B["icon_path"] if c.get("icon", True) else B["logo_path"]).convert("RGBA")
                ic.thumbnail((int(w * 0.8), int(h * 0.8)), Image.LANCZOS)
                plate.alpha_composite(ic, ((w - ic.width) // 2, (h - ic.height) // 2))
            else:  # banner màu thương hiệu (mỏng, bo góc), có thể kèm chữ
                plate = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                ImageDraw.Draw(plate).rounded_rectangle([0, 0, w - 1, h - 1], min(h // 2, 30),
                                                        fill=hexrgb(B["colors"][c.get("color", "navy")], 240))
                if c.get("text"):
                    tb = text_block(c["text"], int(h * 0.5), 800, w - 20, hexrgb(B["colors"]["white"]), shadow=False)
                    plate.alpha_composite(tb, ((w - tb.width) // 2, (h - tb.height) // 2))
            cv.alpha_composite(plate, (x, y))
            save(cv, seg["t0"] + a, seg["t0"] + b, kind="logo" if mode == "logo" else "banner")
    # khung cuối + sticker nhấp nháy
    save(end_card(plan, prod_img, lay), vdur, segdur_total, kind="end")
    add_sticker(vdur, segdur_total, lay.get("_end_sticker_cy", lay["sticker_cy"]))
    # luật: không bao giờ 2 logo trong cùng một khung
    logos = [o for o in out if o[4] == "logo"]
    wm = plan.get("watermark", False)
    for i, a in enumerate(logos):
        for b in logos[i + 1:]:
            if a[1] < b[2] and b[1] < a[2]:
                sys.exit(f"LỖI: 2 logo cùng lúc ({a[1]}-{a[2]}s và {b[1]}-{b[2]}s) — chỉ được 1 logo mỗi khung")
        if wm and a[1] < vdur:
            sys.exit("LỖI: đang bật watermark và có logo che cùng lúc — chỉ được 1 logo mỗi khung")
    return out


def logo_near_text(box, margin=140):
    """True nếu hộp logo nằm trong/khít vùng chữ (hook, từ khóa, phụ đề, % giảm, sticker) ở bất kỳ bản nào."""
    x, y, w, h = box
    for prof in PROFILES:
        L = layout(prof)
        bands = [(L["hook_top"], L["hook_top"] + 170),
                 (L["kw_cy"] - 50, L["sub_cy"] + 50),
                 (L["offer_cy"] - 130, L["offer_cy"] + 130),
                 (L["sticker_cy"] - 90, L["sticker_cy"] + 90)]
        for a, b in bands:
            if y < b + margin and y + h > a - margin:
                return True
    return False


def sharpness(jpg):
    """Phương sai Laplacian trên ảnh xám (thấp = mờ). < 20 mờ, 20-40 hơi mềm."""
    import numpy as np
    g = np.asarray(Image.open(jpg).convert("L"), dtype=np.float32)
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


# ---------------- ráp ----------------
def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    plan_path = Path(a[0]).resolve()
    pdir = plan_path.parent
    plan = load_json(plan_path)
    voice = load_json(pdir / "voice.json")
    if not voice:
        sys.exit("Chưa có voice.json: chạy scripts/voice.py trước.")
    rel = lambda s: str((pdir / s).resolve()) if not Path(s).is_absolute() else s
    work = pdir / "work"
    work.mkdir(exist_ok=True)
    vdur = voice["duration"]
    end_secs = float(plan.get("end_card", {}).get("secs", 2.0))
    total = round(vdur + end_secs, 3)

    # mốc từng câu -> chia cảnh
    segs, lines = [], voice["lines"]
    for i, ln in enumerate(lines):
        t0 = 0.0 if i == 0 else ln["start"]
        t1 = lines[i + 1]["start"] if i + 1 < len(lines) else vdur
        vis = plan["lines"][i].get("visuals") or []
        if not vis:
            sys.exit(f"Câu {i + 1} chưa có visuals")
        d = (t1 - t0) / len(vis)
        for j, v in enumerate(vis):
            segs.append({"t0": t0 + j * d, "dur": d, "vis": v})
    # luật (nhận xét PO lần 3): mỗi cảnh 2-3s, không chuyển cảnh quá nhanh
    short = [f"cảnh {k} ({s['dur']:.1f}s)" for k, s in enumerate(segs, 1) if s["dur"] < 1.9]
    if short and "--allow-fast" not in a:
        sys.exit("LỖI: cảnh quá nhanh (< 2s): " + ", ".join(short) + " — bớt cảnh cho câu đó hoặc gộp câu")
    # luật: không bao giờ có ô làm mờ hình vuông giữa khung (chỉ được che bằng banner CÓ CHỮ, hoặc zoom/cắt/đổi cảnh)
    for k, s in enumerate(segs, 1):
        for c in s["vis"].get("cover", []):
            if c.get("mode", "blur") == "blur":
                x, y, w, h = c["box"]
                cx_, cy_ = x + w / 2, y + h / 2
                if 0.12 * W < cx_ < 0.88 * W and 0.12 * H < cy_ < 0.88 * H:
                    sys.exit(f"LỖI: cảnh {k} có ô làm mờ giữa khung {c['box']} — cấm. Dùng zoom/crop_x đẩy chữ ra ngoài, "
                             "banner có chữ (mode banner + text), hoặc chọn đoạn không có chữ.")
    # luật: icon logo che chữ lạ không bao giờ nằm sát chữ script/hook/từ khóa -> tự đổi sang làm mờ
    for s in segs:
        for c in s["vis"].get("cover", []):
            if c.get("mode") == "logo" and logo_near_text(c["box"]):
                print(f"  CẢNH BÁO: icon logo {c['box']} sát vùng chữ -> đổi sang làm mờ (blur)", file=sys.stderr)
                c["mode"] = "blur"
    plan["_segments"] = segs

    if "--frames" in a:
        fr = pdir / "frames"
        fr.mkdir(exist_ok=True)
    seg_files = []
    for k, s in enumerate(segs, 1):
        v = s["vis"]
        src = rel(v["src"])
        f = work / f"seg{k:02d}.mp4"
        if v.get("type", "image") == "video":
            render_video(src, s["dur"], v, f)
        else:
            render_image(src, s["dur"], v, f)
        seg_files.append(f)
        if "--frames" in a:
            jp = fr / f"seg{k:02d}.jpg"
            ff("-ss", f"{s['dur'] / 2:.2f}", "-i", f, "-frames:v", 1, "-vf", "scale=540:-2", jp)
            sh = sharpness(jp)
            print(f"  cảnh {k:02d}: {Path(src).name} — độ nét {sh:.0f}{'  ⚠️ MỜ: thay cảnh/ảnh nét hơn' if sh < 20 else ('  (hơi mềm — xem ảnh)' if sh < 40 else '')}")
    if "--frames" in a:
        print(f"OK ảnh từng cảnh -> {pdir / 'frames'} (soát logo / chữ lạ, ghi 'cover' vào plan nếu cần)")
        return
    endseg = work / "seg_end.mp4"
    ff("-f", "lavfi", "-i", f"color=c=0xFAF6EE:s={W}x{H}:r={FPS}:d={end_secs}", "-c:v", "libx264", "-preset", "veryfast",
       "-pix_fmt", "yuv420p", endseg)
    seg_files.append(endseg)
    lst = work / "segs.txt"
    lst.write_text("\n".join(f"file '{f.name}'" for f in seg_files))
    base = work / "base.mp4"
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", base)

    # âm thanh: giọng + nhạc (tự hạ nhạc khi có giọng)
    mus = plan.get("music") or {}
    audio = work / "mix.wav"
    voice_wav = pdir / "voice.wav"
    if not mus.get("file"):
        sys.exit("LỖI: video phải có nhạc — thêm \"music\" vào plan (media_library.py music list/fetch)")
    # SFX: tiếng động khớp hành động trong cảnh + 1 tiếng khi hiện ưu đãi, 1 tiếng khung cuối.
    # LUẬT PO (quan trọng): KHÔNG có âm thanh lặp đều suốt video (vd whoosh mỗi lần chuyển cảnh) — nghe rất khó chịu.
    sfx = []
    auto = plan.get("auto_sfx", {})
    if auto.get("cut"):
        print("  ⚠️ bỏ auto_sfx.cut (whoosh mỗi lần chuyển cảnh): PO cấm âm thanh lặp đều suốt video", file=sys.stderr)
    for k, s in enumerate(segs):
        for e in s["vis"].get("sfx", []):
            sfx.append((s["t0"] + float(e.get("at", 0)), rel(e["file"]), float(e.get("db", -8))))
    for e in plan.get("sfx", []):
        sfx.append((float(e["t"]), rel(e["file"]), float(e.get("db", -8))))
    offer_i = next((i for i, l in enumerate(plan["lines"]) if l.get("role") == "offer"), None)
    if auto.get("offer") and offer_i is not None:
        sfx.append((voice["lines"][offer_i]["start"], rel(auto["offer"]), float(auto.get("offer_db", -6))))
    if auto.get("end"):
        sfx.append((vdur, rel(auto["end"]), float(auto.get("end_db", -8))))
    # chặn âm thanh lặp: cùng 1 file SFX tối đa 2 lần, và tổng SFX tối đa ~1 tiếng / 4 giây
    from collections import Counter
    rep_files = [Path(f).name for f, c in Counter(f for _, f, _ in sfx).items() if c > 2]
    if rep_files:
        sys.exit(f"LỖI: SFX lặp lại > 2 lần ({', '.join(rep_files)}) — PO cấm âm thanh lặp đều suốt video")
    if len(sfx) > max(4, int(total / 4)):
        sys.exit(f"LỖI: quá nhiều SFX ({len(sfx)} tiếng / {total:.0f}s) — chỉ đặt ở vài hành động chính, không rải đều")
    mdb = float(mus.get("db", -21))  # nhạc to, sôi động (nhận xét PO lần 3)
    ins = ["-i", voice_wav, "-i", rel(mus["file"])]
    fc = (f"[1:a]atrim=start={float(mus.get('start', 0))},asetpts=PTS-STARTPTS,atrim=0:{total},volume={mdb}dB,"
          f"afade=t=in:d=0.15,afade=t=out:st={max(total - 1.0, 0)}:d=1.0[m];"
          f"[0:a]apad=whole_dur={total},asplit[v1][v2];"
          f"[m][v2]sidechaincompress=threshold=0.06:ratio=2.5:attack=20:release=300[md];")
    mixin = ["[v1]", "[md]"]
    for n, (t, f, db) in enumerate(sfx):
        ins += ["-i", f]
        ms = int(t * 1000)
        fc += f"[{n + 2}:a]aresample=48000,aformat=channel_layouts=stereo,volume={db}dB,adelay={ms}|{ms}[s{n}];"
        mixin.append(f"[s{n}]")
    fc += (f"{''.join(mixin)}amix=inputs={len(mixin)}:duration=first:normalize=0,"
           f"atrim=0:{total},loudnorm=I=-14:TP=-1.0:LRA=9[a]")
    ff(*ins, "-filter_complex", fc, "-map", "[a]", "-ar", 48000, "-ac", 2, audio)
    print(f"  âm thanh: nhạc {mdb} dB, {len(sfx)} hiệu ứng âm thanh")

    prod_img = rel(plan["end_card"]["image"]) if plan.get("end_card", {}).get("image") else None
    outs = []
    profiles = [x for x in plan.get("profiles", ["facebook", "tiktok"]) if "--only" not in a or x == a[a.index("--only") + 1]]
    for prof in profiles:
        lay = layout(prof)
        ovs = overlays(plan, voice, lay, total, prod_img, work, prof)
        inputs, chain, last = [], [], "0:v"
        for n, (png, t0, t1, extra, kind) in enumerate(ovs, 1):
            en = f"gte(t,{t0})*lt(t,{t1})"  # nửa mở: 2 cụm chữ liền nhau không bao giờ cùng hiện 1 khung
            if kind == "sticker":
                inputs += ["-framerate", FPS, "-i", str(png / "%04d.png")]
                chain.append(f"[{n}:v]setpts=PTS+{t0}/TB[s{n}]")
                chain.append(f"[{last}][s{n}]overlay={extra['x']}:{extra['y']}:eof_action=pass:enable='{en}'[o{n}]")
            else:
                inputs += ["-loop", 1, "-framerate", FPS, "-t", f"{total:.3f}", "-i", png]
                chain.append(f"[{last}][{n}:v]overlay=0:0:enable='{en}'[o{n}]")
            last = f"o{n}"
        chain.append(f"[{last}]format=yuv420p[v]")
        out = pdir / "out" / f"{plan.get('name', pdir.name)}-{prof}.mp4"
        out.parent.mkdir(exist_ok=True)
        script = work / f"fc-{prof}.txt"
        script.write_text(";".join(chain))
        ff("-i", base, *inputs, "-i", audio, "-/filter_complex", script, "-map", "[v]", "-map", f"{len(ovs) + 1}:a",
           "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", 18, "-profile:v", "high",
           "-pix_fmt", "yuv420p", "-r", FPS, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out)
        outs.append(str(out))
        print(f"OK {prof}: {out} ({total:.1f}s)")
    plan.pop("_segments", None)
    save_json(pdir / "build.json", {"outputs": outs, "duration": total, "segments": len(segs)})


if __name__ == "__main__":
    main()
