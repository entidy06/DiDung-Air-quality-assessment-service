# AI Usage Log — DiDung (Tổng hợp nhóm, Tuần 6)

> **Vị trí trong repo:** `docs/ai-usage/week6/team-logs.md`
> **Dự án:** DiDung — Air Quality Assessment Service (Nhóm 10 · Lớp 24C05)
> **Phạm vi thời gian:** Tuần 6 (`02–08/11/2026 ICT`, theo `docs/management/weekly/W6-status.docx`)
> **Người tổng hợp:** Nguyễn Thành Đạt (`24127020`)
> **Ngày tổng hợp:** `23/12/2026`

## 1. Mục đích, phạm vi & nguồn đối chiếu

Tài liệu này tổng hợp nhật ký sử dụng AI của **Tuần 6** (giai đoạn nộp/đóng PA2 SRS, báo cáo tuần W5, kiểm thử chức năng đăng nhập và triển khai Vercel ngày `02/11/2026`), được ánh xạ đúng theo từng **nhóm task được giao** trong `W6-status.docx` (`DID-40–58`, `DID-60`, `DID-61`).

**Nguồn đối chiếu:**
- `docs/management/weekly/W6-status.docx` (báo cáo trạng thái Tuần 6, mốc chốt `08/11/2026 23:59 ICT`).
- `docs/ai-usage/week4 - week5/team_ai_logs.md` (bản tổng hợp giai đoạn PA2 đã lưu trong repo).
- `TranMinhTien.md` (mục `2026-11-02`, do thành viên cung cấp).
- `pa/PA2/10-PA2.pdf`, `docs/test/login/login-test-report.md`, `PR #11`, `PR #12`, `PR #14`, các commit `c128adf`, `87c3e40`, `d688948`, `61ca7a2`, `4ea8e57`, `20b6e24`, `7fddaab`.

> **Lưu ý không tính trùng:** Một số phiên AI diễn ra trong giai đoạn PA2 (`30/10–03/11/2026`, gồm mục triển khai Vercel `02/11/2026` của Tiến và rà soát SRS/Figma của Hào, Đạt) đã được lưu trong `docs/ai-usage/week4 - week5/team_ai_logs.md`. Các dòng dưới đây dẫn chiếu chéo theo đúng task được giao của Tuần 6 và không được cộng trùng khi thống kê tổng số phiên.

## 2. Tổng quan theo task được giao

| Thành viên | MSSV | Task Tuần 6 (`W6-status.docx`) | Công cụ AI ghi nhận | Trạng thái trong Tuần 6 |
| --- | --- | --- | --- | --- |
| Trần Minh Tiến | 24127130 | `DID-40–49` (phần PA2 chốt `03/11`); triển khai Vercel `02/11` | Claude Code / Claude Desktop (Code tab) | Dẫn chiếu mục `02/11` (không tính trùng với `week4 - week5`) |
| Nguyễn Thành Đạt | 24127020 | `DID-50–52`, `DID-55`, `DID-56`, `DID-58` | ChatGPT / Codex | Đã dẫn chiếu `DID-50–52`; ghi nhận tổng hợp `DID-55/56/58` |
| Võ Đình Cao Minh Hào | 24127035 | `DID-40–49`, `DID-53`, `DID-54`, `DID-60`, `DID-61` | ChatGPT / Codex (phần PA2); không ghi nhận AI cho `DID-60/61` | Dẫn chiếu phần PA2; `DID-61` chạy kiểm thử trực tiếp |
| Trương Lê Trung Hiếu | 24127169 | `DID-43`, `DID-45`, `DID-57` | Chưa xác nhận (`Pending`) | Kế thừa bản nháp chờ xác nhận ở `week4 - week5` |

---

## 3. Chi tiết nhật ký theo thành viên

### 3.1. Trần Minh Tiến (`24127130`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02/11/2026 | Claude Code / Claude Desktop (Code tab) | Triển khai bản Production của DiDung lên Vercel từ nhánh `main` (sau khi đồng bộ `d73a715`), kiểm tra liên kết dự án và biến môi trường trước khi chạy `npx vercel --prod`. *(Dẫn chiếu chéo `docs/ai-usage/week4 - week5/team_ai_logs.md` mục 5 — không tính trùng).* | Xác minh đầy đủ biến môi trường Production, chọn triển khai `Production` thay vì `Preview`; ghi nhận URL `https://didung-air-quality.vercel.app` ở trạng thái `READY` và cờ cảnh báo Deployment Protection đang bật. | `TranMinhTien.md` (`02/11/2026`); commit `d73a715` |
| 2 | 03/11/2026 | Không ghi nhận phiên AI mới | `DID-40–49` (phần PA2 SRS chốt và chuyển `Done` theo đợt nộp ngày `03/11`). | Kết quả cuối nằm trong bản nộp PA2; không bổ sung tuyên bố sử dụng AI chưa có nguồn. | `W6-status.docx`; `pa/PA2/10-PA2.pdf` |

### 3.2. Nguyễn Thành Đạt (`24127020`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02–03/11/2026 | ChatGPT / Codex | `DID-50–52`: hoàn thiện screen inventory, luồng màn hình Figma prototype và đánh giá accessibility (`docs/design/pa2/accessibility-review.md`). *(Dẫn chiếu chéo mục `01–02/11` trong `week4 - week5/team_ai_logs.md` — không tính trùng).* | Rà soát luồng tương tác, phân biệt prototype Figma với chức năng backend đã cài đặt; commit tài liệu accessibility ngày `03/11`. | `c128adf`, `87c3e40`, `docs/design/pa2/accessibility-review.md` |
| 2 | 03–07/11/2026 | ChatGPT / Codex | `DID-55`, `DID-56`, `DID-58`: tổng hợp chỉ mục minh chứng PA2, biên bản họp `03/11`, bảng đóng góp và `docs/ai-usage/week4 - week5/team_ai_logs.md`; cập nhật bản PDF PA2 (`20b6e24`, `7fddaab`). | Đối chiếu lại nguồn từng thành viên, giữ nguyên trạng thái `Pending` cho các mục chưa xác nhận và không gộp suy diễn vào log của thành viên khác. Ghi nhận bản `pa/PA2/10-PA2.pdf` được chỉnh sau hạn `03/11` và chưa có biên nhận Moodle đính kèm trong repo. | `d688948`, `61ca7a2`, `20b6e24`, `7fddaab`, `pa/PA2/10-PA2.pdf` |

### 3.3. Võ Đình Cao Minh Hào (`24127035`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02–03/11/2026 | ChatGPT / Codex | `DID-40–49`, `DID-53`, `DID-54`: rà soát chéo PA2 SRS, use case, RTM, acceptance criteria, đánh giá nguồn Open-Meteo và hoàn thiện phần khai báo AI PA2. *(Dẫn chiếu chéo mục `30/10–03/11` trong `week4 - week5/team_ai_logs.md` — không tính trùng).* | Kiểm tra đối chiếu PA0/PA1/PA2 SRS, giữ các mục chưa đủ chứng cứ là `Unknown` và đánh dấu `BR-01/03/05` chờ quyết định. | `week4 - week5/team_ai_logs.md`; `pa/PA2/10-PA2.pdf` |
| 2 | 05–06/11/2026 | Không ghi nhận sử dụng AI | `DID-60` (báo cáo tuần W5, `05/11`) và `DID-61` (kiểm thử chức năng đăng nhập, `06/11`, kết quả `7 Pass / 0 Fail / 3 Blocked`). | Báo cáo và kết quả kiểm thử đăng nhập thực hiện trực tiếp kèm 10 ảnh đã che thông tin cá nhân; không dùng AI tạo kết quả pass/fail. | `4ea8e57`, `PR #14`, `docs/test/login/login-test-report.md` |

### 3.4. Trương Lê Trung Hiếu (`24127169`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 03/11/2026 | Chưa xác nhận (`Pending`) | `DID-43`, `DID-45`, `DID-57`: khảo sát dữ liệu nguồn, NFR đo lường được, tích hợp PA2 SRS và xuất `pa/PA2/10-PA2.pdf`. | Kế thừa nguyên trạng bản nháp chờ xác nhận tại mục 6 của `docs/ai-usage/week4 - week5/team_ai_logs.md`; không suy diễn công cụ, ngày hay bước kiểm tra chưa được xác nhận. | `docs/ai-usage/week4 - week5/team_ai_logs.md` (mục 6); `W6-status.docx` |

---

## 4. Ghi chú đối chiếu & cam kết trách nhiệm

- **Phạm vi & tính trung thực:** Các task được ánh xạ đúng theo `W6-status.docx`. Tài liệu không gán thêm phiên AI cho những công việc không có nhật ký xác thực (`DID-60`, `DID-61` hoặc các mục `Pending` của Hiếu).
- **Tránh đếm trùng:** Phiên `02/11/2026` của Tiến và các phiên `30/10–03/11/2026` của Đạt, Hào được dẫn chiếu về `docs/ai-usage/week4 - week5/team_ai_logs.md`.
- **Trách nhiệm nhóm:** Đầu ra AI chỉ đóng vai trò hỗ trợ soạn thảo, rà soát và thao tác kỹ thuật; các thành viên chịu trách nhiệm kiểm chứng nội dung, bảo vệ kết quả trước giảng viên và cập nhật các mục `Pending`.
