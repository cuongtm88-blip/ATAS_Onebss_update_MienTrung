# ATS OneBSS Miền Trung

- `MT` là thư mục nguồn chuẩn độc lập duy nhất cho app Miền Trung.
- Mọi chỉnh sửa, kiểm tra, chạy và đóng gói app Miền Trung phải bắt đầu từ
  thư mục này.
- Không lấy code, cấu hình, workbook, database, hồ sơ trình duyệt hoặc dữ liệu
  chạy từ Miền Bắc, Miền Nam hay thư mục gốc.
- Chỉ đóng gói `regions.toml`, `regions/central`, workbook Miền Trung và logo
  trong thư mục này.
- Giữ lại các file dữ liệu hiện có; không thay workbook hay quy tắc nếu người
  dùng chưa yêu cầu.
- Không commit hoặc phát hành nếu người dùng chưa yêu cầu rõ.

## Kiểm tra

- Đọc yêu cầu và xác định file liên quan trước khi sửa.
- Thực hiện thay đổi nhỏ, giữ conventions trong source Miền Trung.
- Sau sửa, xem diff và chạy kiểm tra phù hợp với phạm vi.
- Không sửa file ngoài `MT` cho một thay đổi của app Miền Trung, ngoại trừ
  `AGENTS.md` gốc để giữ chỉ dẫn về thư mục nguồn chuẩn.
