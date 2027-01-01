---
name: video-ads-maker
description: "Làm video quảng cáo 25 giây cho sản phẩm Shopify của Sevair Deco (shop bán ở Mỹ) theo 2 mục: (1) đọc link sản phẩm, lấy hook từ thư viện hook của ad chạy lâu (skill meta-ads-library), viết 3 script tiếng Anh ~25s có hook, công dụng, % giảm hôm nay (tự tính từ giá gốc/giá giảm trên trang) và CTA để người dùng duyệt; (2) dựng video 9:16 theo script đã duyệt: giọng đọc Mac nhanh không khoảng lặng, nhạc không bản quyền (kho tự tích luỹ), chữ đặt theo vùng an toàn Facebook Reels, logo + màu + font thương hiệu, khung cuối có % giảm + Shop now, xuất bản Facebook và bản TikTok. Dùng khi người dùng nói: làm video quảng cáo, video ads, tạo video cho sản phẩm, viết script quảng cáo cho link này, script 25s, làm video theo hook đối thủ, video reels quảng cáo, video tiktok quảng cáo, dựng video từ script, video-ads-maker."
---

# video-ads-maker — script → duyệt → video quảng cáo

Thư mục skill: `~/.claude/skills/video-ads-maker` (đường tắt tới thư mục `skills/video-ads-maker` của repo này).
Mọi lệnh chạy từ thư mục đó, Python là `.venv/bin/python` (chưa có `.venv`: chạy `bash setup.sh`).
Mỗi sản phẩm một thư mục `projects/<tên>/` (git bỏ qua). Báo người dùng đường dẫn đầy đủ.
Trả lời người dùng bằng tiếng Việt, ngắn; script và chữ trên video bằng **tiếng Anh**.

## Ranh giới về hình ảnh (bắt buộc)
- **Không dùng hình/video của đối thủ làm cảnh trong video**, kể cả khi che logo, và **không chèn logo Sevair Deco lên hình sản phẩm của người khác**: khách sẽ thấy sản phẩm không phải hàng shop giao, và đó là lấy video người khác rồi giấu nguồn. Nếu người dùng yêu cầu, nói ngắn lý do và dùng các nguồn hợp lệ bên dưới.
- Video đối thủ (tải từ Instagram bằng skill `ig-reel-download`) chỉ dùng làm **mẫu**: nhịp cắt, góc máy, cách mở 3 giây đầu (`refscan.py`).
- Nguồn cảnh hợp lệ: (1) ảnh sản phẩm trên trang Shopify của shop (`product.py` tải về), (2) video stock Free License trong kho (`media_library.py stock`), (3) video người dùng có quyền dùng (tự quay, nhà cung cấp gửi, KOL đã trả tiền) — hỏi nếu không rõ.
- Người dùng đưa **thư mục video nguồn**: trước khi dựng, liệt kê từng file (độ dài, khổ, ảnh lưới khung hình) và xác nhận với người dùng (a) đúng thư mục, (b) **video có đúng mẫu sản phẩm của shop không** (so với ảnh trên trang: màu, chi tiết, khoá…), (c) quyền dùng. Tên file kiểu `snapgram.io_…`, `ssstik…`, `SnapTik…`, `savefrom…` là video tải từ mạng xã hội của người khác → hỏi rõ nguồn/quyền; chưa có quyền thì chỉ dùng làm mẫu.
- Mọi cảnh vẫn phải **soát logo/chữ lạ** (bước 2.4): còn logo/chữ của bên thứ ba thì zoom nhẹ, che (blur / banner mỏng màu thương hiệu / icon ngôi nhà Sevair trên nền trắng), hoặc thay cảnh khác.

## MỤC 0 — Đọc kinh nghiệm trước
Mở `library/kinh-nghiem.md` (bài học từ mọi lần PO nhận xét + cảnh tốt/xấu theo sản phẩm) và `library/hooks/po-hooks.json`.
**Sau mỗi lần làm** (mỗi vòng nhận xét): ghi bài học + nhật ký vào `kinh-nghiem.md`, hook mới/hook PO đưa vào `po-hooks.json`
(`reference` = mẫu PO, `generated` = hook đã viết kèm `status`, `used` = hook đã lên video + kết quả), rồi commit thư mục skill.

## MỤC 1 — Viết script để duyệt (mặc định 3, hoặc đúng số PO yêu cầu)

### 1.1 Đọc sản phẩm
```bash
.venv/bin/python scripts/product.py "<link sản phẩm>" --project <tên-ngắn>
```
Lấy tên, mô tả, gạch đầu dòng công dụng, giá bán, giá gốc (`compare_at`), **`discount_pct` = % giảm hôm nay**, ảnh (`projects/<tên>/images/`).
- `discount_pct` null (shop không đặt giá gốc): hỏi người dùng có giảm không; **không tự bịa số %**.
- Biến thể khác nhau % khác nhau: dùng biến thể trong link (`?variant=`), có `max_discount_pct` thì có thể nói "up to X% off".
- Lỗi 429 (Shopify tạm chặn): đợi vài phút chạy lại.
Mở 2-3 ảnh sản phẩm bằng Read để hiểu sản phẩm trông thế nào (chất liệu, màu, kích thước, bối cảnh).

### 1.2 Thư viện hook (cần ≥ 30 hook khác nhau)
**Luật nguồn hook (PO dặn, bắt buộc):** hook chỉ được lấy từ (a) hook đã chứng minh — ad chạy lâu trong `hooks.json` (ghi page + số ngày chạy),
hoặc (b) hook/công thức PO đưa trong `po-hooks.json` (ghi "theo công thức PO số …"). **Không tự nghĩ hook không có nguồn.**
Khi PO hỏi "chọn hook thế nào": trình bày bảng hook ứng viên + nguồn + tiêu chí chấm (ad ≥150 ngày, đúng thông điệp PO muốn,
cảnh đầu minh hoạ được, ≤ 9-12 từ, gọi đúng đối tượng, mở câu hỏi mà cảnh sau trả lời).
```bash
.venv/bin/python scripts/hooks.py --niche "<ngách, vd metal wall art>" --list 40
```
- In ra `CẦN THÊM HOOK` (dưới 30): **chạy skill `meta-ads-library` trước** để thu thêm: quét 2-4 từ khóa ngách và từ khóa rộng hơn (vd "metal wall art", "wall decor", "home decor gift", page đối thủ), mỗi từ `scrape.js --max 60 --country US`, rồi `video-scripts.js` (top 10-15 video) và làm đủ bước agent điền chữ trên hình/kiểu hook trong skill đó. Chạy lại `hooks.py` tới khi đủ 30 (hoặc báo người dùng nếu ngách quá ít video và dùng hook ngách gần).
- Đủ 30: dùng lại thư viện, không cần quét lại (trừ khi người dùng muốn hook mới).

### 1.3 Viết 3 script (mỗi script ~25 giây)
**Có video nguồn thì xem cảnh TRƯỚC rồi mới viết** (nhận xét PO lần 3): tách shot (`ffmpeg … select='gt(scene,0.25)'`), ghi mỗi shot cho thấy gì (xếp đồ, ấn xẹp, khóa, nước…), rồi viết **mỗi câu khớp đúng ý nghĩa cảnh đi cùng** — lời nói về cái khách đang thấy. Không viết lời trước rồi ghép cảnh đại.
Quy tắc:
- **Độ dài**: giọng Mac đọc nhanh ~210-220 từ/phút → **70-78 từ** cho phần lời (~21-22s) + khung cuối 2s ≈ 24-25s. Đếm từ.
- **Nhấn đúng công dụng chủ lực** của sản phẩm (vd balo hút chân không → máy bơm hút khí): phải có **cảnh khách thật xếp đồ vào và dùng tính năng đó**, chiếm phần lớn video (nhận xét PO lần 4).
- **Ưu tiên nguồn cảnh**: video quay thật (thư mục người dùng đưa) → ảnh sản phẩm → video AI/stock. Càng nhiều cảnh real càng tốt.
- **Cấu trúc gợi ý**: cảnh 1 người thật cầm/dùng sản phẩm + hook (~2.5s) → **ngay sau đó** cảnh khách xếp đồ → dùng tính năng chính (cận cảnh) → kết quả → 1-2 điểm phụ → ưu đãi → khung cuối.
- **Không dùng cảnh mâu thuẫn với công dụng** (nhận xét PO lần 6): sản phẩm có máy bơm hút khí thì KHÔNG chèn cảnh tay ép/đè balo cho xẹp — người xem sẽ nghĩ phải ép bằng tay. Soát cả đầu/cuối mỗi đoạn `range` (tay vuốt, ép lúc cuối clip cũng tính). Mỗi cảnh phải ủng hộ đúng thông điệp chính.
- **Nguồn mở đầu bằng VẤN ĐỀ → script mở đầu bằng chính vấn đề đó (PO dặn 2027-01-01, ưu tiên hơn 5 tiêu chí dưới):** nếu video nguồn có cảnh "problem" (camera hầm xe, cửa xe bên cạnh đập vào, trẻ con mở cửa, đồ không vừa…), câu hook + cảnh 1 (0-3s, tối đa 2 cảnh vấn đề ~5s) là **vấn đề nguồn đưa ra** — chữ hook nói đúng vấn đề đang thấy (học từ chữ/caption vấn đề của nguồn, viết lại, không chép emoji). Ngay sau đó: "Here's the fix" → sản phẩm giải quyết → kết quả → ưu đãi. Cảnh vấn đề không có sản phẩm thì không cần giống mẫu shop.
- **Chọn cảnh mở đầu (nhận xét PO lần 5)** — KHÔNG mở bằng ảnh sản phẩm tĩnh (không hook mắt). Gom 4-6 cảnh ứng viên từ video thật, làm ảnh so sánh, chấm 5 tiêu chí rồi gửi PO chọn:
  1. Có **người thật** cầm/thao tác sản phẩm (thấy cả người tốt hơn chỉ thấy tay);
  2. Thể hiện **công dụng chính trong 2 giây đầu** (vd thả cả chồng đồ vào balo);
  3. **Chuyển động mạnh/gây bất ngờ** ngay khung đầu;
  4. **Giống mẫu shop** (màu, chi tiết; không logo hãng khác);
  5. **Sạch**: không chữ sẵn che sản phẩm, đủ nét.
  Hook chữ nói đúng điều cảnh đang cho thấy (vd "A WEEK OF CLOTHES. ONE BACKPACK."). Trong 5 giây đầu phải thấy đủ chuỗi: người thật → dùng → kết quả.
- **Mở đầu phải đặc sắc**: cảnh người thật như trên; ảnh sản phẩm nền trơn (`"frame": "pad"`, không cắt mép) chỉ dùng khi không có video người dùng, hoặc ở cảnh ưu đãi/khung cuối.
- **5 công thức hook PO thích** (giọng người dùng thật, ngôi "I/you", có dấu chấm than, gọi tên loại sản phẩm để đúng người tự dừng lại, hứa "xem đi" chứ chưa kể tính năng):
  1. Bằng chứng số đông + "giờ tôi hiểu vì sao": "Over [số THẬT] of these [loại SP] sold, and now I understand why!" — chỉ dùng khi có số bán/đánh giá thật.
  2. Bất ngờ với món bình thường: "I never thought a [loại SP] could do this much!"
  3. Gọi nỗi đau có điều kiện: "If your [thứ] always [nỗi đau], you need to see this!"
  4. Khám phá tốt nhất (nói giảm "might be" cho đáng tin): "This might be the smartest [loại SP] I've ever found for [dịp]!"
  5. So với hàng thường: "Why settle for an ordinary [loại SP] when you can have one that [lợi ích lớn]?"
  Giữ chân giữa video bằng câu mồi thứ 2 ("But my favorite part?", "Wait till you see…") ngay trước tính năng chủ lực; kết bằng 1 câu khẩu hiệu ngắn cố định + "[X]% OFF today. Shop now!"
- **Hook (câu 1, ≤ 3s, ≤ 12 từ)**: học từ một hook cụ thể trong thư viện (ghi rõ học từ ad nào: page, số ngày chạy) hoặc theo công thức/hook PO đưa. Viết lại theo sản phẩm, **không chép nguyên văn**. 3 script dùng **3 kiểu hook khác nhau** (vd gọi đúng người dùng/không gian, trước-sau, bằng chứng xã hội, câu hỏi, gây tò mò, quà/dịp).
- **Thông điệp PO muốn nhấn** (vd balo: nhanh, gọn, nhẹ, nhét nhiều mà ít chỗ, cho người hay đi du lịch) phải nghe rõ trong lời và thấy rõ trong cảnh.
- **Thân**: 3-4 **công dụng/lợi ích** lấy từ mô tả sản phẩm (chất liệu, kích thước, lắp đặt, độ bền, dịp tặng…), viết theo lợi ích cho khách ("turns a blank wall into…", "hangs in 2 minutes"). Không hứa điều trang sản phẩm không nói.
- **Offer + CTA (câu cuối)**: "{discount_pct}% off today" + kêu gọi ("Tap Shop Now"). % phải đúng `discount_pct`.
- Mỗi câu ≤ 12 từ, nhịp nhanh, không câu đệm, không "um/so/well". Viết số như đọc ("thirty percent") trong lời, còn `sub` (chữ trên màn hình) ghi "30%".
- Tránh: cam kết tuyệt đối, so sánh hạ thấp đối thủ, tên/nhãn hiệu của bên khác (logo đội thể thao, nhân vật có bản quyền).

**Trả người dùng dạng bảng trong chat** (không làm HTML), mỗi script một bảng:

| Giây | Lời đọc (tiếng Anh) | Chữ trên màn hình | Cảnh gợi ý |
|---|---|---|---|

Trên mỗi bảng ghi: tên script, kiểu hook + nguồn hook (ad nào / công thức PO số mấy), số từ, thời lượng ước tính. Cuối cùng hỏi người dùng chọn script nào / sửa gì. **Chưa làm video cho tới khi người dùng duyệt.**

## MỤC 2 — Dựng video theo script đã duyệt

### 2.1 Video mẫu (nếu người dùng đưa video Instagram đối thủ)
Tải bằng skill `ig-reel-download`, rồi:
```bash
.venv/bin/python scripts/refscan.py <video1.mp4> [video2.mp4] --out projects/<tên>/ref
```
Đọc nhịp (giây/cảnh, cắt cảnh đầu lúc nào), mở `ref*-hook.jpg`, `ref*-sheet.jpg` để học góc máy và cách mở đầu. Dùng để quyết số cảnh mỗi câu và kiểu chuyển động — **không đưa file này vào video**.

### 2.2 Nhạc + hiệu ứng âm thanh (kho tự tích luỹ)
**Nhạc là NỀN sôi động, giọng nói phải nổi bật** (nhận xét PO lần 4 — lần 3 nhạc -10 dB bị quá to): `db` khoảng -20 đến -22, tự hạ thêm khi có giọng; SFX nhỏ (-10 đến -20 dB), không lấn giọng; chọn bài tag energetic / dance / edm / powerful; `start` đặt ngay trước đoạn "drop" (đo bằng ebur128 short-term: đoạn ổn định ~-13 LUFS là đoạn đầy beat). Video không có nhạc → build.py dừng.
**SFX khớp hành động** cho "sướng tai":
```bash
.venv/bin/python scripts/media_library.py sfx list
.venv/bin/python scripts/media_library.py sfx fetch --tag whoosh --n 5     # whoosh, air, click, lock, splash, pop, cash, coins, impact
```
**⛔ LUẬT QUAN TRỌNG (PO dặn, lưu kỹ): KHÔNG BAO GIỜ có hiệu ứng/âm thanh lặp đi lặp lại đều đặn suốt video** — vd tiếng "vút/quẹt" (whoosh) ở mọi lần chuyển cảnh từ đầu tới cuối, hay bất kỳ tiếng động nào lặp theo nhịp. Nghe rất khó chịu. build.py tự bỏ `auto_sfx.cut` và báo LỖI khi một file SFX dùng > 2 lần hoặc quá 1 tiếng / 4 giây. SFX chỉ đặt ở **vài hành động chính** (2-4 tiếng cả video), mỗi tiếng khác nhau.
Trong plan: `"auto_sfx": {"offer": tiếng xu/ting khi hiện % giảm, "end": pop khi khung cuối}` (KHÔNG dùng `"cut"`), `"sfx": [{"t": 0, "file": impact}]` cho cú mở đầu (tuỳ), và `sfx` theo từng cảnh video (xì hơi lúc ấn xẹp, click lúc khóa, splash lúc nước…). Kiểm tên SFX trong `sfx list` cho đúng hành động; bỏ SFX tải nhầm.
```bash
.venv/bin/python scripts/media_library.py music list                       # xem kho
.venv/bin/python scripts/media_library.py music fetch --tag upbeat --n 4   # kho chưa có bài hợp -> tải thêm
```
Tag gợi ý theo không khí: upbeat, happy, corporate, energetic, fashion, pop, house, chill, lofi. Nhạc quảng cáo nên tươi, có beat rõ.
Chọn bài, nghe/kiểm độ dài ≥ 30s, chọn `start` (đoạn vào beat, bỏ intro dài). Báo người dùng tên bài + nguồn Mixkit. Nguồn Mixkit Free License cho phép dùng trong quảng cáo online, không cần ghi nguồn.

### 2.3 Video stock (cảnh phụ khi ảnh sản phẩm không đủ)
```bash
.venv/bin/python scripts/media_library.py stock list
.venv/bin/python scripts/media_library.py stock fetch --q "interior design" --n 4
```
Từ khóa gợi ý: interior design, living room, home decor, wall, hanging picture, gift, unboxing, garage, man cave, cozy home. Mở ảnh `library/stock/*.jpg` để chọn đoạn hợp. Stock là cảnh bối cảnh (phòng, tay mở quà…), **sản phẩm thật phải là ảnh/video của shop**. Không dùng cảnh có logo/nhãn hiệu rõ.

### 2.4 Viết `projects/<tên>/plan.json`
```json
{
  "name": "ten-san-pham-v1",
  "voice": {"name": "Ava (Premium)", "rate": 200, "gap": 0.05, "target": 22},
  "hook_title": {"text": "Your blank wall is begging for this", "until": 2.4},
  "offer": {"pct": 30},
  "music": {"file": "../../library/music/mixkit-371.mp3", "start": 8, "db": -16},
  "end_card": {"secs": 2.0, "headline": "30% OFF TODAY", "sub": "Free US shipping", "cta": "Shop now", "image": "images/01.jpg"},
  "profiles": ["facebook", "tiktok"],
  "lines": [
    {"text": "Your blank wall is begging for this.",
     "visuals": [{"type": "image", "src": "images/01.jpg", "motion": "push"}]},
    {"text": "Hand-painted steel that turns any room into a statement.", "keyword": "Hand-painted steel",
     "visuals": [{"type": "image", "src": "images/02.jpg", "motion": "zoom_in"},
                 {"type": "video", "src": "../../library/stock/mixkit-4198.mp4", "start": 1, "zoom": 1.05}]},
    {"text": "Get thirty percent off today. Tap Shop Now.", "role": "offer",
     "visuals": [{"type": "image", "src": "images/01.jpg", "motion": "zoom_out"}]}
  ]
}
```
- `lines`: mỗi câu script một dòng; `sub` = chữ hiện trên màn hình nếu khác lời đọc (số "30%"); `keyword` = từ khóa/điểm nhấn hiện trong khung (gold) — đặt cho 2-4 câu công dụng chính, khớp chữ trong caption quảng cáo.
- `visuals`: thường **1 cảnh mỗi câu** (tối đa 2 nếu câu dài), chia đều thời gian câu. **Mỗi cảnh 2-3 giây** (dài hơn nếu cấu trúc cần) — build.py báo lỗi nếu cảnh < 1.9s (nhận xét PO lần 3: chuyển cảnh quá nhanh). Câu hook dùng cảnh người thật đã chọn theo 5 tiêu chí cảnh mở đầu (không mở bằng ảnh tĩnh).
  - ảnh: `crop` = [x, y, w, h] (tỉ lệ 0-1) chọn vùng ảnh — dùng để **bỏ chữ/chú thích của ảnh infographic** và tập trung chi tiết (soát lại bằng `--frames`, chú ý chữ lộ ở mép khi zoom từ 1.0). `motion` = push | zoom_in | zoom_out | pan_left | pan_right | pan_up | static (luôn lấp kín khung; ảnh ngang thì dùng pan_left/pan_right để lướt qua cả ảnh).
  - video: `range` = [giây đầu, giây cuối] của **1 shot** (đo mốc chuyển shot bằng `select='gt(scene,0.25)'`, bắt đầu sau mốc ≥ 0.05s — không ước lượng bằng mắt, kẻo lóe cảnh khác) trong video nguồn → tự giãn/nén tốc độ cho vừa câu, không lẹm sang shot sau (nên dùng thay `start`); `sfx` = [{"at": giây trong cảnh, "file": "../../library/sfx/…mp3", "db": -6}] tiếng động khớp hành động (xì hơi, khóa, nước…); `start` (giây bắt đầu), `zoom` (1.0-1.2, phóng nhẹ để đẩy chữ/logo ở mép ra ngoài khung), `crop_x` (0-1 vị trí cắt ngang), `speed`.
  - Video nguồn có chữ/caption sẵn ở mép trên → `zoom` 1.3-1.4 + `crop_y` 1.0 (cắt lệch xuống) để chữ ra ngoài khung; `crop_y` 0 khi chữ ở mép dưới.
  - **Cấm ô làm mờ hình vuông giữa khung** (nhận xét PO lần 3) — build.py báo lỗi. Video có chữ/caption ở giữa → chọn đoạn khác, zoom/`crop_x` đẩy chữ ra ngoài, hoặc che bằng banner **có chữ** (mode banner + text). Blur chỉ được dùng sát mép khung.
  - `cover`: che chữ/logo lạ còn sót — `[{"box": [x, y, w, h], "mode": "blur" | "banner" | "logo", "t": [giây đầu, giây cuối trong cảnh], "color": "navy|gold", "text": "..."}]`, toạ độ trên khung 1080x1920 (lấy từ ảnh `--frames`). Thứ tự ưu tiên: **zoom → blur nhỏ → icon ngôi nhà (mode logo) → banner mỏng**. Không đặt banner dày ở mép trên/dưới.
- Câu cuối (offer + CTA) đặt `"role": "offer"`: hiện **"XX% OFF TODAY" in hoa, đậm, màu đỏ** (viền trắng) ở phần trên + **nút SHOP NOW động**; phụ đề câu này tự ẩn để không che nhiều.
- **Nút SHOP NOW** (nhận xét PO lần 2): viên thuốc đỏ, viền trắng, chữ trắng đậm + icon giỏ hàng bên phải, **thẳng, không nghiêng/méo**. Chuyển động: giỏ hàng chạy từ trái sang phải, chữ "SHOP NOW" hiện dần từ trái sang phải theo giỏ, rồi giữ và nảy nhẹ; lặp mỗi 2.4s. Dùng ở cảnh offer và khung cuối.
- Bố cục chữ tự động (theo nhận xét PO 31/12/2026):
  - **Hook nhỏ gọn, sát mép trên vùng an toàn** (chữ 52, tối đa ~2 dòng), **chỉ nằm trong cảnh đầu tiên** — sang cảnh 2 là tắt (build.py tự cắt `until` ở cuối cảnh 1); **trong lúc hook hiện không có phụ đề** (tránh trùng chữ).
  - **Phụ đề không được nháy khi chuyển cảnh/đổi câu**: mốc chữ khớp đúng khung hình, 2 cụm liền nhau không bao giờ chồng 1 khung; cụm nào hiện < 0.75s thì gộp cụm dài hơn (đổi chữ liên tục trông như nháy).
  - **Phụ đề thấp**: khoảng 1/4 khung tính từ đáy (trong dải 1/5–2/5), 1 dòng, chữ 52 trắng viền đen, không lấn cột nút phải.
  - Từ khóa: nhãn vàng nhỏ ngay trên phụ đề.
  - **Không đặt logo trên video** (không watermark). Logo chỉ xuất hiện ở khung cuối, hoặc 1 icon ngôi nhà khi phải che logo lạ — **không bao giờ 2 logo trong 1 khung** (build.py báo lỗi nếu trùng).
  - **Logo không bao giờ nằm sát chữ script** (phụ đề, từ khóa, hook, % giảm, nút): icon che logo phải cách vùng chữ ≥ 140px; nếu không, build.py tự đổi sang làm mờ (blur). Ưu tiên zoom/blur hơn icon.
  - **Không bao giờ cắt xén hình sản phẩm** (thân, quai, đỉnh balo…) ở bất kỳ cảnh nào, nhất là khung cuối: `image_crop` phải chứa trọn sản phẩm, xem lại ảnh trước khi giao (nhận xét PO lần 4).
- Khung cuối: sản phẩm **có nhiều màu thì xếp các màu cạnh nhau** (`end_card.image` = ảnh có đủ màu + `image_crop` [x,y,w,h] cắt hàng sản phẩm) — nhận xét PO lần 3. Logo + ảnh sản phẩm + "XX% OFF TODAY" đỏ in hoa + nút SHOP NOW động.
- **Mọi cảnh lấp kín khung 9:16** (không nền mờ trên/dưới). Ảnh/video phải đủ nét: ảnh cạnh ngắn ≥ 1000px; video stock ưu tiên dọc (`--vertical`) hoặc 1080p. Không dùng cảnh mờ/nhòe (mờ chủ ý, tiêu cự nông).

### 2.5 Giọng đọc (Mac, nhanh, không khoảng lặng)
```bash
.venv/bin/python scripts/voice.py --voices                       # giọng tốt nhất trong máy
.venv/bin/python scripts/voice.py --audition "<câu hook>" projects/<tên>/audition   # (tuỳ) cho người dùng nghe thử
.venv/bin/python scripts/voice.py projects/<tên>/plan.json
```
Mặc định Ava (Premium). Mỗi câu đọc riêng, cắt im lặng đầu/cuối, ghép khe 0.05s; không đọc chậm hơn tốc độ 190. Kết quả ~210-220 từ/phút. Tổng lời nên 20-23s (nếu dài hơn 23.5s: rút gọn script, đừng tăng tốc quá 235).
**Giọng phải có cảm xúc, không đều đều kiểu AI** (nhận xét PO lần 2):
- Mỗi câu một `mood`: `hook` (chậm hơn chút, cao giọng, nghỉ nhấn 0.15s sau câu), `excited` (nhanh, sáng), `warm` (chậm, ấm — câu chạm cảm xúc/lợi ích cá nhân), `proof` (đều, tin cậy — đánh giá khách), `urgent` (nhanh, to, cao — câu offer). Không ghi thì tự gán hook → xen kẽ excited/warm → urgent.
- Viết lời cho giọng đọc có nhấn nhá: câu ngắn xen câu dài, có câu hỏi "?", có "!" ở câu hào hứng, dùng "—" để ngắt nhấn, từ cảm thán tự nhiên ("Honestly,", "Look —", "Yes,"). Tránh câu liệt kê khô.
- Nghe thử `voice.wav` (đọc `voice.json` xem mood từng câu); còn đều đều thì đổi mood/dấu câu, hoặc thử giọng khác (`--audition`).

### 2.6 Soát cảnh trước khi dựng
```bash
.venv/bin/python scripts/build.py projects/<tên>/plan.json --frames
```
Lệnh in **độ nét** từng cảnh: `⚠️ MỜ` (< 20) → bắt buộc thay cảnh; `hơi mềm` (20-40) → xem ảnh rồi quyết. Cảnh báo `ảnh/video chỉ …px` → tìm nguồn lớn hơn.
Mở từng ảnh `projects/<tên>/frames/seg*.jpg` bằng Read: **còn logo, chữ, watermark của bên thứ ba?** → thêm `zoom`/`cover` hoặc đổi cảnh. Cảnh có trùng lặp, mờ, lạc đề? → đổi.

### 2.7 Dựng + soát lần cuối
```bash
.venv/bin/python scripts/build.py projects/<tên>/plan.json          # ra out/<name>-facebook.mp4 và out/<name>-tiktok.mp4
.venv/bin/python scripts/check.py projects/<tên>/out/<name>-facebook.mp4
.venv/bin/python scripts/check.py projects/<tên>/out/<name>-tiktok.mp4
```
Mở `*-check.jpg` bằng Read và soát theo danh sách lỗi PO đã nhận xét:
  1. Hook nhỏ, nằm cao, không che nhiều khung, **chỉ ở cảnh 1**; không trùng chữ với phụ đề.
  2. Không có dải mờ trên/dưới — cảnh lấp kín khung.
  3. Phụ đề thấp (khoảng 1/4 từ đáy), 1 dòng, không lấn khung cam (cột nút), trong khung đỏ.
  4. Không logo trên video; không bao giờ 2 logo cùng khung; **logo không sát chữ script**; không logo/chữ của bên thứ ba.
  5. Không cảnh mờ.
  6. Chữ chiếm ít diện tích, không đè sản phẩm chính.
  7. Cảnh offer: "XX% OFF TODAY" đỏ in hoa đậm + nút SHOP NOW thẳng, giỏ hàng chạy trái→phải kéo chữ theo; khung cuối đúng %.
  8. Phụ đề không nháy khi chuyển cảnh (xem video thật ở đoạn chuyển cảnh, không chỉ ảnh lưới).
  9. Giọng có cảm xúc, nổi hơn nhạc; nhạc nền sôi động; SFX chỉ ở vài hành động chính, **không có âm thanh nào lặp đều suốt video** (nghe lại cả bài trước khi giao).
  11. Sản phẩm không bị cắt xén (nhất là khung cuối); công dụng chủ lực có cảnh khách dùng thật; giọng nổi hơn nhạc.
  10. Không ô mờ giữa khung; mỗi cảnh 2-3s; lời khớp ý nghĩa cảnh; cảnh 1 thấy nguyên hình sản phẩm; khung cuối xếp đủ màu.
  Thêm: độ dài 23-26s, loudness ≈ -14 LUFS. Sai → sửa plan → dựng lại (tối đa 3 vòng). Chấm 1-5: hook giữ mắt 3s đầu, nhịp nhanh, chữ dễ đọc, thương hiệu rõ, giống quảng cáo thật; ý nào < 4 thì sửa.
Gửi người dùng 2 file mp4 (SendUserFile) + 1 dòng: nhạc dùng bài nào (nguồn), giọng nào, độ dài.

## Vùng an toàn (đã cài trong build.py)
- Facebook Reels: trên 220px, dưới 420px, trái/phải 40px, tránh cột nút phải (x>940, y 1000-1500).
- TikTok: trên 108px, dưới 320px, trái 60px, phải 120px.
- Hook: dải 1/3 trên; phụ đề: giữa hơi lệch xuống; từ khóa: phía trên phụ đề; mỗi nhịp 1-2 dòng ngắn, tương phản rõ.

## Thương hiệu
`brand/brand.json`: navy `#0A2258`, gold `#D8B060`, cream `#FAF6EE`, red `#E11D2E` (chỉ cho % giảm / sticker), font Montserrat (OFL), `brand/logo.png` (logo đầy đủ, nền trong), `brand/icon.png` (ngôi nhà). Logo hiện 430px — người dùng gửi bản lớn hơn thì thay `brand/logo.png` + cắt lại `icon.png`.

## Sửa skill
Sửa xong commit trong repo skill: `git add skills && git commit -m "skill: video-ads-maker …" && git push`.
