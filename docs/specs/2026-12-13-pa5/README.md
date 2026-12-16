# PA5 DiDung · Hướng dẫn và hồ sơ làm việc

**Nhóm 10 · 13/12/2026** · [Đề PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0) · [PA4 đã review](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit) · [Jira](https://ntdat2428.atlassian.net/jira/software/projects/DID/boards/2)

Bộ hướng dẫn chuyển yêu cầu môn học thành đầu việc và chỗ ghi minh chứng. **20 Task Jira đã tạo và kiểm tra**. Các kết quả nghiệm thu, tỷ lệ đóng góp, release và biên nhận nộp bài còn để trống cho nhóm xác nhận.

## Bắt đầu theo người phụ trách

| Người | Việc cần khởi động | Jira theo mã trong tài liệu |
|---|---|---|
| Trương Lê Trung Hiếu | H1 tích hợp và H3 chuẩn bị môi trường. Xác minh hạn Moodle trong H5 ngay từ đầu | [H1 · DID-104](https://ntdat2428.atlassian.net/browse/DID-104) · [H2 · DID-106](https://ntdat2428.atlassian.net/browse/DID-106) · [H3 · DID-107](https://ntdat2428.atlassian.net/browse/DID-107) · [H4 · DID-117](https://ntdat2428.atlassian.net/browse/DID-117) · [H5 · DID-122](https://ntdat2428.atlassian.net/browse/DID-122) |
| Trần Minh Tiến | T1 chốt cách đánh giá. Mời người tham gia T3 sớm | [T1 · DID-103](https://ntdat2428.atlassian.net/browse/DID-103) · [T2 · DID-110](https://ntdat2428.atlassian.net/browse/DID-110) · [T3 · DID-111](https://ntdat2428.atlassian.net/browse/DID-111) · [T4 · DID-115](https://ntdat2428.atlassian.net/browse/DID-115) · [T5 · DID-118](https://ntdat2428.atlassian.net/browse/DID-118) |
| Nguyễn Thành Đạt | D1/D2 đối chiếu thiết kế. Chuẩn bị quay D4 song song | [D1 · DID-108](https://ntdat2428.atlassian.net/browse/DID-108) · [D2 · DID-109](https://ntdat2428.atlassian.net/browse/DID-109) · [D3 · DID-112](https://ntdat2428.atlassian.net/browse/DID-112) · [D4 · DID-119](https://ntdat2428.atlassian.net/browse/DID-119) · [D5 · DID-120](https://ntdat2428.atlassian.net/browse/DID-120) |
| Võ Đình Cao Minh Hào | Q1 mở sổ, thống nhất mã và nhận kết quả. Chuẩn bị slide Q5 | [Q1 · DID-105](https://ntdat2428.atlassian.net/browse/DID-105) · [Q2 · DID-113](https://ntdat2428.atlassian.net/browse/DID-113) · [Q3 · DID-114](https://ntdat2428.atlassian.net/browse/DID-114) · [Q4 · DID-116](https://ntdat2428.atlassian.net/browse/DID-116) · [Q5 · DID-121](https://ntdat2428.atlassian.net/browse/DID-121) |

- **Đọc nhanh** — Xem [00](00-jira.md) cho phần mình phụ trách, [01](01-kien-thuc.md) để thống nhất thuật ngữ, [15](15-kiem-tra-nop-bai.md) để biết cuối cùng phải giao gì.
- **Làm việc** — Tiến chốt [03](03-yeu-cau.md), Hào mở [17](17-so-34-ca.md), Hiếu cung cấp SHA và URL, người thực hiện ghi bằng chứng. Nếu đổi bản, giữ lịch sử và ghi kết quả mới.
- **Kiểm tra chéo** — Mở link Jira trong từng dòng phân công. Đối chiếu điều kiện bàn giao, nguồn và kết quả. Chỉ ghi phần được xác minh. Không đưa secret vào ảnh, file hoặc Jira.

## Mục lục

| File | Chủ trì hoặc sử dụng |
|---|---|
| [00 · Phân công Jira và tiêu chí bàn giao](00-jira.md) | Cả nhóm |
| [01 · Kiến thức cần nắm trước khi làm PA5](01-kien-thuc.md) | Cả nhóm |
| [02 · Kế thừa PA0–PA4 và xử lý khác biệt](02-ke-thua-pa0-pa4.md) | T1 |
| [03 · Ma trận 19 yêu cầu và trạng thái tính năng](03-yeu-cau.md) | T1, T2, T4 |
| [04 · Implementation và đối chiếu thiết kế](04-implementation.md) | H1, H2, T4, D1, D2 |
| [05 · Thực thi kiểm thử và điều kiện nghiệm thu](05-thuc-thi-kiem-thu.md) | Q1, Q4 và người chạy |
| [06 · Quản lý lỗi, kiểm tra lại và hồi quy](06-quan-ly-loi.md) | Q1, Q4 |
| [07 · Đo chất lượng và tổ chức buổi thử với 5 người](07-chat-luong-uat.md) | T3, D3, H2, Q2, Q3 |
| [08 · Unit test, coverage, tự động hóa và CI](08-tu-dong-coverage-ci.md) | Q2, Q3, H1 |
| [09 · Deployment, release và hướng dẫn người dùng](09-deployment-release.md) | H3, H4 |
| [10 · Kịch bản quay video 9 phút 30 giây](10-quay-video.md) | D4 |
| [11 · Dàn bài 18 slide và phân chia 15 phút](11-slide-thuyet-trinh.md) | Q5 và cả nhóm |
| [12 · Live demo, phương án dự phòng và vấn đáp](12-live-demo-van-dap.md) | D5, Q5 |
| [13 · Retrospective từ kế hoạch PA1 đến kết quả thực tế](13-retrospective.md) | T5 |
| [14 · Đóng góp thành viên và AI Usage Log](14-dong-gop-ai.md) | H5 và cả nhóm |
| [15 · Kiểm tra trước release và trước khi nộp](15-kiem-tra-nop-bai.md) | Q4, H4, H5 |
| [16 · Phạm vi EDA, dự báo PM2.5 và nghiên cứu ngập](16-eda.md) | Đạt, Tiến |
| [17 · Sổ thực thi 34 ca kế thừa PA4](17-so-34-ca.md) | Q1 và người chạy |

## Quy ước nguồn và phạm vi

1. Mẫu PA5 quy định đầu ra. [PA0–PA4](02-ke-thua-pa0-pa4.md) cho biết nhóm đã cam kết gì. Đề xuất phân công, mốc A–E, lịch quay, số slide cụ thể và lời dẫn là phương án của nhóm.
2. [Main 30c3701](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/30c3701) và [ứng viên 4aa13ac](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/4aa13ac) là mốc đối chiếu. Ghi SHA mới khi tích hợp. Các link tài liệu local phụ thuộc vào nhánh đang mở.
3. [DID-24](https://ntdat2428.atlassian.net/browse/DID-24) có 16 task mới, [DID-25](https://ntdat2428.atlassian.net/browse/DID-25) có 4 task mới. Giữ nguyên hạn cũ của epic và chưa đặt ngày cho các task. Xác nhận hạn chính thức ở Moodle.
4. Các file này là hướng dẫn, phiếu ghi và đối chiếu từ kế hoạch có sẵn. Việc sửa sản phẩm, UI, schema và bổ sung kiểm thử cần tuân thủ [quy tắc repo](../../../AGENTS.md).
