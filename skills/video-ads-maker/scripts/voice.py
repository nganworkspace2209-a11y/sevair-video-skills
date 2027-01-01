#!/usr/bin/env python3
"""Giọng đọc tiếng Anh bằng macOS `say` — cắt sạch khoảng lặng giữa các câu, đọc nhanh, đều tiếng.

    .venv/bin/python scripts/voice.py projects/<tên>/plan.json            tạo voice.wav + voice.json (mốc giờ từng câu)
    .venv/bin/python scripts/voice.py --voices                            liệt kê giọng tiếng Anh tốt trong máy
    .venv/bin/python scripts/voice.py --audition "Your line here" [out]   đọc thử câu đó bằng các giọng tốt nhất

plan.json cần: "voice": {"name": "Ava (Premium)", "rate": 200, "gap": 0.05, "target": 23.5}, "lines": [{"text": ...}, ...]
- Mỗi câu đọc riêng, cắt im lặng đầu/cuối, ghép lại với khe `gap` giây (mặc định 0.05 — gần như liền).
- Cảm xúc (tránh giọng AI đều đều): mỗi câu có thể đặt "mood": hook | excited | warm | proof | urgent
  -> đổi tốc độ, cao độ (pitch) và độ lớn riêng câu đó; "pause_after": giây nghỉ nhấn sau câu (vd 0.18 sau hook).
  Không đặt mood thì tự gán: câu 1 = hook, câu offer = urgent, còn lại xen kẽ excited/warm.
  Dấu câu cũng tạo cảm xúc với giọng Premium: "!" hào hứng, "?" hỏi lên giọng, "—" / "..." ngắt nhấn.
- Có "target" (giây): tự tăng/giảm tốc độ đọc (giới hạn 172–235; nhắm 205-215 từ/phút, trên 225 là quá nhanh) cho khớp độ dài.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from common import FFMPEG, ff, load_json, probe, save_json

PREFERRED = ["Ava (Premium)", "Zoe (Premium)", "Evan (Enhanced)", "Ava (Enhanced)", "Jamie (Premium)",
             "Samantha", "Alex", "Daniel"]


def voices():
    out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    vs = []
    for l in out.splitlines():
        m = re.match(r"^(.+?)\s{2,}(en_[A-Z]{2})\s", l)
        if m:
            vs.append((m.group(1).strip(), m.group(2)))
    names = [v[0] for v in vs]
    good = [p for p in PREFERRED if p in names]
    return good, vs


# tốc độ x, cao độ x, độ lớn dB
MOODS = {"hook": (0.95, 1.035, 1.5), "excited": (1.05, 1.03, 1.0), "warm": (0.97, 0.985, 0.0),
         "proof": (1.0, 1.0, 0.0), "urgent": (1.08, 1.045, 2.0), "neutral": (1.0, 1.0, 0.0)}


def auto_mood(i, n, line):
    if line.get("mood"):
        return line["mood"]
    if i == 1:
        return "hook"
    if line.get("role") == "offer" or i == n:
        return "urgent"
    return "excited" if i % 2 == 0 else "warm"


def say_line(text, voice, rate, wav, mood="neutral"):
    sp, pitch, gain = MOODS.get(mood, MOODS["neutral"])
    rate = rate * sp
    with tempfile.TemporaryDirectory() as td:
        aiff = Path(td) / "l.aiff"
        for attempt in range(4):  # `say` đôi khi treo vô hạn: canh 30s rồi chạy lại
            try:
                subprocess.run(["say", "-v", voice, "-r", str(int(rate)), "-o", str(aiff), text], check=True, timeout=30)
                break
            except subprocess.TimeoutExpired:
                print(f"  say treo (lần {attempt + 1}), chạy lại: {text[:40]}", file=sys.stderr)
        else:
            sys.exit("LỖI: say treo 4 lần liền — mở lại máy hoặc thử giọng khác")
        # cắt im lặng đầu + cuối (đảo chiều để cắt đuôi), 48 kHz mono
        trim = ("silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.02,"
                "areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.04,areverse")
        fx = trim
        if abs(pitch - 1) > 0.001:  # nâng/hạ cao độ, giữ nguyên tốc độ
            fx += f",asetrate={int(48000 * pitch)},aresample=48000,atempo={1 / pitch:.4f}"
        if gain:
            fx += f",volume={gain}dB"
        ff("-i", aiff, "-af", "aresample=48000," + fx, "-ar", 48000, "-ac", 1, wav)
    return probe(wav)["duration"]


def render(plan, out_dir, rate):
    v = plan.get("voice", {})
    name, gap = v.get("name") or voices()[0][0], float(v.get("gap", 0.05))
    out_dir = Path(out_dir)
    parts, timings, t = [], [], 0.0
    n = len(plan["lines"])
    for i, line in enumerate(plan["lines"], 1):
        wav = out_dir / f"line{i:02d}.wav"
        mood = auto_mood(i, n, line)
        d = say_line(line["text"], name, rate, wav, mood)
        pause = float(line.get("pause_after", 0.15 if mood == "hook" else 0))
        if pause:  # nghỉ nhấn sau câu: nối im lặng vào cuối file câu
            tmp = wav.with_suffix(".p.wav")
            ff("-i", wav, "-af", f"apad=pad_dur={pause}", tmp)
            tmp.replace(wav)
        timings.append({"i": i, "text": line["text"], "mood": mood, "start": round(t, 3), "end": round(t + d, 3)})
        parts.append(wav)
        t += d + pause + gap
    total = t - gap
    return name, gap, parts, timings, total


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == "--voices":
        good, all_ = voices()
        print("Giọng nên dùng (theo thứ tự):", ", ".join(good))
        print("Tất cả giọng tiếng Anh:", ", ".join(f"{n} [{l}]" for n, l in all_))
        return
    if a[0] == "--audition":
        text = a[1] if len(a) > 1 else "Turn your blank wall into the room everyone talks about."
        out = Path(a[2] if len(a) > 2 else "audition")
        out.mkdir(parents=True, exist_ok=True)
        for n in voices()[0][:5]:
            f = out / (re.sub(r"\W+", "-", n).strip("-") + ".wav")
            d = say_line(text, n, 200, f)
            print(f"{n}: {d:.1f}s -> {f}")
        return

    plan_path = Path(a[0])
    plan = load_json(plan_path)
    out_dir = plan_path.parent / "voice"
    out_dir.mkdir(exist_ok=True)
    v = plan.get("voice", {})
    rate = float(v.get("rate", 200))
    target = v.get("target")
    for _ in range(4):
        name, gap, parts, timings, total = render(plan, out_dir, rate)
        if not target or abs(total - target) <= 0.6:
            break
        new = max(172, min(235, rate * total / target))  # 172: câu ngắn vẫn đọc rõ, không quá nhanh
        if abs(new - rate) < 2:
            break
        rate = new
    # ghép + chuẩn hoá âm lượng giọng
    lst = out_dir / "list.txt"
    silence = out_dir / "gap.wav"
    ff("-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", gap, silence)
    lines = []
    for i, p in enumerate(parts):
        lines.append(f"file '{p.name}'")
        if i < len(parts) - 1:
            lines.append(f"file '{silence.name}'")
    lst.write_text("\n".join(lines))
    raw = out_dir / "voice_raw.wav"
    ff("-f", "concat", "-safe", 0, "-i", lst, "-c", "copy", raw)
    final = plan_path.parent / "voice.wav"
    ff("-i", raw, "-af", "highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.2:g=2.5,"
       "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=11",
       "-ar", 48000, "-ac", 1, final)
    words = sum(len(l["text"].split()) for l in plan["lines"])
    info = {"voice": name, "rate": round(rate), "gap": gap, "duration": round(probe(final)["duration"], 2),
            "words": words, "wpm": round(words / max(total, 1) * 60), "lines": timings}
    save_json(plan_path.parent / "voice.json", info)
    print(f"OK giọng {name}, tốc độ {info['rate']}, {info['duration']}s, {info['wpm']} từ/phút -> {final}")


if __name__ == "__main__":
    main()
