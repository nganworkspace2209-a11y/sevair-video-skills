# Sổ kinh nghiệm video-ads-maker

Đọc file này TRƯỚC khi viết script hoặc dựng video. Sau mỗi lần làm (mỗi vòng PO nhận xét) thêm một mục vào "Nhật ký theo sản phẩm"
và nếu là bài học dùng lại được thì thêm vào "Bài học chung".

## Bài học chung (từ nhận xét của PO)

### Cách làm việc với PO
- Link/thư mục nguồn: xác nhận đúng thư mục, đúng sản phẩm, và **hỏi quyền dùng** nếu file trông như tải từ mạng xã hội (snapgram.io, ssstik…).
- Chỉ làm đúng nền tảng và số lượng PO yêu cầu (vd "chỉ Facebook Reels", "chỉ 1 video").
- PO muốn **thấy logic** trước khi quyết: khi chọn cảnh đầu / hook, trình bày ứng viên + tiêu chí chấm + nguồn, rồi để PO chọn.
- Mọi nhận xét mới → ghi luật vào SKILL.md + build.py ngay, commit, để phiên sau không lặp lỗi.

### Hook và script
- **Không tự nghĩ hook.** Chỉ dùng hook (a) đã chứng minh từ ad chạy lâu (`hooks.json`, ghi page + số ngày chạy) hoặc (b) hook/công thức PO đưa (`po-hooks.json`). Hook tự nghĩ trước đây bị chê: chung chung, ra lệnh ("Stop."), nhạt.
- 5 công thức hook PO thích + câu mồi giữa video + khẩu hiệu cố định: xem `hooks/po-hooks.json`.
- Script phải khớp nghĩa từng cảnh: xem footage trước, viết sau.
- Không bịa số liệu (số bán, đánh giá, dung tích, thời gian) — chỉ dùng điều trang sản phẩm nói.

### Hình
- Nguồn có cảnh vấn đề (problem) → mở đầu script bằng chính vấn đề đó làm hook (PO dặn 2027-01-01), rồi mới tới giải pháp.
- Cảnh đầu: người thật cầm/dùng sản phẩm, thấy công dụng trong 2s, chuyển động mạnh, giống mẫu shop, sạch. Không mở bằng ảnh tĩnh.
- Nhấn công dụng chủ lực bằng cảnh khách dùng thật (balo hút chân không → xếp đồ + máy bơm).
- Không cảnh mâu thuẫn công dụng (có máy bơm thì không có cảnh tay ép).
- Không cắt xén sản phẩm (nhất là khung cuối nhiều màu). Không ô mờ giữa khung. Không 2 logo một khung, không logo trên video.
- Mỗi cảnh 2-3 giây. Ưu tiên video real > ảnh shop > stock/AI. Chữ có sẵn trong nguồn: zoom + `crop_y`, không che mờ.

### Kỹ thuật (lỗi đã gặp)
- `say` có lúc treo vô hạn → voice.py canh 30s rồi chạy lại (tối đa 4 lần).
- Câu < 1.9s sẽ bị build.py chặn: thêm vài từ (giữ ý) hoặc gộp câu; câu có 2 cảnh cần ≥ 3.8s. Câu ngắn đứng riêng ("Lock it with the TSA lock,") nên gộp với câu sau.
- Clip liền mạch nhiều shot (vd grji 4.02-6.4 = laptop → khóa) dùng 1 `range` thay vì 2 cảnh ngắn.
- Ảnh kiểm tra cũ lấy khung lệch muộn ~0.5 nhịp (nhãn giờ sai) → đã sửa check.py; nghi lỗi thời gian thì trích đúng khung bằng `-ss` sau `-i` để xem tận mắt.

- `frame:"pad"` giờ tự chừa lề 16% (zoom không cắt mép sản phẩm) và nhận cả ảnh cao hơn 9:16. Ảnh nhiều màu: cắt sát từng sản phẩm, đặt cạnh nhau, `pad_cy` ~0.3 để nằm trên phụ đề.

- Giọng đọc: voice.py từng kẹt ở tốc độ tối thiểu 190 → video ngắn đọc 226-244 từ/phút (quá nhanh). Đã hạ mức tối thiểu xuống 172; nhắm 205-215 từ/phút.
- Ảnh shop chụp trong xe (nền tối, không trơn) mà lấp kín 9:16 sẽ cắt mất đầu sản phẩm → dùng `frame:"pad"` (thành thẻ ảnh trên nền màu lấy từ ảnh).

- `range` phải lấy theo **mốc chuyển shot đo bằng máy** (`select='gt(scene,0.25)'`), không ước lượng từ ảnh 1 giây/khung — lệch 0.5s là lóe nửa giây cảnh khác (809d: cửa đập vào thanh bắt đầu ở 15.47, không phải 15.0).
- Cảnh camera tua nhanh > 1.5 lần trông giật: cắt `range` ngắn lại cho speed ~1.0-1.3.

### Chữ và âm thanh
- ⛔ **Không âm thanh lặp đều suốt video** (PO dặn, quan trọng): bỏ whoosh mỗi lần chuyển cảnh; SFX chỉ 2-4 tiếng ở hành động chính, mỗi file tối đa 2 lần.
- Hook nhỏ, sát trên, chỉ ở cảnh 1; phụ đề thấp (1/5-2/5 từ đáy), ẩn khi hook hiện; chữ không nháy khi chuyển cảnh.
- "% OFF" chữ hoa, đậm, đỏ; sticker Shop now viên thuốc đỏ viền trắng, giỏ hàng chạy trái→phải hé chữ.
- Giọng có cảm xúc (mood từng câu), giọng NỔI hơn nhạc (nhạc ~-21 dB); luôn có nhạc; SFX khớp hành động, nhỏ.

## Nhật ký theo sản phẩm

### 2026-12-31 — Balo hút chân không (backpack-vacuum), $169.99 / giảm 40%
- Nguồn: thư mục `backpack product` (6 video, PO xác nhận có quyền) + ảnh shop.
- v3→v6 qua nhận xét lần 3-6: thêm SFX, khung cuối 4 màu không cắt, nhạc nhỏ lại, nhấn máy bơm, mở đầu cảnh A (2yt48p0c3hmb 3.4-6.0s: người thả cả chồng đồ vào balo), bỏ cảnh tay ép (grji 2.4-3.95s).
- Cảnh tốt dùng lại: xếp đồ dqwhq 1.0-3.1 (zoom 1.35, crop_y 1.0); gắn bơm iz0be 9.0-11.3 (zoom 1.4, crop_y 1.0); xẹp 66kvn 9.4-11.4; khóa TSA grji 5.3-6.4; khoang hành lý grji 7.8-10.0; laptop grji 4.0-5.25.
- Tránh: 2yt 15-20s (túi logo "V"), 2yt 31-36s (balo xanh khác mẫu), kbbl (chữ "Carry-Ons in 2024" sát sản phẩm), grji 2.4-3.95 (tay ép).
- Hook: v5/v6 "A week of clothes. One backpack." Sau đó PO gửi 5 hook mẫu (seat cover) → 18 hook mới, PO chọn 5 để viết script (xem po-hooks.json).
- 5 script theo 5 hook PO chọn (KB1-KB5) đã dựng: projects/backpack-kb1..kb5/out/*.mp4 (22-25s). Cảnh "đồ vào ngăn hút" mới: 66kvn 5.0-8.5 (đúng nghĩa). Mở đầu cảnh A cho KB1,2,4,5; cảnh B (66kvn 3.4-6.0) cho KB3.

### 2027-01-01 — Thanh chắn cửa xe (car-door), $57.95 / giảm 40% (Buy 1; Buy 3 tới 54%)
- Nguồn: thư mục `car protector` (4 video snapgram.io, 720p, đều có chữ sẵn ~1/5 trên → zoom 1.4 + crop_y 1.0 cắt sạch). PO chưa trả lời câu hỏi quyền dùng, chỉ bảo "dựng thử".
- 091btge5ix1y: thanh nâu đầu đồng KHÁC mẫu shop → không dùng cảnh có sản phẩm.
- Cảnh tốt: cầm thanh gấp ax5v 6-8 (mở đầu, "nhỏ"); kéo dài dọc xe xanh 809d 9.5-12; móc lên xe trắng vn8c 4-7; cửa đỏ mở sang ax5v 12-13.9; cửa đập vào thanh 809d 15-18.5. Tránh 809d 8-10 (nhoè, nét 40).
- Script 2 (công thức PO số 2 "I never thought something this small could save my doors!") → car-door-s2-facebook.mp4 21.6s, 3 SFX. Thư viện hook đã chứng minh chưa có ngách phụ kiện ô tô → nên chạy meta-ads-library ("car door protector", "car accessories") để có hook đã chứng minh.
- Script mở bằng vấn đề (P1 "Kids don't care about your car": vn8c 0-3 + 091bt 0-4 camera) PO duyệt → car-door-p1-facebook.mp4 21.9s. Cảnh vấn đề zoom 1.4 + crop_y 1.0 sạch chữ.
- Script 5 "Cheaper than fixing a dent" (ax5v 0-5.9 vấn đề bãi siêu thị) PO duyệt → car-door-p5-facebook.mp4 23.8s. Ảnh 07 (hộc cửa) dùng pad.
- Script 9 "Protect your car before it happens" (091bt 0.6-3.4 + 809d 3.5-7 camera) PO duyệt → car-door-p9-facebook.mp4 24.2s. Sửa lóe cảnh 809d 15.0→15.55 ở P9 và P1 (P1 dựng lại).
