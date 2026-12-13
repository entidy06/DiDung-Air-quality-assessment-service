# 04 · Implementation và đối chiếu thiết kế

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Hiếu H1/H2, Tiến T4, Đạt D1/D2** · Đầu ra là năm mục Implementation trong mẫu PA5. Chốt SHA trước khi dẫn đường dẫn code để người đọc mở lại đúng phiên bản.

## 1. Source Code and Structure

Ghi repository, SHA, tag và [hướng dẫn cài đặt](09-deployment-release.md). Giải thích MVVM bằng luồng đổi khu vực trên dashboard.

| Phần | Nơi tra cứu | Điều cần chỉ ra trên bản phát hành |
|---|---|---|
| View | src/app, src/components | Thao tác chọn vùng, biểu đồ và trạng thái hiển thị |
| ViewModel | src/hooks, src/stores | Giữ khu vực, khoảng thời gian, dữ liệu đang tải và kết quả hiển thị |
| Model | src/lib, src/app/api | Đọc dữ liệu, kiểm tra nghiệp vụ, trả nguồn và thời gian |
| Lưu trữ và lịch chạy | supabase/migrations | Dữ liệu thuộc ai, ai đánh giá cảnh báo và khi nào |
| Kiểm soát chất lượng | tests, .github/workflows | Bộ nào chạy trên PR, bộ nào chạy riêng |

## 2. Feature Status

Dùng [bảng 15 UC](03-yeu-cau.md). Với mỗi dòng, liên kết một kết quả kiểm thử và ghi giới hạn còn lại. Người duyệt chọn ngẫu nhiên một dòng và thử lần ngược từ TC đến commit.

## 3. Coding Standards and Code Review

Đối chiếu [AGENTS.md](../../../AGENTS.md) và [danh sách PR](https://github.com/entidy06/DiDung-Air-quality-assessment-service/pulls?q=is%3Apr). Ghi khoảng ngày, phạm vi PA5 hay toàn dự án, cách đếm PR và lượt review. Tách lượt phê duyệt trống khỏi góp ý kỹ thuật. Chọn 1–2 góp ý có tác dụng thật.

| PR và link góp ý | Vấn đề trước sửa | Commit phản hồi | Hành vi sau sửa | Reviewer |
|---|---|---|---|---|
| … | … | … | … | … |

## 4. Static Analysis

H1 lưu ảnh ESLint lần mới nhất có SHA hoặc link run. Ghi lỗi chính, vị trí, cách sửa và bằng chứng sau sửa. Báo typecheck và build riêng. Nếu không phát hiện lỗi trong đợt này, ghi đúng phạm vi, không tạo ví dụ giả.

## 5. Deviations from the Design

| Mốc đối chiếu | Phát hiện tại 4aa13ac cần kiểm tra lại | Bằng chứng cần cập nhật |
|---|---|---|
| D-07 | [ViewModel](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/hooks/use-environment.ts#L34-L41) khởi tạo AQI. [API](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/app/api/air-quality/forecast/route.ts) mặc định 24h | D1 cùng H2 xác nhận PM2.5 +1…+6 tính từ giờ phát hành. API có thêm điểm được phép |
| D-09 | [API lịch sử](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/app/api/air-quality/history/route.ts) nhận from/to, UI còn thiếu lựa chọn dài | D2 ghi cả thao tác trên UI và dữ liệu trả về theo khu vực |
| TC-T-04 | Kỳ vọng 404 trong test cũ khác 401 của BA | H2 ghi hành vi, tác động, quyết định và retest |
| PA3 §8 | Khu vực đã lưu và trung tâm thông báo từng thiếu ở main | Xác nhận tính năng đã vào SHA phát hành và hoạt động sau tải lại |

Với từng sai khác còn tồn tại, ghi nguyên nhân có nguồn, ảnh hưởng tới UC, quyết định giữ hay sửa, người xác nhận. Khi đã sửa, đưa vào lịch sử defect. Trước thay đổi UI phải duyệt bản vẽ. Thay đổi lớn cần spec riêng và phê duyệt theo repo. Tài liệu này hướng dẫn báo cáo, không thay các phê duyệt đó.
