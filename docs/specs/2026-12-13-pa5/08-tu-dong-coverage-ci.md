# 08 · Unit test, coverage, tự động hóa và CI

[Mục lục](README.md) · [Phân công](00-jira.md) · [Mẫu PA5](https://docs.google.com/document/d/1s3f8w0kwpWyAgqMwN6V7FojXWpLVFCXLqXEu658bB-8/edit?tab=t.0)

**Q2, Q3, H1** · Bốn đầu ra cần có là thống kê unit test, ảnh coverage, bảng bốn kịch bản hệ thống và link CI trên PR thành công. Đối chiếu [scripts của 4aa13ac](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/package.json) với SHA thực tế trước khi ghi báo cáo.

## Phân loại kết quả

- Xem [các bộ test](https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/4aa13ac/tests). Tách kiểm tra hàm nghiệp vụ độc lập khỏi ca đi qua API hay adapter. 73 lượt Unit/API cũ chưa cho biết số unit test.
- Statement coverage đo phần câu lệnh được thực thi. Branch coverage đo phần nhánh quyết định được đi qua. Ví dụ kiểm tra một lần tạo thông báo có thể bỏ sót nhánh ngăn tạo trùng.
- Ghi framework, phạm vi file nghiệp vụ, loại trừ và lý do, số test, hai tỷ lệ và ảnh báo cáo. Nếu chưa đo được thì ghi thiếu minh chứng. Mốc 90% trong PA4 là tỷ lệ đạt các ca Must đã chạy.
- Chỉ sử dụng các bộ đã có theo kế hoạch. Nếu cần viết thêm test, đổi stack hoặc cấu hình liên quan, áp dụng quy trình [AGENTS.md](../../../AGENTS.md).

| SHA | Framework, phạm vi | Unit đạt / tổng | Statements | Branches | Nhánh thiếu và link |
|---|---|---|---|---|---|
| … | … | … | … | … | … |

## Tận dụng bốn kịch bản có sẵn

| UC | Kịch bản và file tại mốc tham chiếu | Bộ | Kết quả PA5, SHA, link |
|---|---|---|---|
| 04 | [TC-04-01 đăng nhập hợp lệ](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/tests/use-case-flows.e2e.ts#L65) | test:e2e | — |
| 04 | [TC-04-02 sai mật khẩu, không vào dữ liệu riêng](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/tests/use-case-flows.e2e.ts#L105) | test:e2e | — |
| 05 | [TC-05-01 lưu và mở lại ở phiên khác](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/tests/requirements.pa4-web.ts#L78) | test:pa4:web | — |
| 05 | [TC-05-05 lỗi khi lưu, giữ danh sách cũ](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/tests/requirements.pa4-web.ts#L157) | test:pa4:web | — |

Hai kịch bản mỗi UC đáp ứng cấu trúc đề. Khi nộp, thay link bằng phiên bản đã chạy. Ghi rõ Playwright dùng fixture, tách kiểm tra dịch vụ thật. Ca sai mật khẩu chưa bao phủ hết TC-Q-03.

## Kiểm tra CI trên PR

[main tại 30c3701](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/30c3701/.github/workflows/ci.yml) có typecheck, lint, build. [Ứng viên 4aa13ac](https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/.github/workflows/ci.yml) còn có Unit/API và Chromium smoke. Hai bộ test:pa4:api và test:pa4:web có script riêng. Đọc log trước khi tuyên bố đã chạy.

- [ ] Link PR, workflow, run, SHA và ảnh các bước thành công, ít nhất build và unit test.
- [ ] Bảng phân biệt bước CI với chạy cục bộ, bao gồm hai kịch bản UC-05.
- [ ] Ảnh phân tích tĩnh gắn với H1 và báo cáo coverage gắn với Q2.
- [ ] Nếu SHA sau merge khác SHA được review, ghi rõ lần xác minh bản cuối.
