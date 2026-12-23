# AI Usage Log — DiDung (Tổng hợp nhóm, Tuần 9)

> **Vị trí trong repo:** `docs/ai-usage/week9/team-logs.md`
> **Dự án:** DiDung — Air Quality Assessment Service (Nhóm 10 · Lớp 24C05)
> **Phạm vi thời gian:** Tuần 9 (`02–09/12/2026 ICT`, theo `docs/management/weekly/W9-status.docx`)
> **Người tổng hợp:** Nguyễn Thành Đạt (`24127020`)
> **Ngày tổng hợp:** `23/12/2026`

## 1. Mục đích, phạm vi & nguồn đối chiếu

Tài liệu này tổng hợp nhật ký sử dụng AI của **Tuần 9**, bao gồm hoàn thiện và nộp **PA4 — Test Plan & Test Cases** (`DID-88–98`, `DID-102`, `PR #17`), báo cáo tuần W9 (`DID-100`, `PR #18`), EDA dữ liệu ngập ngoại tuyến (`DID-99`), xây dựng bộ kiểm thử/CI và sửa lỗi chặn PA4 trên nhánh `fix/pa4-saved-location-blockers`, được ánh xạ đúng theo từng nhóm task được giao.

**Nguồn đối chiếu:**
- `pa/PA4/10-PA4.pdf §6` (*AI Usage Log*, 6 dòng bao phủ đủ 4 thành viên).
- `docs/management/weekly/W9-status.docx` (mốc chốt `08/12/2026`).
- `TranMinhTien.md` (mục `2026-12-06`, phần sửa lỗi chặn PA4).
- GitHub `PR #17` (`d4bd7a6`), `PR #18` (`30c3701`), các commit `cfa4890`..`4aa13ac`, `1b5e677`, `86706d1`, `722fd90`, `e4c3a85`, `a227aab`, `e718859`, `e73a1da`, `5914620`.

## 2. Tổng quan theo task được giao

| Thành viên | MSSV | Task Tuần 9 (`W9-status.docx`) | Công cụ AI ghi nhận | Minh chứng chính |
| --- | --- | --- | --- | --- |
| Nguyễn Thành Đạt | 24127020 | `DID-92`, `DID-99`, tổng hợp PA4 (`PR #17`) | Codex; Antigravity | `pa/PA4/10-PA4.pdf §6` (dòng 1, 5, 6), `PR #17`, `e718859`, `e73a1da` |
| Võ Đình Cao Minh Hào | 24127035 | `DID-89`, `DID-90`, `DID-95`, `DID-97`, `DID-100` (`PR #18`); bộ test/CI | Codex (tổng hợp báo cáo) | `pa/PA4/10-PA4.pdf §6` (dòng 2), `PR #18`, `4aa13ac`, `989ea5c` |
| Trần Minh Tiến | 24127130 | `DID-88`, `DID-91`, `DID-93`, `DID-96`; sửa lỗi chặn PA4 (`06/12`) | Codex (tổng hợp báo cáo); Claude Code / Claude Desktop | `pa/PA4/10-PA4.pdf §6` (dòng 3), `1b5e677`, `86706d1`, `722fd90`, `e4c3a85` |
| Trương Lê Trung Hiếu | 24127169 | `DID-94`, `DID-98`, `DID-102` | Codex (tổng hợp báo cáo) | `pa/PA4/10-PA4.pdf §6` (dòng 4), `PR #17` |

---

## 3. Chi tiết nhật ký theo thành viên

### 3.1. Nguyễn Thành Đạt (`24127020`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02–09/12/2026 | Codex | `DID-92`: soạn nháp danh mục ca kiểm thử UI/Hệ thống và sáu đặc tả chi tiết. | Đối chiếu mã ca và kết quả kỳ vọng với Jira, PA2 SRS và PA3 screen specifications; giữ nguyên yêu cầu dự báo PM2.5 và retry, nêu rõ các khoảng trống cài đặt; đánh dấu rà soát độc lập đang chờ. | `pa/PA4/10-PA4.pdf §6` (dòng 1); `PR #17` |
| 2 | 08–09/12/2026 | Codex | Tổng hợp các phần PA4 từ PA1–PA3, Jira và repo; làm mới truy vết `DID-92` và nêu rõ ranh giới `DID-99` (`5914620`, `PR #17`). | Xác nhận mẫu báo cáo dùng chung, giữ nguyên các ca UI trước đó và kiểm tra khác biệt giữa baseline/`main` với nhánh tính năng. Ghi rõ phân tích PM2.5 `DID-99` còn chờ dữ liệu đích lịch sử kèm nguồn gốc và baseline tuần tự tái lập được; EDA ngập thuộc tập dữ liệu ngoại tuyến tách riêng. | `pa/PA4/10-PA4.pdf §6` (dòng 5); `5914620`; `PR #17` (`d4bd7a6`) |
| 3 | 01–09/12/2026 | Antigravity; Codex | `DID-99` & EDA dữ liệu ngập ngoại tuyến (`a227aab`, `e718859`, `e73a1da`): khảo sát IRD, MODIS, NASADEM, VIIRS và thời tiết Open-Meteo; dựng 3 notebook kiểm tra chất lượng dữ liệu. | Kiểm tra dữ liệu thiếu và nguồn gốc dữ liệu. Xác nhận tập TP.HCM 3h v3 ngoại tuyến (`01/09–30/11/2025`) gồm `92` ô-khung ngập xác nhận, `0` ô-khung khô xác nhận và `5` dòng không có nhãn (`hcm_old_3h_v3/quality_report.json`); việc đánh giá dự báo PM2.5 vẫn theo dõi ở `DID-99`. | `pa/PA4/10-PA4.pdf §6` (dòng 6); `a227aab`, `e718859`, `e73a1da`; `docs/specs/2026-12-04-*`, `2026-12-05-*` |

### 3.2. Võ Đình Cao Minh Hào (`24127035`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 01–09/12/2026 | Codex (tổng hợp báo cáo) | `DID-89`, `DID-90`, `DID-95`, `DID-97`: hỗ trợ soạn nháp §2.2–2.9 Test Plan (các tầng kiểm thử, kỹ thuật EP/BVA), danh mục 34 ca và bảng theo dõi rà soát chéo; đồng thời thực hiện `DID-100` (báo cáo W9, `PR #18`) và bộ kiểm thử/CI (`cfa4890`..`4aa13ac`). | Kiểm tra các mục tiêu NFR của PA2, quyết định `D-06–D-11` của PA3 và tổng số ca trong danh mục; đồng bộ spec, UI preview, handoff PA4–PA5 và CI GitHub Actions trên `fix/pa4-saved-location-blockers` (`4aa13ac`). Rà soát con người được ghi nhận theo Jira. | `pa/PA4/10-PA4.pdf §6` (dòng 2); `PR #18` (`30c3701`); `cfa4890`, `c698264`, `ace946d`, `14c79b3`, `887c718`, `9ede6e4`, `b48e58a`, `989ea5c`, `4aa13ac` |

### 3.3. Trần Minh Tiến (`24127130`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02–09/12/2026 | Codex (tổng hợp báo cáo) | `DID-88`, `DID-91`, `DID-93`, `DID-96`: hỗ trợ soạn nháp §2.1 Test Scope, bảng quy tắc, ca chấp nhận và §5 RTM. | Đối chiếu mã PA2/PA3 và quy tắc ranh giới ngày / điều kiện `>=` của cảnh báo với nhánh `main` và nhánh tính năng. Trạng thái Jira và rà soát BA giữ nguyên tại mốc chốt PA4. | `pa/PA4/10-PA4.pdf §6` (dòng 3); `PR #17` |
| 2 | 06/12/2026 | Claude Code / Claude Desktop | Phân tích báo cáo lỗi QA PA4 (`PA4-Bang-loi-va-ca-bi-chan.docx`) và sửa lỗi chặn trên nhánh `fix/pa4-saved-location-blockers`: giữ nguyên cài đặt UC-05 đã duyệt trên nhánh đồng đội và bổ sung sửa `TC-11-04` (khóa chống lặp theo `Asia/Ho_Chi_Minh`), `TC-07-05` (redirect `/notifications`), `TC-10-04` (nút `Thử lại`), `TC-02-02` (toggle US AQI / PM2.5), `TC-08-03/07/09` (ràng buộc `domains=cams_global`, retry, kiểm đơn vị `pm2_5`, đối chiếu `meta.json`), `TC-09-03/04` (tách `issue_time` và `fetched_at`). | Chạy bộ kiểm thử chính thức của nhánh: `npx tsc --noEmit`, `npm run lint`, Vitest `73/73`, `npm run test:pa4:api` (`13` đạt, `1` bỏ qua `TC-NFR-05` thiếu biến staging), `npm run test:pa4:web` (`12/12` Playwright); tách thành 4 Conventional Commits và chỉ push sau khi người dùng duyệt. | `TranMinhTien.md` (`06/12/2026`); commits `1b5e677`, `86706d1`, `722fd90`, `e4c3a85` |

### 3.4. Trương Lê Trung Hiếu (`24127169`)

| # | Ngày (ICT) | Công cụ | Mục đích và phần sử dụng (theo task được giao) | Đã kiểm tra và sửa gì | Minh chứng |
| --- | --- | --- | --- | --- | --- |
| 1 | 02–09/12/2026 | Codex (tổng hợp báo cáo) | `DID-94`, `DID-98`, `DID-102`: hỗ trợ soạn nháp môi trường QA, 5 đặc tả kỹ thuật, hoàn thiện báo cáo PA4, đóng góp/AI log và checklist nộp Moodle. | Đối chiếu lệnh/nhánh repo, mẫu báo cáo, điều kiện tiên quyết chỉ dành cho QA và ngày trên Jira; giữ trạng thái chờ xác nhận giờ nộp Moodle và rà soát chéo con người. | `pa/PA4/10-PA4.pdf §6` (dòng 4); `PR #17` |

---

## 4. Ghi chú đối chiếu & cam kết trách nhiệm

- **Không tính trùng với Tuần 10:** Phiên sửa lỗi chặn PA4 ngày `06/12/2026` trong file `TranMinhTien.md` được đặt đúng tại Tuần 9 (nơi chứa các commit `1b5e677`..`e4c3a85`), và chỉ dẫn chiếu sang `docs/ai-usage/week10/team-logs.md`.
- **Trạng thái kiểm chứng:** Tất cả ca kiểm thử ở Tuần 9 được ghi đúng phạm vi và số lượng đã chạy; biên nhận Moodle `DID-102` và kết quả phân tích PM2.5 `DID-99` vẫn giữ trạng thái ghi nhận theo `W9-status.docx` và `pa/PA4/10-PA4.pdf`.
- **Trách nhiệm nhóm:** Mọi kết quả AI hỗ trợ soạn thảo, phân tích dữ liệu hay sửa lỗi đều được đối chiếu với repo, bộ test và tài liệu chuẩn; các thành viên chịu trách nhiệm trước giảng viên về nội dung đã nộp.
