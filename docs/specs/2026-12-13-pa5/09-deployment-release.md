# 09 · Deployment, release và hướng dẫn người dùng

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**H3 mở môi trường sớm, H4 chốt bản phát hành sau Q4.** Mục đích là để giảng viên mở đúng phần mềm đã được kiểm tra. Lưu cả [bàn giao cũ](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/test/pa4-pa5-handoff.md) và đường dẫn mới thay thế từng bằng chứng.

## Phiếu nhận diện bản chạy

| Trường | Cần điền |
|---|---|
| Môi trường, URL public, thời điểm ICT | … |
| SHA deploy, PR, log triển khai, phiên bản DB | … |
| Dịch vụ thực tế và phần dùng giả lập | … |
| Tài khoản thử và kênh chuyển riêng cho giảng viên | … |
| URL CI, báo cáo kiểm thử, quyết định Q4 | … |
| Tag, release notes, ngày phát hành, bản ổn định trước | … |

### Trước khi nghiệm thu

1. Xác nhận môi trường web thực tế so với phương án Vercel và Supabase Cloud ở PA3. Kiểm tra URL, SHA, đích callback và đích scheduler. Dùng tài khoản QA và dữ liệu của nhóm trên Cloud dùng chung.
2. Mở URL từ phiên sạch. Kiểm tra landing, đăng nhập, dashboard, khu vực đã lưu, thông báo và đăng xuất. Thử liên kết hướng dẫn bằng tài khoản có quyền như giảng viên.
3. Với TC-T-03, đối chiếu giờ thực thi, trạng thái job, log endpoint và dữ liệu đầu ra đã che định danh. Một lần gọi thủ công chỉ xác minh handler. Thiếu quyền xem lịch sử chạy thì ghi Blocked cho phần đó.
4. Tách lỗi nguồn môi trường, nền bản đồ, OAuth và lời khuyên. Khi dịch vụ gián đoạn, mô tả phần còn dùng được và cách nhận biết dữ liệu cũ. Không công khai khóa, mật khẩu hoặc màn hình quản trị có dữ liệu riêng.

### Nội dung README và release notes

- **Cài đặt** — Tra [README](../../../README.md), [.env.example](../../../.env.example) và package.json đúng tag. Ghi phiên bản runtime, cách lấy mã nguồn, cài phụ thuộc, cấu hình theo tên biến, build, chạy và nhận biết khởi động thành công. Người khác làm lại trên môi trường sạch.
- **Sử dụng** — Đăng ký hoặc dùng tài khoản QA → chọn vùng → đọc nguồn, thời gian, AQI và PM2.5 → xem lịch sử, dự báo → lưu vùng, đặt ngưỡng → xem và đánh dấu đã đọc → đăng xuất. Nêu ảnh minh họa và cách thử lại khi nguồn lỗi.
- **Release notes** — Nêu tính năng đã xác minh, lỗi đáng chú ý đã sửa, giới hạn, dịch vụ phụ thuộc và đường dẫn hỗ trợ. Tra tag về đúng SHA, tránh dùng link nhánh di động làm phiên bản phát hành.
- **Khôi phục** — Ghi bản ổn định trước, người quyết định quay lại, tính tương thích schema và cách xác minh sau khôi phục. Nếu chưa có bản phù hợp, ghi rõ và dừng phát hành lỗi. Không chỉnh dữ liệu hoặc schema để phục vụ demo.

**Review H4** — Đạt dùng hướng dẫn trên phiên sạch và ghi lại bước nào người ngoài nhóm có thể mắc kẹt.
