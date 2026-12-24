# AI Usage Log — DiDung (Tổng hợp nhóm, Tuần 8)

> **Vị trí trong repo:** `docs/ai-usage/week8/team-logs.md`
> **Dự án:** DiDung — Air Quality Assessment Service (Nhóm 10 · Lớp 24C05)
> **Phạm vi thời gian:** Tuần 8 (`16–22/11/2026 ICT`, theo `docs/management/weekly/W8-Status.docx`)
> **Người tổng hợp:** Nguyễn Thành Đạt (`24127020`)
> **Ngày tổng hợp:** `23/12/2026`

## 1. Mục đích, phạm vi & nguồn đối chiếu

Tài liệu này tổng hợp nhật ký sử dụng AI của **Tuần 8**, bao gồm hoàn thiện và nộp **PA3 — Software Design & Architecture** (`pa/PA3/10-PA3.pdf`, `PR #16`) và hoàn tất báo cáo trạng thái W6–W7 (`DID-76`, `PR #15`), được ánh xạ đúng theo từng nhóm task được giao (`DID-62–86`).

**Nguồn đối chiếu:**
- `pa/PA3/10-PA3.pdf §9` (*AI Usage Log*, đủ 4 mục cho cả 4 thành viên).
- `docs/management/weekly/W8-Status.docx` (mốc chốt `22/11/2026 23:59 ICT`).
- GitHub `PR #15` (`a3a63f5`), `PR #16` (`a255879`, `b9094ec`), commit `5b48a31`.

## 2. Tổng quan theo task được giao

| Thành viên | MSSV | Task Tuần 8 (`W8-Status.docx`) | Công cụ AI ghi nhận | Minh chứng chính |
| --- | --- | --- | --- | --- |
| Võ Đình Cao Minh Hào | 24127035 | `DID-82–86` (hoàn thiện §4.4, §5.1–5.3 & rà soát PA3); review `DID-76` (`PR #15`) | Codex | `pa/PA3/10-PA3.pdf §9` (dòng 1), `PR #15`, `PR #16` |
| Nguyễn Thành Đạt | 24127020 | `DID-77–81` (§§4.2, 4.6, 6.1–6.3); soạn báo cáo W6–W7 (`DID-76`) | Codex CLI (`gpt-6-luna`, `gpt-6.1-sol`, `gpt-6-astra`, parent Codex) | `pa/PA3/10-PA3.pdf §9` (dòng 2), `PR #15`, `PR #16`, `5b48a31` |
| Trương Lê Trung Hiếu | 24127169 | `DID-62–68` (§§1, 2.1, 3.1, 3.3–3.6, sơ đồ C4/Component/Deployment, ADR-001–005, nộp PA3) | Codex; Antigravity (Gemini) | `pa/PA3/10-PA3.pdf §9` (dòng 3), `PR #16` |
| Trần Minh Tiến | 24127130 | `DID-69–75` (§§3.2, 4.1, 4.3, 4.5, 7, 8, 9) | Antigravity (Gemini) | `pa/PA3/10-PA3.pdf §9` (dòng 4), `PR #16` |

---

## 3. Chi tiết nhật ký theo thành viên

### 3.1. Võ Đình Cao Minh Hào (`24127035`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 16–22/11/2026 | Codex | `DID-82–86`: hoàn thiện chỉnh sửa PA3 §§4.4, 5.1–5.3 và rà soát tính nhất quán trước khi gộp bản nộp `pa/PA3/10-PA3.pdf`; đồng thời review `PR #15` (báo cáo W6–W7, `DID-76`). *(Tiếp nối bản nháp ở `week7/team-logs.md`, không tính trùng công việc khởi tạo `15/11`).* | Xem lại bản nháp, yêu cầu chỉnh lời văn, định dạng theo mẫu, ký pháp Chen ERD và sơ đồ tuần tự rút gọn; AI áp dụng các chỉnh sửa và kiểm tra file PDF xuất ra. | `pa/PA3/10-PA3.pdf §9` (dòng 1); `PR #15` (`a3a63f5`); `PR #16` (`a255879`, `b9094ec`) |

### 3.2. Nguyễn Thành Đạt (`24127020`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 16–22/11/2026 | Codex CLI (`gpt-6-luna xhigh` ngữ cảnh; `gpt-6.1-sol high` lập kế hoạch/soạn thảo; `gpt-6-astra high` rà soát mô hình; Codex cha lấy minh chứng trình duyệt/tích hợp) | `DID-77–81`: hoàn thiện PA3 §§4.2 (Class Diagram), 4.6 (Design Patterns) và 6.1–6.3 (Screen Flow, Screen Specs, Accessibility Assessment), cùng sơ đồ và đặc tả màn hình. *(Cũng thực hiện hoàn thiện và gửi `PR #15` cho báo cáo W6–W7 `DID-76` ngày `17–18/11`).* | Đối chiếu mã nguồn repo, PA2, Jira và các sơ đồ tuần tự hiện có; xác minh tài liệu chính thức và tính toán độ tương phản; Astra duyệt cục bộ vòng 1 không có phát hiện lỗi; Codex cha chụp minh chứng Figma/production, render sơ đồ và chạy đạt `tsc`/`lint`/`build`. Ghi rõ: rà soát của mô hình không thay thế phê duyệt chéo con người; kiểm truy cập sau đăng nhập còn chờ (`NFR-04` theo dõi tại `D-11`). | `pa/PA3/10-PA3.pdf §9` (dòng 2); `5b48a31`; `PR #15`; `PR #16` |

### 3.3. Trương Lê Trung Hiếu (`24127169`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 16–22/11/2026 | Codex; Antigravity (Gemini) | `DID-62–68`: soạn thảo và định dạng PA3 §§1, 2.1, 3.1, 3.3–3.6, các sơ đồ SVG C4 L2 / Component / Deployment và bộ quyết định kiến trúc `ADR-001–005`. | Đối chiếu phiên bản stack, route, chính sách RLS và migration với mã nguồn repo cùng tài liệu chính thức (Next.js, Supabase, Open-Meteo, Vercel); sửa viền bảng, tỉ lệ sơ đồ và phân trang; kiểm mắt từng trang PDF xuất ra. Ghi chú theo `W8-Status.docx`: biên nhận nộp Moodle `DID-68` và đường dẫn file ADR độc lập chưa được xác minh tại mốc `22/11`. | `pa/PA3/10-PA3.pdf §9` (dòng 3); `PR #16` (`a255879`, `b9094ec`) |

### 3.4. Trần Minh Tiến (`24127130`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 16–22/11/2026 | Antigravity (Gemini) | `DID-69–75`: hoàn thiện PA3 §§3.2 (C4 L1 System Context), 4.1 (Domain Model), 4.3 (Class Specifications), 4.5 (State Machine Diagrams), 7 (Traceability Update), 8 (Changes Since PA2) và 9 (AI Usage Log). | Bám sát toàn bộ sơ đồ, thuộc tính/phương thức lớp, chuyển trạng thái và dòng RTM theo PA1, PA2, mã nguồn/migration và các phần PA3 §§4.2, 4.4, 5, 6 hiện có; xác minh ký pháp C4/UML 2.5.1 theo tài liệu tham chiếu chính thức; kiểm mắt sơ đồ đã render và các trang PDF xuất ra. | `pa/PA3/10-PA3.pdf §9` (dòng 4); `PR #16` (`a255879`, `b9094ec`) |

---

## 4. Ghi chú đối chiếu & cam kết trách nhiệm

- **Trạng thái Jira vs sản phẩm:** Theo `W8-Status.docx`, toàn bộ nội dung PA3 đã hợp nhất vào `pa/PA3/10-PA3.pdf` qua `PR #16` (`22/11/2026`), dù một số issue Jira còn ở trạng thái `To Do`/`In Review` tại mốc `22/11 23:59`.
- **Minh bạch giới hạn:** Rà soát bằng mô hình AI không được xem là phê duyệt chéo của con người; các mục chưa hoàn tất (kiểm truy cập sau đăng nhập, biên nhận nộp Moodle `DID-68`) được giữ nguyên trạng thái.
- **Trách nhiệm nhóm:** Mọi nội dung thiết kế, sơ đồ và trích dẫn kỹ thuật trong PA3 do các thành viên kiểm chứng và chịu trách nhiệm trước giảng viên.
