# UI/UX Spec — Studio Tạo Giọng + Dựng Video MP4 (tab "Tạo Video TikTok / YouTube")

> **Mục đích:** Hướng dẫn agent (Antigravity) cập nhật lại UI/UX của trang tạo video theo bản thiết kế mới.
> **Phạm vi:** Chỉ thay đổi giao diện, bố cục và hành vi hiển thị. **Không** đổi logic xử lý (TTS, HyperFrames, FFmpeg, LUFS, SRT…), API hay tên tham số backend.
> **Nguyên tắc:** Giữ nguyên mọi chức năng đang có. Chỉ sắp xếp lại, gom nhóm và làm rõ trạng thái.

---

## 0. Việc agent phải làm trước khi sửa

1. Xác định framework UI đang dùng (Gradio / React / Vue / HTML thuần…) và **giữ nguyên framework đó**.
2. Liệt kê các component hiện có trên trang và map sang các khối ở mục 3 (ghi lại bảng mapping trong PR/commit).
3. Không đổi `id`/`name`/event handler mà backend đang dùng. Nếu buộc phải đổi, ghi rõ lý do.
4. Làm theo thứ tự ở mục 9 (từng bước nhỏ, kiểm tra được).

---

## 1. Vấn đề của UI hiện tại (lý do redesign)

| # | Vấn đề | Hướng xử lý |
|---|--------|-------------|
| 1 | Thẻ "Ước tính thời gian" có thanh cuộn riêng, chữ bị cắt ("Treo >3 phút 00s mới dừng (trần…" bị che) | Gộp vào thẻ tiến độ, bỏ scroll nội bộ, cho text tự xuống dòng |
| 2 | "Trạng thái & Tiến độ" chỉ là một đoạn text dài, không có thanh tiến trình | Dùng progress bar + số % lớn + lưới chỉ số |
| 3 | Nút "Dừng" là thanh to, nổi bật ngang với nút chính → dễ bấm nhầm | Chuyển thành nút phụ màu đỏ nhạt (destructive secondary), đặt trong thẻ tiến độ |
| 4 | 4 nút chế độ cỡ lớn chiếm nhiều chỗ, trạng thái active không đủ rõ | Đổi thành segmented tabs 1 hàng |
| 5 | Đoạn mô tả dài ở đầu trang làm loãng nội dung | Rút gọn thành subtitle 1 dòng |
| 6 | Luồng nhập liệu không có thứ tự rõ ràng | Đánh số bước 1 → 4 |
| 7 | Nút chèn thẻ (`[nghỉ 1s]`…) nằm dưới textarea, tách rời ngữ cảnh | Đưa lên toolbar ngay trên textarea |
| 8 | Hướng dẫn luôn mở, chiếm nửa cột phải | Thu gọn mặc định (`<details>`) |
| 9 | Ô kết quả (Video/Audio/SRT) không thể hiện trạng thái "chưa có" | Hiển thị slot mờ (disabled) cho tới khi xử lý xong |

---

## 2. Design tokens

### 2.1 Màu (dark theme, giữ tinh thần tím của app)

| Token | Giá trị | Dùng cho |
|-------|---------|----------|
| `--bg` | `#0E121B` | Nền trang |
| `--surface` | `#161B27` | Nền card/section |
| `--surface-2` | `#1A2030` | Input, ô chỉ số, player |
| `--surface-3` | `#11151F` | Nền vùng soạn kịch bản |
| `--border` | `#232A3A` | Viền card |
| `--border-strong` | `#2A3245` | Viền input, nút phụ |
| `--text` | `#E7EAF1` | Chữ chính |
| `--text-muted` | `#A3ABBD` | Chữ phụ, label |
| `--text-subtle` | `#8A93A6` | Ghi chú, chữ disabled |
| `--accent` | `#6D4AFF` | Tab active, progress fill, viền lựa chọn |
| `--accent-soft-bg` | `#1D1838` / `#231C47` | Nền lựa chọn đang chọn, pill trạng thái |
| `--accent-text` | `#C9BCFF` | Chữ trên nền tím đậm |
| `--accent-border` | `#3A2F70` | Viền thẻ tiến độ đang chạy |
| `--success-bg` / `--success-text` | `#12261F` / `#6EE7B7` (chấm `#34D399`) | "HyperFrames sẵn sàng" |
| `--warn-bg` / `--warn-text` | `#2A1F0E` / `#FCD34D` | Cảnh báo chậm/treo |
| `--danger-bg` / `--danger-border` / `--danger-text` | `#24161A` / `#5B2A2E` / `#FCA5A5` | Nút Dừng, nút Xóa |
| `--tag-pause` | bg `#1A2030`, border `#2E3650`, text `#C9D4FF` | Chip `[nghỉ …]`, `---` |
| `--tag-emotion` | bg `#24182A`, border `#4A2E3E`, text `#F9B4D0` | Chip `[thở dài]`, `[cười]` |

Tất cả cặp chữ/nền phải đạt độ tương phản **≥ 4.5:1** (WCAG AA).

### 2.2 Typography

- Font: **Inter** (hỗ trợ tiếng Việt đầy đủ). Fallback: `system-ui, sans-serif`.
- Font mono cho thẻ kịch bản: **JetBrains Mono** (fallback `monospace`).
- Bật `font-variant-numeric: tabular-nums` cho toàn trang, để số liệu thời gian không bị "nhảy".

| Vai trò | Size / Weight |
|---------|---------------|
| Tiêu đề trang (H1) | 24px / 700 |
| Tiêu đề section (H2) | 16px / 600 |
| Body | 15px / 400, line-height 1.6 (textarea 1.75) |
| Label / phụ | 13px / 400–500 |
| Ghi chú nhỏ | 12px |
| Số % tiến độ | 44px / 700, letter-spacing -0.02em |

### 2.3 Spacing, bo góc, kích thước

- Bo góc: card 14px · input/nút 10px · chip 7px · pill 999px.
- Padding card: 22–24px. Khoảng cách giữa các card: 16px. Khoảng cách giữa 2 cột: 24px.
- Vùng bấm (touch target) **≥ 44px** cao (tab, nút chính, summary). Chip chèn thẻ có thể là 32px.
- Container tối đa: `max-width: 1440px`, padding ngang 32px.

---

## 3. Bố cục trang

- Hai cột dùng `display:flex; flex-wrap:wrap; gap:24px; align-items:flex-start`.
- Cột trái: `flex: 999 1 600px; min-width:0`. Cột phải: `flex: 1 1 420px; min-width:0`.
- **Responsive:** khi màn hình hẹp (< ~1068px), cột phải tự xuống dưới cột trái. Không dùng `position: sticky` hay `100vh` cho cột phải.

---

## 4. Chi tiết từng khối

- **4.1 Header:** Trái: H1 `Studio Tạo Giọng + Dựng Video MP4` + Subtitle `Giọng đọc chuẩn -16 LUFS · phụ đề khớp kịch bản gốc · nhạc nền 432Hz · xuất 9:16 hoặc 16:9`. Phải: Pill trạng thái HyperFrames + Nút phụ `⚙ Mô hình & phần cứng`.
- **4.2 Mode tabs:** Segmented control 1 hàng, 4 tab (`Đọc văn bản` · `Tạo Video TikTok / YouTube` · `Nhân bản giọng nói` · `Hội thoại / Podcast`), `flex: 1 1 200px`, wrap trên mobile.
- **4.3 Bước ① Nguồn âm thanh & phụ đề:** Badge `1` + 2 radio card (`Tạo giọng đọc mới từ kịch bản` / `Dùng file có sẵn`).
- **4.4 Bước ② Giọng đọc:** Badge `2` + `Giọng cho video` (flex 3) + `Phong cách đọc` (flex 1).
- **4.5 Bước ③ Kịch bản video:** Badge `3` + `Mẫu thiền` + `Xóa` (có confirm) + Khung editor (Toolbar chip mono chèn tại con trỏ + Textarea 13 dòng + Footer cú pháp & ước tính độ dài debounce 500ms).
- **4.6 Bước ④ Hình ảnh, phụ đề & nhạc nền:** `<details>` thu gọn mặc định, badge `4` + `Mở rộng ⌄`, giữ nguyên toàn bộ control hiện có.
- **4.7 Cột phải — Thẻ "Đang dựng video":** 4 trạng thái (`idle`, `running`, `done`, `error`), không scroll nội bộ, progress bar + % 44px, khung hình, luồng, 3 ô chỉ số, banner cảnh báo chậm, nút `■ Dừng xử lý` có xác nhận.
- **4.8 Cột phải — Kết quả xuất bản:** Header `48kHz · -16 LUFS`, Audio player (trạng thái chờ khi chưa có file), 3 slot tải xuống (`Video .MP4` · `Audio .WAV` · `Phụ đề .SRT` — viền đứt nét `disabled` khi trống, viền liền khi xong).
- **4.9 Cột phải — Hướng dẫn sản xuất video:** `<details>` thu gọn mặc định, 5 ý rút gọn.

---

## 5. Logic hiển thị (frontend only)

```
projected = elapsed + remaining
delta     = projected - estimateInitial
nếu delta > 60s → hiện "Chậm hơn ước tính ~{delta}."
nếu projected > hardCap * 0.8 → đổi banner sang màu danger + "Sắp chạm trần thời gian."
```

---

## 6–10. Accessibility, Responsive, Thứ tự triển khai & Checklist nghiệm thu
- WCAG AA contrast ≥ 4.5:1, không dùng emoji làm icon trong UI mới (dùng SVG stroke icons `aria-hidden="true"`), focus ring `2px solid #8B6CFF`, `aria-live="polite"`.
- Kiểm thử ở `1440px`, `1024px`, `768px`, `390px` và đủ 4 trạng thái thẻ tiến độ.
