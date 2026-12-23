# Trình bày PA5 · deck, dự phòng, biên bản tập, vấn đáp

**Q5 · DID-121 · 21/12/2026 · Hào.** Gửi Hiếu cùng [kết luận QA](ket-luan-qa.md) và phần đóng góp, nhật ký AI của Hào (gửi riêng, không lưu trong repo).

## Deck

Bản nháp 16 slide tiếng Anh nằm trong tài khoản Claude của Hào, đang để riêng tư. Hào xem lại, xuất PDF và PPTX rồi gửi nhóm. Mỗi slide có ghi chú người nói và mốc giờ.

- Dàn bài theo §6 báo cáo PA5 (16 slide, Tiến 1–3, Hiếu 4–7, Đạt 8–11, Hào 12–16). [Spec 11](../../specs/2026-12-13-pa5/11-slide-thuyet-trinh.md) còn dàn 18 slide với cách chia người khác, nhóm cần bỏ một trong hai.
- Slide 1–11 do Hào nháp từ báo cáo PA5 và PA0–PA3. Tiến, Hiếu, Đạt sửa lời và số của phần mình trước buổi tập. Ghi chú mỗi slide kết thúc bằng dòng “Owner check”.
- Số ở slide 12–16 lấy từ [sổ 34 ca](so-34-ca.md) và kết luận QA ngày 21/12, đã tính TC-T-03 và TC-Q-02 là Pass (33 Pass, 0 Not Run, 100%).
- Slide 8 và 11 còn chỗ `[to confirm]` về môi trường demo. Đạt và Hiếu chốt: bản local `ccc1446` hay URL triển khai đã kiểm chứng.
- Ảnh trên slide 8–10 là ảnh chụp dữ liệu fixture của `ccc1446`, không có tài khoản thật. Tên “Bình Nguyễn” trong ảnh gốc là tên giả của fixture và đã bị cắt khỏi ảnh.

| Slide | Người | Thời gian | Nội dung | Việc trước buổi tập |
|---|---|---|---|---|
| 1–3 | Tiến | 0:00–3:00 | Người đi làm cần quyết định khi nào ra ngoài; người dùng và giải pháp thay thế; định vị, 12 Use Case Must, mục tiêu chất lượng | Sửa lời, giữ câu chuyển sang Hiếu |
| 4–7 | Hiếu | 3:00–6:30 | Kế hoạch PA1 so với thực tế; rủi ro R1, R3, R5; đường đi MVVM; ADR-002 đến ADR-004 | Thêm số giờ thực tế nếu có log; xác nhận số liệu log Cloud |
| 8–11 | Đạt | 6:30–11:00 | Demo đăng nhập, đọc AQI, lịch sử và dự báo, ngưỡng và thông báo; bốn giới hạn | Chốt môi trường, tài khoản QA, thông báo chuẩn bị sẵn |
| 12–16 | Hào | 11:00–15:00 | Mốc PA4; kết quả 33 ca; lỗi và coverage; CI và Playwright; quyết định phát hành, bài học, kiểm tra AI | Cập nhật nếu số thay đổi |

Thời lượng: Tiến 3:00, Hiếu 3:30, Đạt 4:30, Hào 4:00, tổng 15:00. Ai cũng trên 2 phút. Tập để xong trong khoảng 14:30. Q&A tối đa 10 phút.

## Dự phòng

| Sự cố | Cách xử lý | Người |
|---|---|---|
| Không mở được deck trực tuyến | Mở bản PDF trên máy chiếu, máy Hào hoặc USB. Bản PDF giữ font; bản PPTX chỉ ghi tên font nên có thể đổi font trên máy khác | Hào |
| Mất mạng hoặc OAuth lỗi khi demo | Nói rõ sự cố, chuyển sang bản ghi demo đúng SHA khi Đạt có (DID-119, DID-120). Chưa có bản ghi thì ở lại slide 8–10 và nói theo ảnh fixture | Đạt |
| Bản đồ không có nền | Chọn khu vực từ danh sách (TC-UI-12). Không nói đã kiểm chứng tile trực tuyến | Đạt |
| Job chưa đến giờ chạy | Mở thông báo đã chuẩn bị trước. Không hứa cảnh báo tức thì | Đạt |
| Dữ liệu cũ hơn 3 giờ | Giữ nhãn “Dữ liệu cũ”, giải thích quy tắc 3 giờ. Không sửa nhãn để demo đẹp hơn | Đạt |
| Quá giờ | Mỗi phần bỏ ý cuối của slide cuối, không bỏ câu chuyển người | Cả nhóm |

Trước lớp không mở `.env`, dashboard Supabase hay tài khoản cá nhân. Chỉ dùng tài khoản QA được cấp.

## Biên bản tập

Điền sau mỗi lần tập, gửi Hiếu sau lần cuối.

| Lần | Ngày giờ | Deck, SHA, môi trường demo | Tiến | Hiếu | Đạt | Hào | Tổng | Sự cố | Người xử lý | Cần rút hoặc sửa |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | | | | | | | | | | |
| 2 | | | | | | | | | | |
| 3 | | | | | | | | | | |

Sau mỗi lần, kiểm lại:

- [ ] Ai cũng nói trên 2 phút, tổng không quá 15:00.
- [ ] Bốn câu chuyển người nói tròn câu.
- [ ] Số nói ra khớp slide và báo cáo, cùng SHA.
- [ ] Đã tập ít nhất năm câu hỏi ở dưới, mỗi câu trả lời dưới 1 phút.

## Câu hỏi vấn đáp

Trả lời bằng tiếng Anh. Người trả lời chính ghi ở cột cuối.

| Câu hỏi | Ý chính để trả lời | Người |
|---|---|---|
| Why did you drop OpenAQ? | PA3 ADR-004: too few live stations around HCMC. Open-Meteo CAMS data is labelled as modelled | Hiếu |
| Why not use the download time as the forecast time? | We can download the same model run twice. D-07 keeps issue time and fetch time apart | Đạt |
| What happens when AQI equals the threshold? | D-08 uses ≥, needs a fresh reading, and allows one notice per rule per ICT day | Đạt |
| Which code version ran the scheduled jobs for TC-T-03? | We read the pg_cron history on Supabase Cloud: four jobs ran every hour from 11 to 21 December with no failure. We could not establish the deployed SHA, so the schedule is not tied to ccc1446 | Hào |
| Is the deployed build the one you tested? | All 33 Must cases ran on ccc1446. The release candidate is main@6b7d006, where the automated suites were rerun on 23/12 and passed. Production matches a route added in PR #26, but the exact deployed SHA is not confirmed | Hào |
| Coverage is only 47%. Is that enough? | It measures the Model layer only. 20 of 49 files are unvisited, mostly experimental flood code. We read it as a list of gaps | Hào |
| Did you test on the real Cloud? | Yes, on 4dba6a0 with two QA accounts: T-04, T-07, T-09, Q-01, Q-03. Not rerun on the final tree | Hào |
| CI is green. Isn’t that enough? | CI runs type check, lint, Vitest, build and smoke. PA4 suites, coverage, Cloud and the user test run by hand | Hào |
| Why no flood forecast? | PA1 kept flood out of the MVP until a source is validated. FloodNet V7 stays experimental | Tiến |

## Gửi Hiếu

- [ ] PDF và PPTX của deck, sau khi Tiến, Hiếu, Đạt sửa phần mình
- [ ] Mục Dự phòng ở trên
- [ ] Biên bản tập đã điền
- [ ] Đóng góp và nhật ký AI của Hào (gửi riêng)
