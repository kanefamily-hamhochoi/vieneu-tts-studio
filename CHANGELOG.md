# Changelog

Mọi thay đổi đáng chú ý của **VieNeu-TTS Studio** được ghi nhận tại tài liệu này.

## [2026-11-28] — Studio Tạo Giọng + Dựng Video MP4 (HyperFrames & Dark UI Redesign)

Chi tiết kỹ thuật đầy đủ xem tại [docs/CHANGES-2026-11-28.md](docs/CHANGES-2026-11-28.md) và đặc tả thiết kế [docs/studio-video-ui-spec.md](docs/studio-video-ui-spec.md).

### Added
- **Studio Dựng Video MP4 Tự Động (`HyperFrames`):** Xuất trực tiếp video `.mp4` chuẩn TikTok/Shorts (`9:16`), YouTube (`16:9`) và Vuông (`1:1`) từ kịch bản tiếng Việt hoặc file `.wav` + `.srt` có sẵn, kèm xem thử nhanh `5s` (Draft `24fps`) và mở trực tiếp HyperFrames Timeline Editor.
- **Nhạc nền Ambient 432Hz & Mưa đêm không bản quyền:** Tổng hợp bằng NumPy theo lát chu kỳ liền mạch `20s` (`~0.61s` cho 10 phút nhạc thiền, `~0.27s` cho 10 phút mưa đêm, không lỗi `NaN` trên Windows ARM64).
- **Ngắt nghỉ thông minh & Phụ đề `.SRT` khớp kịch bản gốc 100%:** Hỗ trợ dấu `...`, xuống dòng, ngắt mục `---`, thẻ `[nghỉ Xs]`, thẻ cảm xúc `[cười]`, `[thở dài]`, `[hắng giọng]` và từ điển phát âm tùy chỉnh mà không làm sai chữ phụ đề.
- **Chuẩn hóa âm lượng phát sóng (`ITU-R BS.1770-4`):** Cân bằng tự động về `-16 LUFS` (TikTok/YouTube) hoặc `-18 LUFS` (Podcast) kèm giới hạn đỉnh `-1.5 dBTP` chống rè.
- **Chế độ tiết kiệm RAM (`VIENEU_LOW_MEM=1`):** Vận hành ổn định `VieNeu-TTS-v3-Turbo (int8)` trên container cloud `1 GB RAM` (Railway).

### Changed (UI/UX Redesign — `871a3e9` → `9b9d7c8`)
- **Hệ thống Design Tokens & Dark Theme chuẩn WCAG AA:** Áp dụng bảng màu tối (`#0E121B` / `#161B27` / `#6D4AFF`), font `Inter` + `JetBrains Mono` (`tabular-nums`), icon nét mảnh Lucide (bỏ emoji trang trí) và focus ring `#8B6CFF` rõ ràng (độ tương phản đo thực tế `5.15:1` – `15.55:1`).
- **Header & Segmented Mode Tabs:** Rút gọn Header 1 dòng kèm pill trạng thái HyperFrames thời gian thực, gom cài đặt phần cứng vào drawer `Mô hình & phần cứng`, chuyển 4 chế độ sang thanh Segmented Control 1 hàng (tự động wrap `2×2` dưới `700px`).
- **Luồng nhập liệu đánh số Bước ① → ④:**
  - **Bước ①:** 2 Radio Card chọn tạo mới từ kịch bản hoặc dùng file `.WAV` + `.SRT` có sẵn.
  - **Bước ②:** Hàng chọn `Giọng cho video` + `Phong cách đọc` cao `46px` (mặc định ưu tiên giọng đã lưu).
  - **Bước ③:** Khung soạn kịch bản tích hợp toolbar chip mono chèn thẳng vào **vị trí con trỏ**, nút `Xóa` có hộp xác nhận và bộ đếm thời lượng video debounce `500ms`.
  - **Bước ④ & Hướng dẫn:** Thu gọn mặc định (`Mở rộng ⌄` / `<details>`), bảo toàn đầy đủ 10 tuỳ chỉnh hình ảnh, phụ đề và nhạc nền.
- **Thẻ hợp nhất "Đang dựng video" (4 trạng thái `idle` / `running` / `done` / `error`):** Bỏ thanh cuộn nội bộ gây cắt chữ; bổ sung thanh tiến trình sọc động + số `%` `44px`, bộ đếm khung hình, lưới 3 chỉ số, cảnh báo chậm tự động khi `projected - estimateInitial > 60s` và nút `Dừng xử lý` có hộp xác nhận.
- **Khối Kết quả xuất bản:** Bổ sung trạng thái chờ cho trình phát Audio và 3 slot tải xuống (`Video .MP4` · `Audio .WAV` · `Phụ đề .SRT`) chuyển từ viền đứt nét (`disabled`) sang viền liền ngay khi có tệp.

### Fixed
- **Cơ chế chống treo khi xuất video dài (`compute_render_timeouts`):** Thay timeout cứng (`595s`) bằng watchdog chỉ tự dừng khi tiến trình đứng im quá `3 phút` (`180s`, `HYPERFRAMES_STALL_TIMEOUT_SEC`), kèm trần an toàn `max(30 phút, 4× ước tính)`.
- **Tự động cân chỉnh số luồng render (`resolve_hyperframes_workers`):** Tự nâng lên `cores // 2` luồng (ví dụ `4` luồng trên CPU 8 nhân) và tự hạ luồng khi RAM trống thấp.
- **Hủy tác vụ theo phiên (`_SessionStopRegistry`):** Người dùng A bấm `Dừng` không làm gián đoạn tác vụ của người dùng B trên cùng mạng LAN/server.
