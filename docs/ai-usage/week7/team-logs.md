# AI Usage Log — DiDung (Tổng hợp nhóm, Tuần 7)

> **Vị trí trong repo:** `docs/ai-usage/week7/team-logs.md`
> **Dự án:** DiDung — Air Quality Assessment Service (Nhóm 10 · Lớp 24C05)
> **Phạm vi thời gian:** Tuần 7 (`09–15/11/2026 ICT`, theo `docs/management/weekly/W7-status.docx`)
> **Người tổng hợp:** Nguyễn Thành Đạt (`24127020`)
> **Ngày tổng hợp:** `23/12/2026`

## 1. Mục đích, phạm vi & nguồn đối chiếu

Tài liệu này tổng hợp nhật ký sử dụng AI của **Tuần 7** (giai đoạn khởi động PA3 — Software Design & Architecture, Epic `DID-22`, 25 task `DID-62–86` tạo ngày `11/11/2026`), phản ánh đúng trạng thái tại mốc chốt **`15/11/2026 23:59 ICT`**.

**Nguồn đối chiếu:**
- `docs/management/weekly/W7-status.docx` (mốc chốt `15/11/2026 23:59 ICT`: trạng thái `RED`, 0 Done / 3 In review / 2 In Progress / 20 To Do; không có commit/PR/CI trong tuần).
- `pa/PA3/10-PA3.pdf §9` (*AI Usage Log*, dòng 1 — Hào).

## 2. Tổng quan theo task được giao (tại mốc `15/11/2026`)

| Thành viên | MSSV | Task Tuần 7 (`W7-status.docx`) | Công cụ AI ghi nhận | Trạng thái tại `15/11/2026` |
| --- | --- | --- | --- | --- |
| Võ Đình Cao Minh Hào | 24127035 | `DID-82`, `DID-83–85`, `DID-86` | Codex | Đang soạn thảo (`DID-82`: 50%, `DID-83–85`: 90%) |
| Trương Lê Trung Hiếu | 24127169 | `DID-62–68` | Chưa có phiên AI trong tuần 7 | `To Do` (0%) — xem thực hiện ở `week8/team-logs.md` |
| Trần Minh Tiến | 24127130 | `DID-69–75` | Chưa có phiên AI trong tuần 7 | `To Do` (0%) — xem thực hiện ở `week8/team-logs.md` |
| Nguyễn Thành Đạt | 24127020 | `DID-77–81` | Chưa có phiên AI trong tuần 7 | `To Do` (0%) — xem thực hiện ở `week8/team-logs.md` |

---

## 3. Chi tiết nhật ký theo thành viên

### 3.1. Võ Đình Cao Minh Hào (`24127035`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | Đến 15/11/2026 | Codex | `DID-82` (§4.4 Sequence Diagrams: UC-01, UC-06, UC-08, UC-11 — 4 sơ đồ UML rút gọn có `alt` fragments, tích hợp ngày `15/11`, đạt 50%) và `DID-83–85` (§5.1 Chen ERD, §5.2 Data Spec, §5.3 Normalisation & Indexes — 4 hình Chen ERD cho 11 bảng + `auth.users`, 13 quan hệ FK, từ điển 83 cột, RLS 11 bảng, đạt 90%). Soạn nháp và rà soát tính nhất quán sơ bộ. | Thành viên xem lại bản nháp, yêu cầu chỉnh lời văn, định dạng mẫu, ký pháp Chen ERD và sơ đồ tuần tự gọn; AI áp dụng các chỉnh sửa và kiểm tra file PDF xuất ra. Tại mốc `15/11/2026`, phần đối chiếu tên phương thức lớp và ký duyệt chéo con người vẫn đang mở (hoàn tất ở Tuần 8). | `W7-status.docx`; `pa/PA3/10-PA3.pdf §9` (dòng 1) |

### 3.2. Trương Lê Trung Hiếu (`24127169`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| — | 09–15/11/2026 | Không có trong tuần 7 | `DID-62–68` (§1 contribution, §2.1 ASRs, §3.1 style, §3.3 container, §3.4 component, §3.5 deployment, §3.6 ADRs, nộp PA3). Tất cả đều ở trạng thái `To Do` (0%) tại mốc `15/11/2026`; hạn con được dời sang `20–22/11`. | Không có nội dung thực thi hay phiên AI được ghi nhận trong Tuần 7. Nhật ký AI khi hoàn thiện các mục này được ghi ở [`docs/ai-usage/week8/team-logs.md`](../week8/team-logs.md). | `W7-status.docx` |

### 3.3. Trần Minh Tiến (`24127130`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| — | 09–15/11/2026 | Không có trong tuần 7 | `DID-69–75` (§3.2 C4 context, §4.1 domain model, §4.3 class specs, §4.5 state machines, §7 traceability, §8 changes, §9 AI log). Ở trạng thái `To Do` (0%) tại mốc `15/11/2026`; mục §9 mới chỉ có dòng nháp của Hào. | Không có nội dung thực thi hay phiên AI được ghi nhận trong Tuần 7. Nhật ký AI khi hoàn thiện các mục này được ghi ở [`docs/ai-usage/week8/team-logs.md`](../week8/team-logs.md). | `W7-status.docx` |

### 3.4. Nguyễn Thành Đạt (`24127020`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| — | 09–15/11/2026 | Không có trong tuần 7 | `DID-77–81` (§4.2 class diagram, §4.6 design patterns, §6.1 screen flow, §6.2 screen specs, §6.3 accessibility). Tất cả đều ở trạng thái `To Do` (0%) tại mốc `15/11/2026`. | Không có nội dung thực thi hay phiên AI được ghi nhận trong Tuần 7. Nhật ký AI khi hoàn thiện các mục này được ghi ở [`docs/ai-usage/week8/team-logs.md`](../week8/team-logs.md). | `W7-status.docx` |

---

## 4. Ghi chú đối chiếu & cam kết trách nhiệm

- **Không suy diễn hoạt động ngoài mốc tuần:** Tuần 7 không ghi nhận commit/PR/CI nào trên repo; chỉ `DID-82–85` có bản nháp tích hợp trong tài liệu PA3 tại mốc `15/11/2026`. Toàn bộ các mục `DID-62–75`, `DID-77–81` và phần hoàn tất `DID-82–86` được tổng hợp đúng thời điểm trong `docs/ai-usage/week8/team-logs.md`.
- **Trách nhiệm nhóm:** Đầu ra AI chỉ hỗ trợ soạn thảo và rà soát sơ bộ; nhóm chịu trách nhiệm kiểm chứng đối chiếu với mã nguồn và PA2 trước khi đưa vào báo cáo nộp.
