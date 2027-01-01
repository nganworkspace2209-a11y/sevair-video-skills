#!/bin/bash
# Cài lần đầu: venv Python riêng (Pillow, numpy), kiểm ffmpeg và giọng đọc Mac.
set -e
cd "$(dirname "$0")"
PY=$(command -v python3.12 || command -v python3)
[ -n "$PY" ] || { echo "❌ Chưa có Python 3: brew install python"; exit 1; }
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt && echo "✅ Python: Pillow, numpy"
if command -v ffmpeg >/dev/null 2>&1 || [ -x "$HOME/.video-tools/bin/ffmpeg" ]; then echo "✅ ffmpeg"; else echo "❌ Chưa có ffmpeg: brew install ffmpeg"; fi
echo "Tải lại nhạc / hiệu ứng âm thanh / video stock còn thiếu (Mixkit, miễn phí cho quảng cáo)…"
.venv/bin/python scripts/media_library.py restore || echo "⚠️ Tải kho media lỗi — chạy lại: .venv/bin/python scripts/media_library.py restore"
.venv/bin/python scripts/voice.py --voices | head -1
echo "Gợi ý: giọng Premium nghe tự nhiên hơn — Cài đặt hệ thống > Trợ năng > Nội dung được đọc > Giọng hệ thống > Quản lý giọng."
