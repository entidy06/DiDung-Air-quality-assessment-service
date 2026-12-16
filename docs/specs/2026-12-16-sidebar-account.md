# Thanh điều hướng và tài khoản `/app` · Đã duyệt

## Mục tiêu và phạm vi

[Bản vẽ](2026-12-16-sidebar-account.html). Ghim logo, điều hướng và tài khoản khi cuộn. Trên 900 px: thanh bên rộng 225 px, cao bằng vùng nhìn, có cuộn riêng khi màn hình thấp. Từ 900 px trở xuống: ghim hai hàng, menu cuộn ngang; chừa khoảng cho liên kết đến từng phần. Nội dung chính trong hình chỉ minh họa thao tác cuộn. Giữ đăng xuất và thông báo lỗi. Không đổi `/admin`, biểu mẫu đăng nhập, quyền, schema hay nguồn xác thực.

## Tài khoản

- Dùng tên riêng đã lưu trong `profiles.display_name`, rồi `user_name` hoặc `preferred_username` hoặc `username` từ metadata, rồi tên Google nếu đăng nhập Google. Nếu chỉ có email thì dùng phần trước `@`. Nếu tên cũ chính là email, rút gọn khi hiển thị. Không có dữ liệu: “Tài khoản”. Tên dài thu gọn bằng dấu ba chấm, giữ nguyên văn bản cho trình đọc màn hình.
- Ảnh Google qua HTTPS từ `avatar_url` hoặc `picture` trên `googleusercontent.com` và tên miền con, không gửi referrer. Thiếu ảnh, URL không hợp lệ hoặc tải lỗi: chữ cái đầu viết hoa. Chỉ dùng metadata để hiển thị. Không tải ảnh lên, không sao chép ảnh vào DB.
- Phương án lưu: khi mở `/app`, nếu `display_name` là `NULL`, yêu cầu `PATCH /api/me` khởi tạo tên một lần. Máy chủ lấy danh tính phiên hiện tại và chỉ ghi đúng hồ sơ khớp ID đang xem và tên còn `NULL`. Giữ luồng sửa tên hiện có. Không ghi đè tên cũ, kể cả chuỗi trống do người dùng tự lưu; không sửa hàng loạt. Nếu không lưu được vẫn hiển thị tên suy ra, thử lại khi mở trang lần sau. Không lưu tên mặc định “Tài khoản”.

## Tác động, rủi ro và quyết định

Tên là nhãn hồ sơ, không phải thông tin dùng để xác thực hay khóa duy nhất. Đã duyệt khởi tạo trường `NULL` bằng API hồ sơ hiện có. Đổi tài khoản phải bỏ ảnh và tên cũ. Hoàn tác giao diện không xóa tên đã lưu.

## Kiểm tra đã duyệt

Chỉnh bộ Playwright hiện có, Chromium và Supabase giả lập. Với hồ sơ trống `ntdat@example.com` hiện `ntdat`, avatar `N`, khởi tạo đúng một lần nếu được duyệt; tải lại giữ tên. Tên riêng có sẵn được ưu tiên; email lưu trước đây không lộ phần sau `@`. Ảnh Google hợp lệ hiện đúng; ảnh lỗi hiện chữ cái đầu. Kiểm tra cuộn, liên kết đến mục, tên dài, đăng xuất và đổi tài khoản ở 1440 px và 390 px; không tràn ngang trang, không che tiêu đề, không lẫn tên hoặc ảnh.

Nguồn: [MDN sticky](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/position), [Supabase User](https://supabase.com/docs/guides/auth/users), [Supabase update](https://supabase.com/docs/reference/javascript/update), [Google OpenID Connect](https://developers.google.com/identity/openid-connect/openid-connect), [Playwright](https://playwright.dev/docs/test-assertions).
