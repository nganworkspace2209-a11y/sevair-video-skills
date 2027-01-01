# Bộ skill làm video quảng cáo (Sevair Deco)

Hai skill cho **Claude Code** để viết kịch bản và dựng video quảng cáo 9:16 (Facebook Reels / TikTok) cho sản phẩm Shopify:

| Skill | Làm gì |
|---|---|
| `video-ads-maker` | Đọc link sản phẩm → viết 3 script tiếng Anh ~25s để duyệt → dựng video: giọng đọc Mac, nhạc + hiệu ứng âm thanh không bản quyền (Mixkit), chữ theo vùng an toàn Facebook, logo/màu/font thương hiệu, % giảm đỏ, nút Shop now động, khung cuối nhiều màu. |
| `ad-script-writer` | Viết kịch bản quảng cáo ngắn 15-30s (hook → vấn đề → giải pháp → CTA), đếm từ cho vừa giọng đọc, mỗi câu khớp một cảnh. |

## Cần có

- **Máy Mac** (giọng đọc dùng lệnh `say` của macOS).
- **Claude Code** (app Claude desktop, tab Code, hoặc `claude` trong Terminal).
- **Python 3.10+** và **ffmpeg 6.1+**. Chưa có thì cài Homebrew (https://brew.sh) rồi chạy: `brew install python ffmpeg`
- Nên cài giọng **Ava (Premium)**: Cài đặt hệ thống → Trợ năng → Nội dung được đọc → Giọng hệ thống → Quản lý giọng → English (US) → Ava (Premium).

## Cài đặt (làm một lần)

```bash
git clone https://github.com/nganworkspace2209-a11y/sevair-video-skills.git ~/sevair-video-skills
mkdir -p ~/.claude/skills
ln -s ~/sevair-video-skills/skills/video-ads-maker ~/.claude/skills/video-ads-maker
ln -s ~/sevair-video-skills/skills/ad-script-writer ~/.claude/skills/ad-script-writer
bash ~/sevair-video-skills/skills/video-ads-maker/setup.sh
```

`setup.sh` sẽ tạo môi trường Python riêng, kiểm tra ffmpeg và giọng đọc, rồi **tải lại kho nhạc, hiệu ứng âm thanh và video stock** (Mixkit, miễn phí cho quảng cáo online). Các file media này không nằm trong repo vì nặng.

## Cách dùng

Mở Claude Code rồi nói bằng lời thường, ví dụ:

- "Làm video quảng cáo cho sản phẩm này: https://sevair-deco.com/products/…, nguồn video ở thư mục `<tên thư mục>`"
- "Viết 3 script 25s cho link này"
- "Duyệt script 2, dựng video thử"

Claude sẽ tự:
1. đọc trang sản phẩm (giá, % giảm, màu);
2. xem video nguồn và chọn cảnh mở đầu;
3. đưa script dạng bảng để bạn duyệt;
4. dựng video, tự kiểm tra kỹ thuật rồi gửi file.

Video nằm ở `skills/video-ads-maker/projects/<tên>/out/`.

## Luật quan trọng đã học (đọc kỹ)

Tất cả nằm trong `skills/video-ads-maker/SKILL.md` và `library/kinh-nghiem.md`. Vài luật chính:

- **Hook chỉ lấy từ nguồn đã chứng minh** (quảng cáo chạy lâu trong `library/hooks/hooks.json`) hoặc công thức hook của PO (`library/hooks/po-hooks.json`). Không tự nghĩ hook.
- Nguồn video mở đầu bằng **vấn đề** (problem) → script mở đầu bằng chính vấn đề đó.
- Cảnh đầu là người thật, thấy ngay công dụng. Không mở bằng ảnh tĩnh.
- **Không âm thanh lặp đều suốt video** (vd tiếng "vút" mỗi lần chuyển cảnh). Chỉ 2-4 tiếng động ở hành động chính.
- Giọng nổi hơn nhạc (nhạc khoảng -21 dB). Mỗi cảnh 2-3 giây. Không cắt xén sản phẩm. Không ô mờ giữa khung. Không có logo đè trên video.
- Chỉ dùng video nguồn khi **có quyền** dùng cho quảng cáo.

## Cùng nhau làm skill giỏi hơn

Sau mỗi lần PO nhận xét, Claude ghi bài học vào `library/kinh-nghiem.md` và hook mới vào `library/hooks/po-hooks.json`. Muốn cả team dùng chung kinh nghiệm:

```bash
cd ~/sevair-video-skills && git pull     # lấy bài học mới của người khác
git add skills && git commit -m "kinh nghiệm: …" && git push   # gửi bài học của mình
```

## Tùy chọn: thêm hook từ thư viện quảng cáo Meta

`video-ads-maker` có thể gom thêm hook từ skill `meta-ads-library` (soi quảng cáo đối thủ). Skill đó không nằm trong repo này. Khi chưa có, bạn vẫn dùng được thư viện hook có sẵn.

## Bản quyền

- Font Montserrat: SIL Open Font License (`brand/fonts/OFL.txt`).
- Nhạc, hiệu ứng âm thanh và video stock: Mixkit Free License, dùng được cho quảng cáo online.
- Logo và màu thương hiệu thuộc Sevair Deco, chỉ dùng nội bộ.
