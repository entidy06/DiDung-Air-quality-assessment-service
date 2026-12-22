# FloodNet V7 trên Vercel · 22/12/2026

**Chờ duyệt.** Mốc hiện tại: `main@ccc1446`. [Hợp đồng V7](../reports/flood-watch-v5/release-v70.md) giữ nguyên.

## Mục tiêu và phạm vi

Vercel không có kho phiên trên máy Đạt. Giữ suy luận và trọng số tại máy; đưa kết quả đã khóa lên Supabase Storage để API Live trên Vercel đọc. Không chuyển DB Local, không đổi SQL, RLS, cron Cloud, mô hình, giao diện hay quy tắc bản đồ. Không công bố dữ liệu nghiên cứu hoặc dùng mẫu thay dự báo.

## Thiết kế

1. Tạo bucket riêng tư `didung-flood-v7` nếu chưa có, chỉ cho máy chủ dùng khóa bí mật hiện có. Không thêm quyền đọc công khai. Kiểm tra quyền truy cập ẩn danh trước khi tải dữ liệu. Không đưa secret vào client, nhật ký hoặc Git.
2. Tải bổ sung `v70/roads.json`, `v62/forecasts/<ngày>/freeze.json`, `v70/<ngày>/<slot>.json` rồi `v70/<ngày>/manifest.json` cuối cùng. Chỉ nhận ngày, slot, đường dẫn cố định. Kiểm tra SHA-256 theo V7 và đối chiếu tệp từ xa trước khi công bố manifest. Tệp đã trùng thì bỏ qua, sai thì báo lỗi và dừng, không ghi đè. Không tạo khung còn thiếu. Ưu tiên ngày hiện tại rồi các phiên đã khóa 16, 17, 19–21/12. Không có phiên 18/12.
3. Chạy bước tải lên sau khi xuất V7 thành công trên máy đã bật đồng bộ. Giữ timer hiện tại; không chạy lại huấn luyện. Đồng bộ hôm nay và ngày mai nếu đã có phiên. Lỗi tải lên để lại dữ liệu local và thử lại ở lượt kế. Không gửi `.env.local` lên Vercel.
4. Bật đọc Storage bằng biến máy chủ `FLOOD_STORAGE_BUCKET=didung-flood-v7` và build với `NEXT_PUBLIC_FLOOD_MODE=live`. Chỉ dùng cho truy vấn Live Trend đã xác thực. Khi không đặt biến máy chủ, giữ đường dẫn tệp cũ. Tái sử dụng kiểm tra ngày, giờ khóa, hash, model, 25.681 đoạn, 14 vùng. Giữ riêng trạng thái thiếu phiên và khung hợp lệ có 0 điểm đạt 30%. Không gửi GPS lên API ngập.

## Xác minh, tác động và quay lui

- Đối chiếu tệp, dữ liệu trả về và giờ ICT giữa máy và Cloud. Kiểm tra khách nhận 401, quyền bucket và luồng có phiên trên bản preview trước khi chuyển tên miền. Không thay đổi dữ liệu để tạo điểm màu. Ngày 22/12 có 8 khung, mức cao nhất khoảng 1,56%.
- Hình học dùng chung khoảng 12 MiB, một ngày đủ 8 khung khoảng 22 MiB. Theo dõi dung lượng, băng thông và độ trễ tải lần đầu. Máy local tắt hoặc mất mạng có thể làm thiếu phiên mới. Không tự xóa tệp cũ.
- Nếu lỗi: khôi phục deployment đã xác minh, tắt bước tải lên và biến Storage. Trên Vercel nếu thiếu kho phiên, tắt Flood hoặc báo thiếu phiên; không tự chuyển sang demo. Giữ nguyên bucket, lịch và dữ liệu cũ.
- Cần duyệt: dùng bucket riêng tư, tải các phiên nêu trên, tự đồng bộ từ máy Đạt; quyền triển khai vào dự án Vercel hiện có. Thay đổi runtime nếu cần duyệt riêng trước khi deploy.

Nguồn: [Supabase Storage](https://supabase.com/docs/guides/storage/buckets/fundamentals), [upload](https://supabase.com/docs/guides/storage/uploads/standard-uploads), [biến Next.js](https://nextjs.org/docs/app/guides/environment-variables), [Vercel](https://vercel.com/docs/deployments/promoting-a-deployment).
