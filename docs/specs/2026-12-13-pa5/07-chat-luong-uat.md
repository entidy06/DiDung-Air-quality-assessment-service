# 07 · Đo chất lượng và tổ chức buổi thử với 5 người

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**T3, D3, Q2, Q3** · Dùng mục tiêu đã xác nhận trong [PA4 §2.3, §4, §5](https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit). Ghi SHA, thiết bị, thời điểm và môi trường cho mỗi phép đo.

## TC-Q-02 · Tiến điều phối, Đạt quan sát

Mời sớm 5 người đại diện cho người dùng DiDung. Xin đồng ý trước khi tham gia và hỏi riêng nếu cần ghi hình. Dùng mã P1–P5. Chuẩn bị cùng trạng thái đã đăng nhập ở L1, chọn trước tên L2 thật có trong ứng dụng. Đặt lại trạng thái sau mỗi lượt.

**Lời giao nhiệm vụ gợi ý** — “Bạn chuẩn bị đi tới [tên L2]. Hãy dùng DiDung để tìm và đọc cho mình chỉ số AQI hiện tại của khu vực đó. Bạn có thể dừng bất kỳ lúc nào.”

Bấm giờ khi giao xong yêu cầu, dừng khi người tham gia đọc đúng AQI của L2. Đối chiếu giá trị trên màn hình tại thời điểm đó. Không chỉ vị trí nút. Nếu có trợ giúp, ghi nhận để tách khỏi số người hoàn thành độc lập. Nếu dịch vụ lỗi, ghi sự cố và cách xử lý.

| Mã | Thiết bị | Thời gian giây | Đúng vùng và AQI? | Có trợ giúp? | Đạt? | Quan sát |
|---|---|---|---|---|---|---|
| P1 | — | — | — | — | — | — |
| P2 | — | — | — | — | — | — |
| P3 | — | — | — | — | — | — |
| P4 | — | — | — | — | — | — |
| P5 | — | — | — | — | — | — |

**Kết luận** — …/5 người đúng, không trợ giúp, trong ≤ 60 giây. Mục tiêu ≥ 4/5. Mẫu nhỏ chỉ phản ánh buổi thử này. Tách số đo khỏi nhận xét chủ quan.

## TC-Q-01 · Hào ghi hiệu năng

Đo GET dashboard đã có cache với 50 người dùng đồng thời trên môi trường đã được phép thử tải. Tách lần làm nóng cache và thời gian làm mới dữ liệu bên thứ ba. Ghi số lượng, lỗi và P95 từng endpoint theo từng lần chạy. P95 là phân vị 95 của thời gian phản hồi. Trung bình nhanh vẫn có thể đi kèm P95 chậm.

| Lần, môi trường | Endpoint | Số đồng thời | Số request | Tỷ lệ lỗi | P95 ms | ≤ 2.000 ms? |
|---|---|---|---|---|---|---|
| … | current | … | … | … | … | … |
| … | map/snapshot | … | … | … | … | … |

## Các bằng chứng NFR còn lại

- D3 đối chiếu [PA3 P1–P7](../../design/pa3/accessibility-review.md). Ghi ảnh 390×844 và 1440×900, hiện tượng tràn ngang, bàn phím, focus, thông báo trạng thái, tương phản đo được, nội dung thay thế biểu đồ/bản đồ, reflow và giảm chuyển động. Nêu phần chưa thử bằng trình đọc màn hình.
- H2 và Q3 tách session thật, role giả lập, giới hạn đăng nhập, OAuth và khả năng phục hồi. Nếu không kiểm được trên Cloud dùng chung, ghi chi tiết phần bị chặn.
- H2 và T2 lưu bằng chứng tài khoản A/B chỉ đọc hoặc thay đổi bản ghi được phép. Không đưa email thật hoặc token vào log chia sẻ.
- FR-10, NFR-05/06 cần ảnh trạng thái lỗi, thiếu, cũ và thời điểm gốc. Không biến dữ liệu thiếu thành số 0.
