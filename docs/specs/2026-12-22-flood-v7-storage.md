# FloodNet V7 · Supabase Storage · 22/12/2026

**Đã duyệt và thực hiện:** bucket riêng tư, bổ sung các phiên đã khóa và đồng bộ từ máy Đạt. Mốc gốc: `main@ccc1446`. Giữ [hợp đồng V7](../reports/flood-watch-v5/release-v70.md). Chưa triển khai Vercel hay chuyển production.

## Mục tiêu và phạm vi

Vercel không có kho phiên trên máy Đạt. Giữ suy luận và trọng số tại máy; đưa kết quả đã khóa lên Supabase Storage để API Live trên Vercel đọc. Không chuyển DB Local, không đổi SQL, RLS, cron Cloud, mô hình, giao diện hay quy tắc bản đồ. Không công bố dữ liệu nghiên cứu hoặc dùng mẫu thay dự báo.

## Thiết kế

1. Tạo bucket riêng tư `didung-flood-v7` nếu chưa có, chỉ cho máy chủ dùng khóa bí mật hiện có. Không thêm quyền đọc công khai. Kiểm tra quyền truy cập ẩn danh trước khi tải dữ liệu. Không đưa secret vào client, nhật ký hoặc Git.
2. Tải bổ sung `v70/roads.json`, `v62/forecasts/<ngày>/freeze.json`, `v70/<ngày>/<slot>.json` rồi `v70/<ngày>/manifest.json` cuối cùng. Chỉ nhận ngày, slot, đường dẫn cố định. Kiểm tra SHA-256 theo V7 và đối chiếu tệp từ xa trước khi công bố manifest. Tệp đã trùng thì bỏ qua, sai thì báo lỗi và dừng, không ghi đè. Không tạo khung còn thiếu. Ưu tiên ngày hiện tại rồi các phiên đã khóa 16, 17, 19–21/12. Không có phiên 18/12.
3. Chạy bước tải lên sau khi xuất V7 thành công trên máy đã bật đồng bộ. Giữ timer hiện tại; không chạy lại huấn luyện. Đồng bộ hôm nay và ngày mai nếu đã có phiên. Lỗi tải lên để lại dữ liệu local và thử lại ở lượt kế. Không gửi `.env.local` lên Vercel.
4. Bật đọc Storage bằng biến máy chủ `FLOOD_STORAGE_BUCKET=didung-flood-v7` và build với `NEXT_PUBLIC_FLOOD_MODE=live`. Chỉ dùng cho truy vấn Live Trend đã xác thực. Khi không đặt biến máy chủ, giữ đường dẫn tệp cũ. Tái sử dụng kiểm tra ngày, giờ khóa, hash, model, 25.681 đoạn, 14 vùng. Giữ riêng trạng thái thiếu phiên và khung hợp lệ có 0 điểm đạt 30%. Không gửi GPS lên API ngập.

## Checklist trước PR · kiểm tra ngày 22/12/2026 (ICT)

### Dữ liệu và đồng bộ

- [x] Kiểm kê bucket riêng tư: 53 tệp, 123.653.800 byte. Khóa ẩn danh nhận 404 cho 53/53 tệp.
- [x] Đối chiếu 6/6 manifest với bản local, SHA-256 của 40/40 khung đã khóa, 6 `freeze.json` và `roads.json`. Chạy lại theo ngày: cả 6 báo `unchanged`.
- [x] Giữ lịch V6.3. Kiểm tra unit, nạp lại systemd, chạy service thủ công: Python và `ExecStartPost` đều thành công, bỏ qua phiên đã công bố.
- [x] Cô lập mạng của tiến trình upload: dừng với `StorageUnknownError`. Khôi phục mạng và chạy lại thành công. SHA-256 tệp JSON local không đổi. Đã tiếp tục được lượt tải dở ngày 20/12.

| Ngày tháng 12/2026 | 16 | 17 | 19 | 20 | 21 | 22 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Số khung có trong manifest và trên Cloud | 7 | 8 | 1 | 8 | 8 | 8 |

Ngày 18/12 không có phiên. Không bù khung ngoài manifest. Mức cao nhất ngày 22/12 khoảng 1,56%, nên Live không có cụm đạt 30%. Khi quay cảnh chọn cụm, dùng Demo với nhãn **Minh họa · Nguy cơ giả lập**. Giữ nhãn **Chưa hiệu chỉnh**; không suy ra đường an toàn từ bản đồ trống.

### Website và kiểm tra kỹ thuật

- [x] Bản build trên máy trả 401 cho khách gọi API Trend. Qua `trendRanking()` với Storage thật, khung 09:00 và 12:00 ngày 22/12 quanh Bến Nghé khớp local (`covered: true`, `items: []`); khung thiếu ngày 19/12 trả `null`.
- [x] Trình duyệt dùng tài khoản mô phỏng, tệp Trend local và nền Mapbox thật: tìm `ben nghe`, hiển thị tâm, đổi khung, đăng xuất. Đã kiểm riêng `thu duc`, lỗi từ chối GPS và vị trí mô phỏng. Yêu cầu GPS tới API ngập không chứa tọa độ.
- [x] Đăng nhập Supabase Cloud thật trên bản build chạy tại máy, Live dùng Storage. Tìm `sai gon` hiện tâm Sài Gòn. Chuyển từ 12:00–15:00 sang 15:00–18:00 ngày 22/12: cả hai truy vấn Trend trả 200, `covered: true`, `items: []`. Bản đồ báo không có đoạn đạt 30%.
- [x] Định vị thật trên máy Đạt bằng Google Chrome, không giả lập tọa độ. Sau khi người dùng cấp quyền trực tiếp, trình duyệt trả vị trí sau 3,53 giây. Đăng nhập và bấm **Dùng vị trí của tôi** hiện điểm **Bạn**. API ngập trả 200, chỉ có `ranking`, `model`, `nearby`, `window`. Khi quay demo, mở `http://localhost:3000/app#app-map` bằng Chrome và [cho phép vị trí](https://support.google.com/chrome/answer/142065?hl=vi). Trình duyệt tích hợp T3 vẫn gặp `POSITION_UNAVAILABLE` dù đã cấp quyền.
- [x] Đối chiếu cron và [metadata CAMS](https://air-quality-api.open-meteo.com/data/cams_global/static/meta.json) lúc 12:05 ICT: 8 lượt từ 05:05 đến 12:05 đều thành công, mỗi lượt ghi nhận 8.064 dòng `air_quality_model`. Lượt CAMS mới nhất khởi tạo 19:00 ngày 21/12, có trên nguồn lúc 04:58:32 ngày 22/12. Cloud và giao diện cùng hiển thị đúng giờ khởi tạo. Cloud đủ 1.008 cặp PM2.5/AQI cho 168 khu vực; đối chiếu trực tiếp một khu vực khớp nguồn 6/6 mốc.
- [x] Playwright chạy riêng Flood V7 ở `demo`, `local`, `live` đều đạt. Ca dùng phản hồi mẫu cho UI, kiểm 10 km, ngưỡng trước làm tròn (29,99%, 30%, 30,01%), thiếu phiên và ngoài vùng. Lượt `live` dùng `FLOOD_STORAGE_BUCKET=''` với Supabase giả lập.
- [x] Node 22: `npx tsc --noEmit`, `npm run lint`, `npm run build` đạt. `npm audit --omit=dev`: 0 lỗ hổng.
- [x] Chạy bộ hiện có: 134 unit đạt; PA4 API 17 đạt và 1 ca Cloud đạt khi chạy riêng; E2E 32 đạt, ca Flood V7 bỏ qua mặc định đã chạy riêng; PA4 web 13 đạt.
- [x] [TC-NFR-05](../../tests/account-isolation.pa4-api.ts) đạt 1/1 lúc 12:27 ICT ngày 22/12 trên Supabase Cloud dùng chung, bản `48ee377`. Hai tài khoản QA đọc được dữ liệu của mình; 8 lượt đọc chéo trên 4 bảng đều trả 0 dòng. B không sửa hoặc xóa được ngưỡng tạm của A. Đã dọn ngưỡng tạm và đối chiếu toàn bộ bản ghi ngưỡng của A/B với trước khi chạy: không đổi.
- [x] Đối chiếu `origin/main`, kiểm tra khoảng trắng và quét khóa trong diff cùng mã client đã build. Tách 4 tệp PA nguyên vẹn sang `docs/pa1-pa5-traceability`. Diff FloodNet giữ bản vá Next.js 16.5.3, không đổi UI, schema, trọng số hay dữ liệu nghiên cứu.

### Còn cần xác nhận

- [ ] Quan sát timer tự xuất và công bố **phiên mới** sau 19:00 ICT khi nguồn sẵn sàng. Đối chiếu ngày mới bằng lệnh bên dưới.
- [x] Xác nhận đồng bộ `forecasts` theo lịch ngày 22/12 (ICT): lúc 15:20 Cloud còn ở lượt 19:00 ngày 21/12. Lượt CAMS 07:00 ngày 22/12 khả dụng lúc 16:59:36; cron thành công 17:05:01–17:05:11. Lúc 17:21, `generated_at` khớp lượt mới, đủ 168 khu vực mỗi giờ từ 08:00 đến 13:00 (+1 đến +6); cả 1.008 cặp PM2.5/AQI khớp `air_quality_model`. Các mốc này đã qua khi nguồn công bố.

Deploy, kiểm tra Vercel Preview và chuyển production nằm ngoài đợt này. Cần quyền dự án và xác nhận riêng trước khi triển khai.

## Vận hành và phục hồi

Tại gốc repo, dùng `.env.local` riêng trên máy xuất, quyền `0600`. Giữ cấu hình `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` và `SUPABASE_SECRET_KEY` hiện có. Khóa bí mật chỉ dùng phía máy chủ. Bucket `didung-flood-v7` riêng tư, giới hạn 16 MiB/tệp JSON. Đặt chế độ trước khi build:

```dotenv
NEXT_PUBLIC_FLOOD_MODE=live
FLOOD_STORAGE_BUCKET=didung-flood-v7
```

Timer chạy phút 10 mỗi giờ, thêm phút 40 từ 19–23h ICT. Máy phải hoạt động và có mạng. Unit liên kết trực tiếp với repo; giữ checkout chứa script và service cho đến khi nhánh đích có đủ thay đổi. Kiểm tra từ gốc repo:

```sh
unit=$(systemd-escape --path --template=didung-flood-v63@.service "$PWD")
systemctl --user list-timers --all 'didung-flood-v63*'
journalctl --user -u "$unit" -n 20 --no-pager
```

- Nếu đã xuất tệp, chạy `npm run flood:upload` để thử lại hôm nay và ngày mai. Lệnh bỏ qua ngày chưa có manifest local hoặc đã có manifest trùng trên Cloud. Để xuất rồi đồng bộ ngay, chạy `systemctl --user start "$unit"`.
- Sau mất mạng, nhất là khi đã qua ngày, chạy `npm run flood:upload -- 2026-12-20 2026-12-21` với ngày cần kiểm. Lệnh đọc lại từng tệp, bổ sung tệp thiếu, báo `published` khi công bố manifest mới hoặc `unchanged` khi manifest đã có.
- Nếu sai hash, xung đột manifest hoặc không xác minh được quyền riêng tư, dừng đồng bộ, kiểm tra nguồn đã khóa và cấu hình bucket. Không ghi đè, xóa tệp hoặc mở quyền công khai.
- Quay lui: để trống `FLOOD_STORAGE_BUCKET` trên máy xuất để ngừng upload tự động; trên máy chủ, để trống biến này rồi khởi động lại để đọc tệp local. Nếu máy chủ thiếu kho phiên, Live báo thiếu dữ liệu. Giữ bucket, dữ liệu và timer. Theo dõi dung lượng và băng thông khi thêm phiên.

Nguồn: [Supabase Storage](https://supabase.com/docs/guides/storage/buckets/fundamentals), [upload](https://supabase.com/docs/guides/storage/uploads/standard-uploads), [liệt kê tệp](https://supabase.com/docs/reference/javascript/storage-from-list), [systemd.service](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html), [Node.js 22](https://nodejs.org/docs/latest-v22.x/api/cli.html), [biến Next.js](https://nextjs.org/docs/app/guides/environment-variables), [Playwright CLI](https://playwright.dev/docs/test-cli).
