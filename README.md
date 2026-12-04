# ATS OneBSS — Miền Trung

Bản mã nguồn độc lập ATS OneBSS Miền Trung trên Windows x64, lấy tag v0.9.72
làm mốc ban đầu. Từ nay `MT` là thư mục nguồn chuẩn cho toàn bộ code, cấu hình
và dữ liệu app Miền Trung.

## Code và dữ liệu Miền Trung

- `src/ats_onebss`: code ứng dụng.
- `regions/central/config.toml`, `project_rules.toml`, `regions.toml`: cấu hình
  Google Sheet, quy tắc và miền hoạt động riêng của Miền Trung.
- `Giao phiếu_MT_v1.xlsx`: workbook app đang dùng, trích trực tiếp từ gói
  Windows đã phát hành v0.9.72.
- `Giao phiếu_MT_v1_.xlsx`: workbook cũ được giữ nguyên, không dùng khi build.
- `reference/v0.9.72/Giao phiếu_MT_v1.xlsx`: bản tham chiếu trích từ gói phát
  hành v0.9.72; khớp byte với workbook app đang dùng.
- `reference/pre-release-switch/Giao phiếu_MT_v1.xlsx`: bản workbook trước khi
  chuyển sang dữ liệu đã phát hành v0.9.72.
- `Nguyên tắc phân bổ MT.rtf`: tài liệu quy tắc đã có trong thư mục Miền Trung.

Workbook cũ có 8 ô phân công khác bản v0.9.72, thuộc SIP, 1800-1900, Web Hosting
và VNPT Colocation. Bản cũ được lưu riêng để tra cứu; app chỉ dùng workbook
trích từ gói v0.9.72.

## Tạo gói Windows

Trên Windows, cài `uv` rồi chạy:

```powershell
.\scripts\build_app.ps1
```

Gói được tạo trong `dist/ATS-OneBSS`. Cấu hình build chỉ lấy dữ liệu trong `MT`.
Workflow trong `.github/workflows` là bản nguồn được chép từ release; vì `MT`
nằm trong repository lớn hơn, workflow phát hành cần được chạy từ repository
Miền Trung riêng, không tự kích hoạt khi tag ở thư mục gốc được đẩy lên.

Hai dịch vụ `Thoại quốc tế` và `Sponsored Roaming` không cộng điểm, không ghi vào Google Sheet theo quy tắc trong workbook; người vận hành chỉ định người nhận tại mục phiếu chưa giao.
