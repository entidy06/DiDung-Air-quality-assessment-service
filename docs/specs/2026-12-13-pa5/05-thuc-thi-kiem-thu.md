# 05 · Thực thi kiểm thử và điều kiện nghiệm thu

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Hào Q1/Q4** điều phối. Mở [sổ 34 ca](17-so-34-ca.md) và [ma trận 19 yêu cầu](03-yeu-cau.md) cạnh [PA4 §2.6, §4, §5](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit).

## Trước và trong lần chạy

1. Ghi SHA tích hợp, ngày giờ ICT, URL, browser, viewport, hệ điều hành và bộ dữ liệu. Bản local nối Supabase Cloud dùng chung và bản public là hai môi trường cần ghi riêng.
2. Kiểm tra build và smoke, tài khoản QA A/B, vùng L1/L2, đồng hồ và dữ liệu kiểm soát theo PA4. Thiếu tiền đề của ca nào thì ghi Blocked kèm lý do cho ca đó.
3. Hiếu giữ 9 TC-T, Đạt giữ 14 TC-UI và TC-C-01 tùy chọn, Tiến giữ 7 TC-B cùng TC-Q-02, Hào giữ TC-Q-01/03. Ưu tiên ca rủi ro cao trước. Đối chiếu manual, fixture và Cloud đúng phần mà mỗi nguồn chứng minh.
4. Ghi Actual bằng hành vi cụ thể kèm số liệu hoặc văn bản quan sát được. Đính kèm ảnh, trace hoặc log đã che thông tin riêng. Tên minh chứng nên chứa mã TC, SHA ngắn và lần chạy.
5. **Pass** khi đủ kỳ vọng. **Fail** nếu đã thực thi và sai kỳ vọng. **Blocked** khi có trở ngại khiến chưa kết luận được. **Not Run** khi chưa bắt đầu. Nếu mới kiểm tra một phần, ghi phần đó và nguyên nhân còn thiếu, không tự kết luận Pass.
6. Khi có lỗi, chuyển sang [06](06-quan-ly-loi.md). Giữ lịch sử lần cũ và kiểm tra lại trên bản sửa.

## Bảng tổng hợp theo mẫu PA5

| Level | Đơn vị đếm | Planned | Executed | Passed | Failed | Blocked | Not Run |
|---|---|---|---|---|---|---|---|
| Unit | Ca logic độc lập | — | — | — | — | — | — |
| Integration | Ca liên kết dịch vụ, API, DB | — | — | — | — | — | — |
| System | Hành trình web và phục hồi | — | — | — | — | — | — |
| Acceptance | Nghiệm thu nghiệp vụ và NFR | — | — | — | — | — | — |

Trong từng dòng, Executed = Passed + Failed. Planned = Executed + Blocked + Not Run khi phân loại đủ. Ghi danh sách mã gốc cho từng tầng. Không cộng lượt runner, 69 đặc tả repo và 34 mã PA4 thành một tổng. Một lỗi được chạy lại nhiều lần chỉ nhận một trạng thái cuối trong bảng nghiệm thu.

## Kết luận theo PA4

- Tỷ lệ thực thi = (Pass + Fail) / 33. Mục tiêu 100%. TC-C-01 báo riêng. Blocked và Not Run vẫn nằm trong 33 ca Must.
- Tỷ lệ đạt = Pass / (Pass + Fail). Mục tiêu ≥ 90%. Nếu chưa chạy ca nào thì ghi chưa tính được.
- Ví dụ giả định, 30 Pass và 3 Fail cho 90,91% trên 33 ca. Vẫn phải xét mức độ lỗi. 32 Pass và 1 Blocked chỉ thực thi 96,97%.
- Không còn Critical/High mở. Công khai ngoại lệ được duyệt và ảnh hưởng. Xin xác nhận BA, Tester, PM trước phát hành.

**Mẫu kết luận** — Trên SHA …, nhóm thực thi …/33, đạt …/… ca đã chạy. Có … Blocked, … Not Run, … lỗi Critical/High còn mở. Kết luận … vì … . Người xác nhận và liên kết … .
