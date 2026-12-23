# Hướng dẫn thuyết trình Product & đưa slide DiDung lên Canva (PA5 · Tiếng Việt)

**Tệp trình chiếu:**
- [DiDung-PA5-Presentation-VN.pptx](./DiDung-PA5-Presentation-VN.pptx) — bản 16 slide 16:9 thiết kế chuẩn **import trực tiếp lên Canva** (dùng font `Noto Sans`, **chỉ dùng shape/table/text/PNG**, không dùng PowerPoint Chart hay SmartArt để Canva không bỏ sót phần tử).
- [DiDung-PA5-Presentation-VN.pdf](./DiDung-PA5-Presentation-VN.pdf) — bản PDF dự phòng (giữ nguyên font và bố cục khi chiếu trên máy lạ).

---

## 1. Khi thuyết trình Product cho giảng viên, cần lưu ý và có gì trong slide?

Tổng hợp từ hướng dẫn **SE Capstone Final Presentation Rubric** và cấu trúc **Product / Software Demo Storytelling** (`Problem → Solution → Demo → Architecture → Proof`):

1. **Mở bằng bài toán người dùng, không mở bằng stack hay màn hình đăng nhập**
   - Giảng viên cần hiểu *ai đang đau*, *giải pháp hiện tại thiếu gì*, và *sản phẩm giải quyết đúng chỗ nào* trước khi nhìn bất kỳ sơ đồ kỹ thuật hay bảng code nào.
2. **Đưa "Bức tranh giải pháp" (Value Pillars + Ranh giới sản phẩm) trước khi Demo**
   - Bản nháp Claude gốc đi từ cam kết phạm vi → nhảy thẳng sang PM/kế hoạch → kiến trúc → rồi mới tới demo. Bản mới thêm **Slide 3 (Giải pháp 3 bước)** để thầy hình dung trọn vẹn sản phẩm trong 30 giây trước khi xem màn hình thật.
3. **Demo theo một kịch bản người dùng liên mạch (`Action → Result`), không đi "dạo menu"**
   - Thay vì liệt kê từng trang, demo bám đúng tình huống *"Đang ở Thủ Đức, có hẹn ở Bến Thành — đi sớm có ổn không?"*: đọc hiện trạng → xem xu hướng/dự báo +1…+6h → lưu khu vực & đặt ngưỡng cá nhân → nhận đúng 1 thông báo/ngày → xử lý an toàn khi dữ liệu thiếu/cũ/lỗi.
4. **Đưa Kiến trúc & ADR *sau* Demo để giải thích "vì sao nó chạy tin cậy"**
   - Khi thầy đã thấy rõ sản phẩm hoạt động thế nào, việc giải thích luồng `View → ViewModel → Model → Supabase` và 3 ADR (Supabase RLS, `pg_cron` trigger-only, Open-Meteo thay OpenAQ) trở nên thuyết phục và dễ hiểu hơn nhiều.
5. **Trung thực về giới hạn, bằng chứng kiểm thử và trạng thái phát hành**
   - Hội đồng SE đánh giá cao tính liêm chính kỹ thuật: phân biệt rõ dữ liệu **ước tính mô hình** vs số đo trạm, tách **tính năng nghiên cứu (FloodNet V7)** khỏi Must-have, nêu rõ `33/33` ca Must đã đạt (gồm `TC-Q-02`: 5/5 người đạt, TB 48 giây ngày 23/12), `8/8` lỗi đã xử lý qua PR (D4 đã đóng trên bản live nhờ PR #26; SHA triển khai chính xác trên Vercel và phiên sau đăng nhập chưa xác minh), CI `main@6b7d006` xanh (job build `2p41s`, cả run `2p49s`; kiểm Cloud & VoiceOver đạt ở `4dba6a0`) và BA, QA, PM đã ký duyệt `GO` ngày 23/12/2026.
6. **Phân vai đều & chuyển người mượt mà**
   - Tổng **15 phút** (khuyến nghị tập xong ở **14:30**), mỗi thành viên nói **≥ 3 phút**, kèm tối đa **10 phút Q&A**.

### So sánh nhanh flow cũ (Claude gốc) vs flow Product-First mới

| Hạng mục | Bản nháp Claude gốc (16 slide) | Bản Tiếng Việt mới (16 slide) |
|---|---|---|
| Trình tự chính | Bài toán → Cam kết → **Kế hoạch/Rủi ro → Kiến trúc/ADR** → Demo → Kiểm thử → Kết luận | Bài toán → **Giải pháp 3 bước → Phạm vi/NFR → Demo & Độ tin cậy UX → Kiến trúc/ADR → Kế hoạch/Rủi ro** → Kiểm thử/CI → Lỗi/Coverage → Bài học/AI → Kết luận |
| Ảnh giao diện | Ảnh cũ từ `ccc1446` (19–21/12) | Ảnh mới 2× retina từ cây mã `main@6b7d006` (PR #28 đã merge): có chuông thông báo PR #27, độ ẩm 74%, ngưỡng đã lưu, bản đồ ngập V7 dạng ghim khu vực 1 km |
| Điểm nhấn sản phẩm | Thiếu slide tổng quan giải pháp trước demo | Có Slide 3 (Hành trình 3 bước + ranh giới minh bạch) và Slide 8 (4 trạng thái FR-10 + mở rộng V7) |

---

## 2. Cách đưa lên Canva trong 2 bước

Theo **Canva Help Center** (*Import PowerPoint files*), Canva hỗ trợ `.pptx` tối đa 300 MB, 300 slide và 1.400 phần tử (deck này chỉ **~1,1 MB, 16 slide**):

1. Mở [canva.com](https://www.canva.com/), kéo thả file `DiDung-PA5-Presentation-VN.pptx` thẳng vào trang chủ Canva (hoặc nhấn **Create / Upload → Import file**).
2. Canva sẽ tự chuyển thành thiết kế chỉnh sửa được với font **Noto Sans**, giữ nguyên màu `#FCECD8` / `#486C2F`, shadow, bảng và ảnh.
   - **Lưu ý quan trọng:** theo Canva Help Center, speaker notes trong `.pptx` **không luôn tự chép sang ô Notes của Canva** khi import. Dùng mục 3 bên dưới để dán trực tiếp vào ô **Notes** bên dưới mỗi slide trong Canva Editor.

---

## 3. Phân bổ thời gian & Speaker Notes (copy vào ô Notes trên Canva)

| Slide | Người nói | Thời gian | Nội dung chính |
|---|---|---|---|
| 1–4 | **Tiến** (BA) | 0:00–3:15 (3:15) | Bìa, Bài toán & Người dùng, Giải pháp 3 bước, Phạm vi & NFR |
| 5–8 | **Đạt** (Design/Demo) | 3:15–7:40 (4:25) | Demo hành trình Thủ Đức → Bến Thành, Dự báo +1…+6h, Ngưỡng & Chuông, An toàn UX & V7 |
| 9–11 | **Hiếu** (PM) | 7:40–10:55 (3:15) | Kiến trúc MVVM, 3 ADR cốt lõi, Kế hoạch vs Thực tế & Rủi ro |
| 12–16 | **Hào** (QA) | 10:55–15:00 (4:05) | Chiến lược/CI, Kết quả 33 ca Must, Lỗi D1–D8 & Coverage, Bài học/AI, Quyết định phát hành |

### Lời dẫn từng slide (copy trực tiếp vào Canva Notes)

- **Slide 1 (0:00–0:35 · Tiến):** Chào thầy. Em là Tiến, đại diện nhóm 10 giới thiệu đồ án DiDung — ứng dụng web hỗ trợ quyết định trước khi ra ngoài tại TP.HCM. Nhóm đi từ bài toán thực tế, giải pháp sản phẩm, demo luồng dùng thật, rồi mới đi sâu vào kiến trúc và bằng chứng kiểm thử. Em xin bắt đầu từ vấn đề người đi đường đang gặp phải.
- **Slide 2 (0:35–1:30 · Tiến):** Khi muốn biết chiều nay có nên đi sớm hay mang khẩu trang, người đi đường ở TP.HCM phải mở nhiều app khác nhau. Ứng dụng thời tiết không có ngưỡng cá nhân; bản đồ giao thông chỉ báo kẹt xe; tin tức thì đi sau. Khoảng trống lớn nhất là tính minh bạch: đâu là ước tính mô hình, số còn mới không và khi nào chạm mức bản thân quan tâm.
- **Slide 3 (1:30–2:30 · Tiến):** Đây là tổng quan giải pháp DiDung trước khi đi vào demo trực tiếp. Toàn bộ trải nghiệm gói gọn trong 3 bước: xem hiện trạng 168 phường/xã TP.HCM, kiểm xu hướng lịch sử 7 ngày và dự báo PM2.5 6 giờ tới, cuối cùng là lưu khu vực và nhận cảnh báo cá nhân không bị spam. Điểm khác biệt cốt lõi là tính trung thực dữ liệu.
- **Slide 4 (2:30–3:15 · Tiến):** Nhóm cam kết 12 Use Case Must và 3 thước đo chất lượng — cả ba đều đạt: tốc độ P95 1,20–1,92 giây (mục tiêu ≤ 2 giây), UAT 5/5 người mới hoàn thành trong trung bình 48 giây (mục tiêu 4/5 trong 60 giây), và cách ly dữ liệu tuyệt đối giữa các tài khoản (HTTP 401). *Câu chuyển:* "Bây giờ mời Đạt dẫn thầy đi qua hành trình sản phẩm thực tế."
- **Slide 5 (3:15–4:30 · Đạt):** Chào thầy, em là Đạt. Em xin trình diễn theo đúng câu chuyện người dùng: đang ở Thủ Đức có hẹn ở Bến Thành. Từ trang chủ công khai, em đăng nhập vào `/app`. Trên một màn hình gọn gàng, người dùng đọc ngay US AQI 62 mức trung bình, PM2.5 18,4 µg/m³, khả năng mưa 15%, độ ẩm 74%, gió 3,3 km/h và liên kết nguồn Open-Meteo · CAMS ở cuối trang.
- **Slide 6 (4:30–5:35 · Đạt):** Để trả lời câu hỏi "đi sớm có ít bụi hơn không?", em giữ nguyên biểu đồ mặc định khi mở Tổng quan. Một chi tiết kỹ thuật quan trọng là mốc +1 đến +6 luôn neo theo giờ phát hành của lượt CAMS chứ không dùng giờ hệ thống tải về — nhờ vậy tránh hiển thị sai khung giờ nếu server đồng bộ lại.
- **Slide 7 (5:35–6:40 · Đạt):** Không ai nhớ mở app mỗi ngày, nên người dùng lưu Bến Nghé và đặt ngưỡng US AQI 100. Khi bản ghi đủ mới chạm hoặc vượt 100, job đánh giá tạo đúng một thông báo trên chuông ở góc phải theo ngày Việt Nam. Người dùng bấm Đánh dấu đã đọc là lưu bền, còn tài khoản B cố tình thao tác vào mục của A sẽ nhận HTTP 401.
- **Slide 8 (6:40–7:40 · Đạt):** Một sản phẩm đáng tin còn ở cách xử lý lúc thiếu hoặc lỗi dữ liệu: luôn tách rõ đang tải, thiếu dữ liệu, dữ liệu quá 3 giờ và nút Thử lại. Riêng phần nguy cơ ngập V7 ở bên phải là nhánh nghiên cứu mở rộng nằm ngoài Must-have: nhóm đã đổi sang ghim theo khu vực giống bản đồ AQI, giữ nhãn "Chưa hiệu chỉnh" và ghi rõ phạm vi 1 km. *Câu chuyển:* "Sau đây Hiếu sẽ trình bày kiến trúc phía sau sản phẩm."
- **Slide 9 (7:40–8:45 · Hiếu):** Chào thầy, em là Hiếu. Phía sau trải nghiệm vừa rồi là kiến trúc MVVM rất kỷ luật. Giao diện thuần trong `src/app` và `src/components` không tự fetch nguồn ngoài. Mọi request đi qua ViewModel hooks/Zustand, tới lớp Model trong Next.js API Routes rồi mới đọc Supabase có RLS. Việc đồng bộ mỗi giờ được `pg_cron` kích hoạt nhưng toàn bộ logic nghiệp vụ vẫn nằm ở server TypeScript.
- **Slide 10 (8:45–9:40 · Hiếu):** Ba ADR lớn nhất giải thích rõ mọi đánh đổi của hệ thống: Supabase Cloud với RLS bảo vệ từng tài khoản; cron trigger-only để giữ logic trong TypeScript dễ unit test; và chuyển từ OpenAQ sang Open-Meteo do TP.HCM quá thiếu trạm đo còn sống. Chính vì vậy, nhóm luôn ghi nhãn "ước tính mô hình" thay vì phóng đại độ chính xác.
- **Slide 11 (9:40–10:55 · Hiếu):** Về quản lý dự án, nhóm giữ đúng phân công 4 vai trò và đi qua các cột mốc từ PA4, bộ kiểm thử `ccc1446` đến hợp nhất xanh toàn bộ PR #24–#28 vào `main@6b7d006` ngày 23/12. Hai rủi ro dữ liệu R1 (OpenAQ) và R3 (ngập) giúp nhóm tinh gọn phạm vi sát dữ liệu thật. Riêng R5 đang tiếp tục theo dõi: cổng lời khuyên AI trả 401 suốt 169 lượt Cloud nên thẻ lời khuyên hiện trạng thái trống an toàn, còn luồng Open-Meteo có cơ chế thử lại 2 lần khi gặp lỗi tạm thời. *Câu chuyển:* "Tiếp theo Hào sẽ trình bày bằng chứng kiểm thử."
- **Slide 12 (10:55–11:55 · Hào):** Chào thầy, em là Hào. Trước khi kiểm thử, PA4 đã khóa cứng 33 ca Must chia theo 4 tầng và 4 điều kiện thoát. Trên `main@6b7d006`, GitHub Actions CI chạy 6 bước tự động xanh hoàn toàn (job build 2 phút 41 giây, cả run 2 phút 49 giây) với 137/137 Vitest và 36/36 Chromium smoke, cùng bộ PA4 API (17 đạt, 1 bỏ qua staging) và PA4 Web (13/13). Riêng phần kiểm Cloud và VoiceOver đã đạt ở mốc `4dba6a0` và chưa chạy lại trên `6b7d006`.
- **Slide 13 (11:55–12:50 · Hào):** Cập nhật ngày 23/12 từ báo cáo PA5: nhóm đã hoàn tất toàn bộ 33/33 ca Must, đạt 100%, 0 Fail, 0 Blocked và 0 Not Run. Trong đó `TC-Q-02` có 5/5 người tham gia tự chọn khu vực và đọc AQI trong dưới 60 giây (trung bình 48 giây). Trên nhánh chính `main@6b7d006` sau khi merge PR #28, GitHub Actions CI cũng xanh 100% với 137/137 Vitest và 36/36 Chromium smoke.
- **Slide 14 (12:50–13:45 · Hào):** Toàn bộ 8 trên 8 lỗi đã được xử lý qua PR, gồm D4 đã đóng sau khi PR #26 đưa route `/app/[[...section]]` lên `didung-air-quality.vercel.app` (lúc 20:58 ICT ngày 23/12: `/auth` trả 200 và `/app` chuyển khách sang `/auth?next=/app`). Nhóm ghi nhận trung thực là SHA triển khai chính xác trên Vercel và phiên sau đăng nhập production chưa xác minh trực tiếp. Coverage tầng Model đo trên `ccc1446` đạt 47,09% câu lệnh và 43,69% nhánh.
- **Slide 15 (13:45–14:25 · Hào):** Ba bài học lớn nhất của nhóm: một là build xanh vẫn có thể sai giao diện đầu tiên người dùng thấy (lỗi D3 ở màn dự báo đầu, quy tắc D-07 về mốc phát hành); hai là nếu làm Scrum, mỗi sprint sẽ giao thẳng lát cắt dọc trên preview URL; ba là khi dùng AI hỗ trợ tổng hợp, mọi con số và mẫu số đều phải được người thật kiểm tra lại.
- **Slide 16 (14:25–15:00 · Hào / Hiếu):** Đối chiếu cả bốn điều kiện thoát của PA4: 33/33 ca Must đã chạy và đạt 100% (gồm UAT 5/5 người đạt, TB 48 giây), 8/8 lỗi đã sửa và đóng kể cả D4 ở PR #26 trên bản live, CI trên `main@6b7d006` xanh hoàn toàn, và BA, QA, PM đã ký duyệt ngày 23/12 cho quyết định `GO`. Phần trình bày của nhóm 10 đến đây là hết, cảm ơn thầy và mời thầy đặt câu hỏi ạ.

---

## 4. Phương án dự phòng & 6 câu hỏi Q&A dễ bị hỏi

- **Mất mạng / lỗi OAuth khi demo:** chuyển sang bản PDF `DiDung-PA5-Presentation-VN.pdf` (Slide 5–8) hoặc video dự phòng quay đúng SHA.
- **Không tải được tile Mapbox:** dùng ô chọn khu vực bằng danh sách (`TC-UI-12`), không tuyên bố đã kiểm chứng tile live.
- **Chưa đến giờ chạy job cảnh báo:** mở thông báo đã chuẩn bị sẵn, giải thích quy tắc chạy theo lịch mỗi giờ (`pg_cron`).
- **6 câu hỏi Q&A trọng tâm:**
  1. *Vì sao bỏ OpenAQ?* — TP.HCM chỉ còn 1 cảm biến low-cost sống trong bán kính 25 km (ADR-004); đổi sang Open-Meteo CAMS và ghi rõ nhãn ước tính mô hình.
  2. *Vì sao không dùng giờ tải về (`fetched_at`) làm mốc dự báo?* — Đồng bộ lại có thể tải cùng 1 lượt CAMS; D-07 luôn neo +1…+6 vào giờ phát hành (`issue_time`).
  3. *Nếu AQI đúng bằng ngưỡng (100) thì sao?* — D-08 dùng điều kiện `≥`, yêu cầu dữ liệu đủ mới (≤ 3 giờ) và tối đa 1 thông báo/ngưỡng/ngày lịch `Asia/Ho_Chi_Minh`.
  4. *CI xanh đã đủ để phát hành chưa?* — CI trên `main@6b7d006` (run `#51344590089`: job build `2p41s`, cả run `2p49s`) xanh hoàn toàn với 137/137 Vitest và 36/36 Chromium; PA4 API đạt 17/17 (+1 bỏ qua staging) và PA4 Web đạt 13/13; kiểm Cloud & VoiceOver đạt ở `4dba6a0` (chưa lặp lại trên `6b7d006`); UAT `TC-Q-02` đạt 5/5 (TB 48s); `8/8` lỗi đã sửa/đóng qua PR (D4 đóng trên bản live nhờ PR #26; SHA triển khai chính xác và phiên đăng nhập live chưa xác minh); BA, QA và PM đã ký duyệt `GO` ngày 23/12/2026.
  5. *Bản đồ ngập V7 có phải cam kết của MVP không?* — Không; là nhánh nghiên cứu mở rộng ngoài Must-have, hiển thị ước tính cao nhất trong bán kính 1 km, chưa hiệu chỉnh xác suất toàn phường.
  6. *Nếu dùng Scrum thay vì Waterfall thì nhóm đổi gì?* — Mỗi sprint giao một lát cắt dọc hoàn chỉnh trên URL preview có SHA rõ ràng và BA duyệt ngay màn hình đầu tiên.

---

## 5. Nguồn đối chiếu

- [Canva Help Center — Import PowerPoint files](https://www.canva.com/help/importing-powerpoint-files/) (giới hạn định dạng, kích thước, phần tử, lưu ý không hỗ trợ Chart/SmartArt và speaker notes).
- **SE Capstone Final Presentation Rubric & Product Demo Storytelling:** nguyên tắc *Problem → Solution → Demo → Architecture → Proof*, nhấn mạnh demo theo luồng công việc thay vì liệt kê tính năng và minh bạch giới hạn kỹ thuật.
- Tài liệu repo: [design.md](../../../design.md), [03-yeu-cau.md](../../../docs/specs/2026-12-13-pa5/03-yeu-cau.md), [12-live-demo-van-dap.md](../../../docs/specs/2026-12-13-pa5/12-live-demo-van-dap.md), [2026-12-23-flood-area-pins.md](../../../docs/specs/2026-12-23-flood-area-pins.md), và bản nháp [Claude Artifact của Hào](https://claude.ai/artifact/4STBNgBt4w7e3fJCrr9FTm#slide-b078d5ee070e).
