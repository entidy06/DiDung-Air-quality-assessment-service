# DiDung | Hồ sơ ôn vấn đáp quy trình đồ án

**Nhóm 10 · Introduction to Software Engineering · HCMUS**

**Mốc đối chiếu 08/12/2026, giờ Việt Nam (UTC+7)**

Tài liệu tổng hợp ý tưởng, quản lý dự án, yêu cầu, thiết kế, chức năng hiện hữu, kiểm thử, nghiên cứu ngập và các phiên làm việc truy được. Bắt đầu ở §1 để tập trình bày, sau đó dùng §2–§8 để mở bằng chứng và §9 để tự vấn đáp. Trong câu trả lời, nêu **baseline, bằng chứng, giới hạn**. Ví dụ, “ca này đã Pass trên fixture của nhánh ứng viên” đồng thời nêu được phiên bản, nơi chạy và phạm vi kết luận.

## Mục lục

1. [Câu mở đầu và cách xác định hiện trạng](#1-câu-mở-đầu-và-cách-xác-định-hiện-trạng)
2. [Tiến trình PA0–PA5 và quản lý nhóm](#2-tiến-trình-pa0pa5-và-quản-lý-nhóm)
3. [Các quy định phải nhớ](#3-các-quy-định-phải-nhớ)
4. [Yêu cầu, truy vết và kiểm soát thay đổi](#4-yêu-cầu-truy-vết-và-kiểm-soát-thay-đổi)
5. [Thiết kế và chức năng của ứng dụng](#5-thiết-kế-và-chức-năng-của-ứng-dụng)
6. [PA4, kết quả QA và bàn giao PA5](#6-pa4-kết-quả-qa-và-bàn-giao-pa5)
7. [Nghiên cứu ngập, Data Audit và EDA](#7-nghiên-cứu-ngập-data-audit-và-eda)
8. [Các phiên làm việc và dấu vết bàn giao](#8-các-phiên-làm-việc-và-dấu-vết-bàn-giao)
9. [Bộ câu hỏi vấn đáp](#9-bộ-câu-hỏi-vấn-đáp)
10. [Chỉ mục nguồn](#10-chỉ-mục-nguồn)

## 1. Câu mở đầu và cách xác định hiện trạng

> DiDung giúp người dân TP.HCM quyết định khi ra ngoài bằng thông tin ô nhiễm không khí, bối cảnh thời tiết, xu hướng ngắn hạn và thông báo theo ngưỡng cá nhân. Nhóm tổ chức đồ án theo các cổng PA, có lặp và điều chỉnh trong từng pha. Phạm vi từ PA1 tập trung vào AQI/PM2.5 vì dữ liệu ngập và triều chưa đủ để nghiệm thu một chức năng cảnh báo. Backend đồng bộ dữ liệu mô hình từ Open-Meteo vào Supabase Cloud. Giao diện sau đăng nhập đọc dữ liệu này, còn landing công khai dùng số minh họa. PA2 xác định yêu cầu, PA3 ra thiết kế và chốt các quy tắc nghiệp vụ, PA4 thiết kế kiểm thử có truy vết, PA5 dùng các ca đó để xác nhận bản triển khai. Nhóm vẫn khảo sát ngập ngoại tuyến. Muốn đưa ngập vào sản phẩm, cần dữ liệu kiểm chứng và một quyết định thay đổi phạm vi.

| Baseline | Bằng chứng tại mốc tổng hợp | Dùng để trả lời |
| --- | --- | --- |
| Nhánh chính GitHub | `origin/main` ở `a255879`, merge PR #16 ngày 22/11. CI Node 22 của SHA này thành công với typecheck, lint, build. | Chức năng đã tích hợp vào Git, mức kiểm chứng của CI trên main. [Main][main] · [PR #16][pr16] · [CI main][ci-main] |
| Nhánh ứng viên PA4 | `origin/fix/pa4-saved-location-blockers` ở `4aa13ac`, gồm tính năng và sửa lỗi QA, suite Vitest/Playwright và handoff. GitHub chưa trả về run cho nhánh này trong lượt kiểm. | Kết quả của nhánh ứng viên phải gắn lần chạy và môi trường. [Ứng viên PA4][qa-branch] · [Handoff][qa-handoff] |
| Nhánh kiểm thử API riêng | `origin/test/ci-codebase` ở `ace946d`, có validation và contract tests API/sync. GitHub chưa trả về run cho nhánh này trong lượt kiểm. | Nguồn công việc QA song song, đã có commit trên nhánh riêng. [Nhánh API][api-branch] · [Test plan API][api-plan] |
| Nghiên cứu ngập | Checkout `feat/flood-ml` ở `e718859`, trùng ref remote. Các script/spec tháng 12, cấu hình và đầu ra cục bộ còn có phần chưa commit. `src/`, migrations, CI và `package.json` của checkout hiện khớp main. | Có thể báo cáo phương pháp và kết quả EDA với phiên bản dataset cụ thể. [Nhánh flood][flood-branch] · [README flood](../didung-flood-ml/README.md) |
| Nhánh nâng Next.js cục bộ | `fix/next-16.5.0-security` ở `7b24464`, đổi 16.4.2 lên 16.5.0 trên lịch sử riêng có hai commit saved-area. Kiểm tra refs remote chưa thấy nhánh này. | Phiên bản 16.4.2 vẫn là phiên bản khai báo của main và ứng viên PA4; chưa xác minh việc phát hành bản nâng. [Manifest main](../package.json) |
| Vercel công khai | GET khách ngày 08/12 trả `/` 200, `/login` 200, `/auth` 404, `/app` 404, `/api/me` 401, `/api/locations` 200. | Hành vi deploy khác source main. HTTP status khách chỉ chứng minh các request đã kiểm và chưa xác định SHA deploy hoặc trạng thái OAuth/cron. [Vercel][deploy] · [Hồ sơ browser PA3](design/pa3/browser-evidence.md) · [QA login](test/login/login-test-report.md) |
| Báo cáo PA | PA0–PA3 có PDF tracked. Bản `pa/PA4/10-PA4.pdf` đang có local, chưa tracked. `pa/PA5/` chỉ có `.gitkeep` trong checkout này. | Tồn tại file, merge, review, biên nhận Moodle và kết quả kiểm thử là các bằng chứng khác nhau. [Thư mục PA](../pa/) · [PA4 editable][pa4-editable] |

**Cách xử lý nguồn lệch nhau.** Dùng bản PA và quyết định đã ghi để giải thích kỳ vọng. Dùng commit/file để xác nhận code. Dùng run, log, ảnh hoặc phép đo của đúng môi trường để xác nhận hành vi. README và context tháng 10 giữ dấu vết lịch sử, ví dụ sơ đồ còn ghi frontend chưa xây, production chưa deploy và cron dùng placeholder, trong khi source hiện có frontend, migration đã chứa domain thật và Vercel phản hồi ở các route công khai. RLS và vận hành cron thực cần bằng chứng riêng. [README](../README.md) · [Context 24/10](../CONTEXT.md) · [Migration production](../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql)

## 2. Tiến trình PA0–PA5 và quản lý nhóm

### 2.1 Sản phẩm bàn giao và cổng duyệt

| Pha | Nội dung và bằng chứng | Khi nào qua cổng |
| --- | --- | --- |
| **PA0 · Project Idea & Team Contract** | Pitch, vấn đề, nhóm người dùng, sản phẩm tương tự, công nghệ sơ bộ, tính khả thi, quy ước làm việc, AI usage. Phạm vi ban đầu gồm dự báo mưa và cảnh báo triều/ngập cấp khu vực/hotspot. [PA0 §2–4][pa0] | Ý tưởng và cách phối hợp được làm rõ. Template ghi đây là điều kiện bắt đầu PA1. |
| **PA1 · Project Proposal & Plan** | Vision và stakeholders, MoSCoW, Scope A, phương án, WBS, effort, Gantt, chi phí, rủi ro, công cụ, AI log. Chuyển trọng tâm khả thi sang PM2.5, ngập ra khỏi MVP. [PA1 §2–6][pa1] · [PR #2][pr2] · [PR #3][pr3] | Tài liệu nguồn/PDF, owner, kế hoạch, rủi ro và QA evidence đã review theo tiêu chí pha. |
| **PA2 · SRS** | Problem, stakeholders, FR/NFR/BR, acceptance criteria, use case diagram/spec, Figma, RTM, requirement review và AI log. [PA2 §2–11][pa2] · [Evidence Index PA2](management/evidence/pa2-evidence-index.md) | Kỳ vọng có thể kiểm thử, nguồn dữ liệu và scope được ghi nhận, quyết định còn mở được theo dõi, có bằng chứng review. |
| **PA3 · Software Design** | ASR, C4, deployment, ADR, domain/class/sequence/state, dữ liệu, UI/accessibility, RTM cập nhật và thay đổi kể từ PA2. [PA3 §2–9][pa3] · [PR #16][pr16] | Thiết kế Must truy được về yêu cầu, các lỗi review được xử lý hoặc có trạng thái theo dõi. |
| **PA4 · Test Plan & Test Cases** | Phạm vi/levels/types, môi trường, fixture, entry/exit, risk, defect process, EP/BVA/decision tables, catalog, đặc tả và RTM. [PA4 §2–6][pa4] · [Handoff][qa-handoff] | Reviewer xác nhận version, kiểm tra bao phủ thiết kế và cách thực thi, ghi blocker đúng bản. |
| **PA5 · Implementation, Test, Deployment** | Tích hợp Must, kiểm thử theo TC đã lập, đối chiếu expected/actual, retest và regression, log CI, deploy, UAT, giới hạn, demo và bằng chứng. [Epic DID-24][did24] · [PA4 → PA5][qa-handoff] | Gắn kết quả với bản build triển khai. Hồ sơ cần phân biệt xử lý lỗi, kiểm thử lại, điều kiện nghiệm thu và công việc còn mở. |
| **Final demo** | Luồng demo, người trình bày, bản trình chiếu, minh chứng và phương án dự phòng. [PA1 §4.1/4.4][pa1] | Diễn tập trên baseline đã biết. Trình bày kết quả quan sát được và những giới hạn ảnh hưởng câu trả lời. |

**Mô hình quy trình.** PA1 §4.1 mô tả phase gates với lặp có kiểm soát. Nhóm có thể làm prototype, spike dữ liệu, draft test và triển khai sớm khi interface đã được review. Thay đổi sau khi khóa baseline đi qua change control. Agile là tập giá trị/nguyên tắc về giao phần mềm, phản hồi và thích nghi. Scrum là framework có các accountabilities, events, artifacts và commitments cụ thể. Jira, họp tuần và việc lặp trong pha cho thấy cách quản lý công việc của nhóm, chưa đủ bằng chứng để gọi là Scrum đầy đủ. Trong PA4, V-Model dùng để đối chiếu từng mức kiểm thử với hiện vật phát triển, có thể lập test kế hoạch từ lúc viết SRS và thiết kế. [PA1 §4.1][pa1] · [PA4 §2.2][pa4] · [Agile Manifesto][agile] · [Scrum Guide][scrum] · [SWEBOK][swebok] · [ISTQB CTFL][istqb]

### 2.2 Phân vai, công sức và kế hoạch

| Thành viên | Vai trò chính | Ví dụ việc truy được |
| --- | --- | --- |
| Trương Lê Trung Hiếu | PM, điều phối và review | Proposed Solution PA1, kiến trúc/tích hợp PA3, review backend PR #8. |
| Trần Minh Tiến | BA | Vision & Scope, FR/BR, stakeholder, RTM nghiệp vụ và tập hợp khai báo AI. |
| Nguyễn Thành Đạt | Designer | WBS, estimation, Gantt/chi phí PA1, UI/Figma và evidence, QA UI PA4, audit/EDA ngập. |
| Võ Đình Cao Minh Hào | Tester | Risk Register và Tools PA1, acceptance scenarios, kiểm thử, review báo cáo, ca/thiết kế PA4. |

Đây là vai trò và các ví dụ có dấu vết, còn owner từng task và phần đóng góp thực tế cần xem bảng theo từng PA, issue và commit. Vai trò Developer chính và backup còn để TBD trong baseline PA1. PA2 ghi 25% mỗi người trong revision được báo cáo, evidence độc lập và đóng góp theo từng đầu việc vẫn cần đối chiếu. Không suy phần trăm của PA1/PA2 sang PA4. [PA1 §1/4.5][pa1] · [PA2 §1/10/11][pa2] · [Evidence Index PA2](management/evidence/pa2-evidence-index.md) · [PA4 §1/6][pa4]

- **WBS** là phân rã theo deliverable đến work package có owner và tiêu chí bàn giao. PA1 có 13 lá mang effort, cộng **260 person-hours**. Effort đo tổng giờ công. Duration theo dependency và capacity. Không cộng thêm giờ của hàng cha. Phân bổ W4–W11 lần lượt **22/28/32/32/44/44/46/12 giờ công**, tổng capacity kế hoạch **196–304 giờ**. W6–W7 sát 32 giờ/tuần. W10 dùng 46/48 giờ. [PA1 §4.2–4.4][pa1]
- **Ước lượng và chi phí.** Ba điểm optimistic, most likely, pessimistic giúp bộc lộ bất định. PA1 dùng most likely để lập baseline, không dùng trung bình PERT. Nếu được hỏi PERT, công thức kỳ vọng thông dụng là `(O + 4M + P) / 6`. 260 × 120.000 VND = **31.200.000 VND** tiền công quy đổi. Dự phòng 15% là **4.680.000 VND**, tổng kế hoạch **35.880.000 VND**. Đây là chi phí ước lượng của đồ án. [PA1 §4.3/4.6][pa1]
- **Gantt và critical path.** Gantt trình bày thời lượng, mốc, thứ tự và song song. PA1 có **A → B → C → F → I → J = 8 tuần**. I là release gate cuối W10, thời lượng 0. D/E có 1 tuần float, H có 3 tuần. Khi dependency hoặc nguồn lực đổi, tính lại lịch. [PA1 §4.4][pa1]
- **Risk, issue và corrective action.** Risk là điều có thể xảy ra, cần xác suất/tác động, owner, trigger, mitigation và contingency. Issue là sự việc đã xảy ra, cần người xử lý, hạn và evidence đóng. Ví dụ nguồn triều/ngập thiếu là rủi ro với scope, PA3 trễ mốc W7 là issue quan sát được. Mitigation giảm khả năng/tác động, contingency là phương án nếu risk xảy ra. [PA1 §5][pa1] · [Báo cáo W7](management/weekly/W7-status.docx) · [SWEBOK Management][swebok]

### 2.3 Nhịp làm việc và bằng chứng theo tuần

**Team Contract PA0.** PA0 §3 ghi Discord làm kênh chính, kỳ vọng phản hồi trong 24 giờ ngày thường và 12 giờ cuối tuần, vắng họp phải báo trước, giao nội bộ sớm 24 giờ để review. Mỗi section tài liệu và code PR có ít nhất một reviewer khác theo quy ước. Task có mô tả, owner, hạn, trạng thái và link bàn giao. Khi dự kiến trễ, báo sớm và đưa phương án bù. Họp nội bộ ban đầu ghi thứ Năm/Chủ nhật 20:00, lịch điều chỉnh sau đó là thứ Ba. PA0 giao báo cáo tuần BA/PM theo bảng trách nhiệm ban đầu, các báo cáo sau ghi người viết/reviewer thực tế theo từng kỳ. [PA0 §3.2–3.5][pa0] · [README §6](../README.md)

**Ra quyết định và xử lý xung đột.** Ưu tiên đồng thuận. Nếu cần biểu quyết, tối thiểu ba trong bốn người tham gia, trưởng nhóm quyết khi hòa. Quyết định lớn về scope, kiến trúc, deadline hoặc deliverable cần được ghi nhận. Với việc trễ hoặc thiếu bàn giao, trao đổi trực tiếp và chốt phương án/hạn mới, sau đó đưa ra họp nhóm nếu lặp hoặc còn vướng. PM có thể báo TA kèm bằng chứng khi ảnh hưởng lớn hoặc nhóm chưa xử lý được. PA0 cũng yêu cầu hiểu, xác minh, chỉnh sửa kết quả AI và ghi nhật ký theo chính sách môn học. [PA0 §3.6–3.8][pa0]

Luồng nhóm dùng **Jira issue → owner/hạn/DoD → tài liệu hoặc branch → review chéo → sửa/ghi phản hồi → bàn giao → báo cáo tuần/biên nhận nếu có**. Discord dùng họp, lịch nhóm chuyển sang thứ Ba, giờ từng buổi cần theo minutes. README ghi mục tiêu gửi weekly report Chủ nhật 23:59 ICT, có kỳ có hạn nội bộ riêng. PA1 đặt mục tiêu bàn giao nội bộ ít nhất 24 giờ trước hạn đã xác minh. WBS trả lời “gói công việc nào”, Jira trả lời “ai làm và trạng thái”, Git cho lịch sử thay đổi, evidence index nối bằng chứng với người review. [README §5–6](../README.md) · [PA1 §4.1][pa1] · [Minutes 03/11](management/meetings/2026-11-03-tuesday-pa2.md)

| Kỳ | Hiện trạng tại cutoff hoặc điểm cần nhớ |
| --- | --- |
| **W2 · 05–11/10** | Green theo đánh giá định tính. Chốt ý tưởng, team contract, PA0 và vai trò, có họp tối 10/10. Ngày hoàn tất từng việc chưa đủ bằng chứng. [W2](management/weekly/W2-status.docx) · [PR #1][pr1] |
| **W3 · 12–18/10** | Amber. 5 Jira issues Done tới cutoff. PA1 và W3 report còn việc phải hoàn tất/xác minh. Hạn W3 được đổi sang 21/10 22:00 ICT, sau kỳ báo cáo. [W3](management/weekly/W3-status.docx) · [PR #4][pr4] |
| **W4 · 19–25/10** | Amber. PA2 epic To Do; DID-40–58 được tạo 27/10 ở W5. Có hoạt động feasibility và backend sớm, W4 ghi 0 closure PA2 SRS đã xác minh. [W4](management/weekly/W4-status.docx) · [PR #8][pr8] |
| **W5 · 26/10–01/11** | Amber, tài liệu yêu cầu/prototype đang ráp. Clarification PA2 ngày 05/11 là cập nhật sau kỳ. PR #13 đóng không merge; file báo cáo có trong checkout. [W5](management/weekly/W5-status.docx) · [PR #13][pr13] |
| **W6 · 02–08/11** | Amber. Báo cáo ghi 21 Jira issues chuyển Done, 54/61 tổng số; PR #11, #12, #14 merge. PA3 chưa được phân rã ở cutoff, Q-01–07 còn mở trong hồ sơ lúc đó. Họp đủ bốn người 03/11, 09:00–10:00 Discord. Báo cáo ghi ngày viết thật 17/11 vì trễ và lúc đó chưa có task W6. [W6](management/weekly/W6-status.docx) · [Minutes](management/meetings/2026-11-03-tuesday-pa2.md) |
| **W7 · 09–15/11** | Red. 25 task PA3 được tạo ngày 11/11, tại cutoff có 0 Done, 3 In Review, 2 In Progress, 20 To Do. Báo cáo ghi 4/23 mục PA3 có nội dung và 0 commit/PR/CI trong kỳ. Việc sau 15/11 nằm ở mục update. Báo cáo ghi đủ bốn người có mặt và chưa có ngày/kênh họp. [W7](management/weekly/W7-status.docx) · [PR #15][pr15] |
| **Sau W7** | DID-87 được tạo cho W8, khắc phục thiếu ticket weekly theo kỳ. PR #15 hợp nhất W6/W7 ngày 18/11. PR #16 merge PA3 ngày 22/11. Chưa thấy file weekly W8 trở đi trong thư mục weekly khảo sát. [DID-87][did87] · [PR #15][pr15] · [PR #16][pr16] |

**Bằng chứng review.** PR #2 và #8 có GitHub review `APPROVED` gửi lần lượt bởi `tien140406` và `Hiulaptop`. PR #15/#16 có trạng thái merge và danh sách GitHub review submissions rỗng ở lượt kiểm. W6/W7 ghi Hào review trong hồ sơ báo cáo. Nếu nói về phê duyệt, nêu bằng chứng nằm ở kênh nào, cho revision nào, đối tượng nào. Việc Done trên Jira, nhận xét ủng hộ, merge và biên nhận Moodle phải có dấu vết tương ứng. [PR #2][pr2] · [PR #8][pr8] · [PR #15][pr15] · [PR #16][pr16] · [Evidence Index PA1](management/evidence/pa1-evidence-index.md)

## 3. Các quy định phải nhớ

| Quy tắc dự án | Áp dụng thực tế |
| --- | --- |
| **1 · Xác minh kiến thức kỹ thuật** | Trước khi viết code/cấu hình dùng thư viện, framework hoặc dịch vụ, tra nguồn chính thức như docs, changelog/release, repo chính thức hoặc registry. Ghi nguồn trong báo cáo, đánh dấu phần chưa xác nhận. Khi cài version dùng `npm view <pkg> version`. |
| **2 · Stack, môi trường và secret** | Node 22 và npm. App dùng Supabase Cloud, Vercel là host web. Đọc `.env.example`, không commit secret. Đổi/thêm dependency phải cập nhật bảng stack của AGENTS trong cùng commit. |
| **3 · MVVM** | Model là domain/data access, Supabase clients, API routes và các job. View là page/component trình bày. ViewModel là Zustand và custom hook phối hợp state, gọi API nội bộ và chuẩn bị dữ liệu. View không gọi Supabase trực tiếp hay fetch nguồn ngoài. |
| **4 · Spec trước thay đổi lớn** | Schema, RLS, cron, kiến trúc, auth, nguồn tích hợp hoặc stack cần spec dưới `docs/specs/<yyyy-mm-dd>-<slug>.md` và xác nhận rõ rồi triển khai. Spec có bối cảnh, mục tiêu, trong/ngoài phạm vi, thiết kế, tác động, rủi ro, câu hỏi mở. Schema cần DDL, quan hệ, RLS, migration và rollback. Thay đổi thiết kế đã duyệt cần cập nhật spec và duyệt lại. |
| **5 · UI vẽ trước** | Wireframe/mockup/HTML preview theo `design.md`, được người dùng xác nhận trước khi sửa UI. Bố cục, màu, khoảng cách, trạng thái khi triển khai phải khớp bản được duyệt. |
| **6 · Conventional Commits** | `<type>(<scope>): <mô tả ngắn, thể mệnh lệnh>`. Một thay đổi logic mỗi commit. Các type của repo gồm feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert. Repo cấm `--no-verify` và force-push nhánh chung. |
| **7 · Quy trình thêm test** | Chỉ thêm test khi người dùng yêu cầu hoặc duyệt đề xuất. Đề xuất gồm phạm vi, test case, dữ liệu, expected và công cụ. Thiết kế bộ kịch bản tổng thể, tránh file test lẻ theo mỗi tính năng. Kiểm tra thường sau code là `npx tsc --noEmit`, `npm run lint`, `npm run build`. |

Nguồn quy tắc là [AGENTS.md §1–7](../AGENTS.md), [Conventional Commits 1.0.0][conventional], [design.md](../design.md) và [env mẫu](../.env.example). Báo cáo này chỉ tổng hợp công việc. Việc ghi lại một đề xuất hay một preview không tạo approval mới.

**Thiết kế UI.** Soft UI/Neumorphism dùng nền cream `#FCECD8`, chữ brown `#6E3511`, primary olive `#597928`, hover/focus forest `#486C2F`, sage `#91AC67`, butter `#F1E5A1`, orange `#EF6905`, crimson `#8B2626`. Hai bóng sáng/tối tạo trạng thái nổi hoặc lõm, bo góc lớn, depth tối đa hai mức, focus ring, tôn trọng reduced motion. Trạng thái có nhãn/icon bên cạnh màu. Instruction frontend giữ landing minh họa phục vụ kể chuyện, còn bản đồ và dữ liệu thật nằm trong app sau login. Geolocation phụ thuộc backend có ánh xạ vùng. [Design system](../design.md) · [Hướng frontend](../instruction.md) · [Preview 27/10](previews/2026-10-27-frontend-preview.html) · [Spec 27/10](specs/2026-10-27-frontend-experience.md)

**Khai báo AI.** Ghi ai dùng, công cụ hoặc phiên, mục tiêu, tác vụ AI hỗ trợ, nguồn đã đối chiếu, phần con người sửa, kiểm thử thực tế và phần còn chờ review. Nhật ký AI chứng minh quy trình hỗ trợ. Approval cần xác nhận của người được giao. Phân biệt bản nháp AI, đóng góp thực của thành viên, owner Jira, tác giả commit và người nộp. [AI log W2](ai-usage/week2/ntdat-logs.md) · [AI log W3](ai-usage/week3/team-logs.md) · [AI log W4–W5](<ai-usage/week4 - week5/team_ai_logs.md>) · [PA4 §6][pa4]

## 4. Yêu cầu, truy vết và kiểm soát thay đổi

### 4.1 Từ vấn đề đến yêu cầu có thể kiểm thử

**Stakeholder** có lợi ích hoặc ảnh hưởng, như người đi học/đi làm, người hoạt động ngoài trời, nhóm nhạy cảm, nhóm vận hành, nhà cung cấp dữ liệu và người đánh giá đồ án. **Actor** là vai trò hoặc hệ thống tương tác qua ranh giới hệ thống trong một use case. Khách xem landing và xác thực. Thành viên xem dữ liệu và chỉnh preference. Provider là hệ thống ngoài. Job tự động xử lý đồng bộ và cảnh báo. TA được mô tả là người đọc bên ngoài ở PA2. Lịch sử PA1 ghi từng có câu hỏi liệu TA cần xác nhận scope, nên phát biểu theo tài liệu cụ thể thay vì suy ra một approval. [PA1 §2.4][pa1] · [PA2 §4/6][pa2] · [Decision Log PA2](management/decisions/pa2-scope-decision.md)

| Khái niệm | Ví dụ DiDung |
| --- | --- |
| **FR** · Hành vi hệ thống cung cấp | FR-09 xem thông báo trong ứng dụng của chính mình và đánh dấu đã đọc. |
| **NFR** · Thuộc tính chất lượng có điều kiện đo | NFR-01 đề xuất P95 ≤ 2 giây với 50 người dùng đồng thời mô phỏng và GET đã cache. |
| **BR** · Quy tắc nghiệp vụ/miền | BR-04 dữ liệu thiếu phải biểu thị thiếu. BR-05 vận hành theo ngưỡng, freshness và giới hạn gửi. |
| **UC** · Mục tiêu và luồng tương tác | UC-07 xem thông báo, gồm precondition, main/alternate/exception flow và postcondition. |
| **AC** · Điều kiện chấp nhận quan sát được | Khi tài khoản A đánh dấu thông báo của mình đã đọc, tải lại vẫn giữ trạng thái. Session B chỉ đọc được dữ liệu của B. |
| **TC** · Kịch bản kiểm thử có thể thực thi | Chuẩn bị QA A/B và fixture thông báo, gọi API hoặc thao tác UI, kiểm response, số chưa đọc và trạng thái sau reload. |
| **RTM** · Bảng truy vết | Nối feature/requirement với UC/AC, màn hình/thiết kế, code, TC và kết quả chạy. Tìm yêu cầu thiếu ca và ca không có nguồn yêu cầu. |

Một yêu cầu tốt rõ ràng, nhất quán, khả thi và kiểm thử được. Ghi điều kiện, dữ liệu, đơn vị, thời điểm và xử lý lỗi. Nếu BA đổi ngưỡng, dùng ID để tìm business rule, flow, screen, test và tài liệu bị ảnh hưởng. **Validation** xem yêu cầu/sản phẩm có giải quyết nhu cầu đúng, ví dụ quan sát người dùng đọc AQI khi thử app. **Verification** kiểm đầu ra có theo đặc tả, ví dụ dùng test để đo cận stale 3 giờ. [PA2 §5–10][pa2] · [SWEBOK Requirements/Testing][swebok] · [ISTQB CTFL][istqb]

### 4.2 Bản đồ FR, UC và màn hình

**Must của baseline PA2/PA3** gồm **11 FR** (`FR-01–10, FR-14`) và **12 UC** (`UC-01–11, UC-15`). PA2 có 11 UC Must đặc tả chi tiết ở §7. UC-15 đã có ở danh sách, PA3 nối qua RTM và SCR-01. Các revision của PA2 khác nhau. Evidence Index ngày 03/11 dựa trên PDF `87c3e40`, bản hiện tại có sửa đổi `20b6e24` ngày 07/11 và 44 trang PDF. [PA2 §5–9][pa2] · [PA3 §2.1/§7][pa3] · [Evidence Index PA2](management/evidence/pa2-evidence-index.md)

| ID | Yêu cầu hoặc tác vụ | Luồng/đích tham chiếu |
| --- | --- | --- |
| FR-01/02 | Thu thập PM2.5/thời tiết và kiểm tra, lưu kèm nguồn/thời điểm. | UC-08 ingest, UC-09 provenance và UC-10 lỗi/thiếu. Job nền. |
| FR-03 | Hiển thị AQI/PM2.5 theo vùng. | UC-01, UC-09/10 · SCR-02. |
| FR-04 | Khám phá bản đồ và lịch sử theo khu vực. | UC-03, UC-09/10 · SCR-04. |
| FR-05 | Dự báo PM2.5 ngắn hạn. | UC-02, UC-09/10 · SCR-03. |
| FR-06 | Đăng ký và xác thực. | UC-04 · SCR-05. |
| FR-07 | Quản lý khu vực đã lưu và ngưỡng cá nhân. | UC-05/06 · SCR-06 và thành phần thiết kế bổ sung. |
| FR-08 | Đánh giá ngưỡng với dữ liệu đủ điều kiện, tạo notice. | UC-11 · job nền. |
| FR-09 | Xem thông báo in-app và đánh dấu đã đọc. | UC-07 · SCR-07. |
| FR-10 | Trình bày lỗi, stale/unavailable và phục hồi theo thiết kế. | UC-01/02/03/10 · state trên dashboard. |
| FR-11 | Hiển thị kết quả đánh giá dự báo. | UC-12 · Should, hoãn sau MVP theo D-10. |
| FR-12 | Gợi ý AQI chung, phi y tế. | UC-13 · Could, có code 9Router, vận hành phụ thuộc gateway. |
| FR-13 | Giám sát nguồn và dự báo cho vận hành. | UC-14 · Should, hoãn sau MVP theo D-10. |
| FR-14 | Landing công khai giới thiệu và dẫn đăng nhập/đăng ký. | UC-15 · SCR-01. |

Nguồn các ID, ưu tiên, AC và màn hình tại [PA2 §5–9][pa2], [PA3 §6–8][pa3] và [screen specs](design/pa3/screen-specifications.md). Ví dụ trace thực hành: **FR-14 → UC-15 → SCR-01 → `src/app/page.tsx` → TC-UI-01 trong báo cáo**. Catalog kỹ thuật dùng họ mã `TC-15-01…04`; đối chiếu theo mục tiêu và expected. [PA4 §4–5][pa4] · [Catalog QA][qa-cases] · [Landing source](../src/app/page.tsx)

**NFR theo đúng ID của SRS.**

| ID | Tên và cách kiểm chứng |
| --- | --- |
| NFR-01 | Performance. GET cache P95 ≤ 2 giây với 50 simulated concurrent users, ghi môi trường, payload và failure rate. |
| NFR-02 | Security. Phủ các ca auth/liên quan quyền đã liệt kê, đối chiếu 401/403 và RLS. |
| NFR-03 | Usability. Mục tiêu đề xuất ≥ 4/5 người đại diện chọn vùng và đọc AQI độc lập trong ≤ 60 giây. |
| NFR-04 | Accessibility. WCAG 2.2 AA ở màn hình/điều khiển cần kiểm, đo tương phản và dùng bàn phím. |
| NFR-05 | Reliability. Lỗi provider có phản hồi stale/unavailable phù hợp trong các ca lỗi viết kịch bản. |
| NFR-06 | Data integrity. Giữ nguồn/timestamp, kiểm kiểu, đơn vị, thời gian và null qua dữ liệu thử. |
| NFR-07 | Responsive. Luồng chính không tràn ngang do layout tại 390 px và 1440 px. |
| NFR-08 | Privacy. Kiểm cách ly hai tài khoản, bảo vệ credentials/token trong evidence. |

Các ID `TC-NFR-01…05` của repo là **mã ca test**, số cuối không đồng nhất với số NFR. Ví dụ `TC-NFR-03` là ca load, nhưng truy về NFR-01. `TC-NFR-05` kiểm cách ly truy về NFR-02/08. [PA2 §5.2][pa2] · [PA4 §5][pa4] · [Handoff][qa-handoff]

### 4.3 Quyết định có thể đem ra vấn đáp

| Quyết định | Vì sao và tác động |
| --- | --- |
| PA0 → PA1 Scope A | PA0 đặt mưa/ngập vào Must, PA1 giữ trọng tâm AQI/PM2.5 và thời tiết bối cảnh. Thiếu bằng chứng về độ phủ, quyền dùng và độ tin cậy khiến ngập tách khỏi nghiệm thu. D-10 ở PA3 ghi hoãn flood/tide, FR-11 và FR-13 sau MVP. |
| D-02 / ADR-004 | Sau khảo sát tháng 10 trong bán kính 25 km, OpenAQ ghi nhận dữ liệu hoạt động quá mỏng để làm nguồn chính. MVP dùng Open-Meteo và nhãn `modeled`. Đây là kết quả khảo sát khi chọn nguồn. |
| D-06 / BR-01 | US AQI gốc, giao diện gộp bốn mức **0–50 / 51–100 / 101–150 / 151+**, giữ số gốc kể cả >500. Sáu mức EPA và bốn nhóm trình bày của DiDung có mục đích khác nhau. |
| D-07 / BR-03 | Quá **3 giờ** là stale. Chế độ PM2.5 mặc định theo thiết kế là **1–6 giờ**. Ghi issue time khi xác minh đúng lượt CAMS, lấy giờ khởi tạo từ metadata và tách khỏi giờ lấy dữ liệu. |
| D-08 / BR-05 | Dữ liệu hợp lệ, còn hạn, giá trị **≥** ngưỡng đang bật, tối đa một notice/ngưỡng/ngày lịch Việt Nam. Thay kỳ vọng per-crossing trong PA2 bằng đánh giá stateless theo lần chạy và dedup ngày. |
| D-09 | Thiết kế đích bổ sung kiểm tra payload/đơn vị, retry/backoff, history **24h/48h/7d**, saved-area CRUD, notification center và retry từng thẻ. Các mục cần kiểm trạng thái riêng theo baseline. |
| D-10 / D-11 | Hoãn tùy chọn đã ghi ở trên. D-11 duyệt phương án sửa token tương phản, kết luận đạt accessibility phụ thuộc kiểm tra thực thi theo PA3 P1–P7. |

PA3 §8 dẫn xác nhận của Hào ngày 22/11 cho D-06–D-08. Lịch sử PA1/PA2 vẫn có câu hỏi scope approval và các đầu mối cần xác nhận. Cách ghi đúng là nêu người, nội dung, ngày, revision và liên kết evidence. Luồng change control đi từ issue/nỗi đau → impact analysis → đề xuất → xác nhận → version mới → RTM/TC/triển khai → review và ghi quyết định. [PA0 §2][pa0] · [PA1 §2.5][pa1] · [PA2 decisions](management/decisions/pa2-scope-decision.md) · [PA3 §8][pa3] · [DID-86](https://ntdat2428.atlassian.net/browse/DID-86?focusedCommentId=10060) · [AirNow của EPA][airnow]

## 5. Thiết kế và chức năng của ứng dụng

### 5.1 Cách đọc PA3

| Hiện vật | Trả lời câu hỏi nào trong vấn đáp |
| --- | --- |
| **C4 System Context** | Ai dùng DiDung và DiDung trao đổi với hệ thống ngoài nào. Open-Meteo, auth/provider, 9Router và Mapbox được giải thích theo ranh giới. |
| **C4 Container** | Các ứng dụng hoặc kho dữ liệu chạy được, vai trò và kết nối công nghệ. App Next.js chạy trên Vercel, Supabase quản lý Auth/PostgreSQL, scheduler kích hoạt job. Trong C4, “container” là đơn vị runtime hoặc kho dữ liệu trong hệ thống. |
| **Component** | Bên trong app/API có nhóm trách nhiệm nào, gồm screens, hooks/store, route handlers và service/data clients. |
| **Deployment** | Bản chạy nằm ở đâu, liên hệ giữa trình duyệt, Vercel, Supabase và external providers. |
| **Domain/class diagram** | Khái niệm và quan hệ tĩnh, ví dụ User có nhiều Threshold, một Threshold thuộc một Location. Tài liệu ánh xạ lớp thiết kế tới type, module/hook, route và bảng trong TypeScript/Postgres. |
| **Sequence** | Thứ tự thông điệp trong một kịch bản, ví dụ đổi vùng → nạp dữ liệu → render. Kiểm participant/operation có mapping về thiết kế hoặc source. |
| **State machine** | Trạng thái và chuyển tiếp qua event/guard. Threshold có bật/tắt thông qua mutation. Job đánh giá đọc ngưỡng và tạo notification. Đánh dấu đã đọc là chuyển trạng thái của notification. |
| **ERD/data spec** | Bảng, PK/FK, cardinality, khóa duy nhất, miền giá trị, index và RLS. Tránh lưu thuộc tính trùng khi có thể tham chiếu khóa, đo nhu cầu truy vấn trước khi bổ sung index. |
| **ADR** | Bối cảnh lựa chọn, phương án, quyết định, lý do và hệ quả. PA3 có ADR-001 Next.js full-stack, 002 Supabase Cloud/Auth, 003 trigger-only cron, 004 Open-Meteo, 005 9Router. |
| **ASR** | Yêu cầu có tác động định hình kiến trúc, ví dụ cách ly dữ liệu hai người dùng, provenance và xử lý nguồn ngoài lỗi. Từ ASR có thể dẫn tới server auth/RLS, timestamp, nhãn nguồn và xử lý lỗi. |

[PA3 §2–6][pa3] · [C4 diagrams][c4] · [OMG UML 2.5.1][uml] · [Class diagram](design/pa3/class-diagram.mmd) · [Sequence alignment](design/pa3/sequence-alignment.md) · [Design patterns](design/pa3/design-patterns.md)

**Pattern có dẫn chứng trong source.** Zustand selectors/subscriptions cho hành vi Observer-style. Module Open-Meteo gom tối đa 50 vị trí/lượt trên main, chuẩn hóa object/list và thời gian UTC theo hướng Adapter-style. Các client browser/server/admin là factory functions với lifecycle và quyền riêng. `useApiResource`, `require-user` và `presentation` chia trách nhiệm; auth guard server gọi Model để chốt quyền, còn hook Mapbox có phần dựng popup. Dùng thuật ngữ theo dấu vết source. Classifier if/else và điều kiện so ngưỡng chưa cung cấp một họ Strategy có thể hoán đổi. [PA3 §4.6][pa3] · [Design patterns](design/pa3/design-patterns.md) · [Open-Meteo client](../src/lib/open-meteo.ts)

### 5.2 Stack, MVVM và đường đi dữ liệu

| Lớp/kỹ thuật | Hiện thực trên main |
| --- | --- |
| **Runtime và UI** | Next.js 16.4.2 App Router/Turbopack, React 19.1.0, TypeScript ^5, Tailwind CSS v4, shadcn/ui new-york, Radix, cva, lucide-react. ESLint flat config. Yêu cầu Node 22, manifest `^22.13.0`. |
| **View** | `src/app/**/page.tsx`, thành phần public, `DashboardExperience`, `src/components/`. Render layout và state hoặc trả redirect qua quyền server. |
| **ViewModel** | `src/hooks/` và `src/stores/`. Zustand giữ khu vực/UI/auth state. `useSelectedLocation`, `useAirTrend`, `useWeather`, `useThresholds`, `useMapSnapshot` và `useApiResource` phối hợp lựa chọn, dữ liệu, loading/error và mutation. Frontend HTTP qua client nội bộ. |
| **Model** | `src/lib/` gồm Supabase, Open-Meteo, 9Router, domain và presentation helpers dùng chung. `src/app/api/` là REST handlers, rules/data access và job điều phối. Có hàm thuần chuẩn bị nhãn/đồ thị cho ViewModel, tách khỏi component. |
| **Trình diễn và map** | GSAP/`@gsap/react`, Lenis, OGL phục vụ trải nghiệm/hiệu ứng. Mapbox GL JS hiển thị marker nếu có token phù hợp và WebGL. |
| **Persistence và scheduler** | Supabase Cloud/Postgres + Supabase Auth, `@supabase/supabase-js`, `@supabase/ssr`. `pg_cron` lên lịch, `pg_net` gửi HTTP. 9Router gọi ở server. Các version/caret ranges theo manifest và lockfile. |

[Manifest](../package.json) · [Lockfile](../package-lock.json) · [MVVM trong AGENTS](../AGENTS.md) · [ViewModel môi trường](../src/hooks/use-environment.ts) · [ViewModel tài khoản](../src/hooks/use-account.ts) · [API client](../src/lib/api/client.ts) · [Next.js Proxy][next-proxy]

```text
Luồng đọc sau đăng nhập
View → hook/Zustand → API nội bộ Next.js → Supabase → DTO/presentation → View

Luồng ghi dữ liệu nền
pg_cron → pg_net → POST có x-cron-secret → handler server
  :00 /api/sync/weather           → Open-Meteo Weather → weather_data
  :05 /api/sync/air-quality-model → Open-Meteo Air Quality → air_quality_model
  :10 /api/jobs/evaluate-alerts   → threshold + AQI đủ điều kiện → notifications
  :20 /api/sync/advisories       → bối cảnh AQI/thời tiết → 9Router → advisories
  Các handler ghi data_sync_log để theo dõi kết quả.
```

Các mốc :00/:05/:10/:20 là phút trong giờ theo migration cấu hình production. Cron chỉ kích hoạt HTTP; business logic vẫn ở handler. Có lịch và domain là bằng chứng cấu hình. Bằng chứng thực thi cần lịch sử cron, HTTP job status và kết quả persisted. [Migration cron](../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql) · [Spec backend](specs/2026-10-22-backend-schema.md) · [Handoff][qa-handoff]

### 5.3 Màn hình và hành vi trên main

| Chức năng | Có trong source main | Giới hạn hoặc thay đổi theo baseline |
| --- | --- | --- |
| Landing `/` và trải nghiệm story | Landing public, hero/feature/source và storytelling. Các panel có dữ liệu minh họa thay đổi khi demo, nhãn minh họa rõ. Reduced motion làm số và animation ổn định theo thiết kế. Có route giới thiệu/alias. | Landing mô tả sản phẩm. Giao diện số liệu thật nằm ở `/app`. [Landing](../src/app/page.tsx) · [Hook demo](../src/hooks/use-landing-demo.ts) · [Spec trải nghiệm](specs/2026-10-27-frontend-experience.md) |
| Đăng nhập và đăng ký | `/auth` email/password và Google OAuth, `/login` là redirect tương thích trên main, `/auth/callback` đổi code lấy session và xử lý return path. `src/proxy.ts` refresh session. | Runtime phụ thuộc Supabase, email confirmation, OAuth callback và cấu hình provider. Deploy quan sát ở §1 có `/login` riêng và 404 `/auth`. [Auth](../src/app/auth/page.tsx) · [Callback](../src/app/auth/callback/route.ts) · [Proxy](../src/proxy.ts) |
| Role | Khách cần đăng nhập để vào `/app`. `user` mặc định vào `/app`; admin mặc định vào `/admin` và vẫn vào `/app`. `/admin` kiểm tra server, user thường tới `/forbidden`. | Điều kiện cấp admin là `app_metadata.app_role === "admin"`. Admin shell chưa có hệ thống monitoring hay nghiệp vụ quản trị. Role admin UI không phải Supabase secret client dùng cho cron. [Authorization](../src/lib/auth/authorization.ts) · [Spec role](specs/2026-11-02-role-based-site-separation.md) |
| Chọn khu vực và AQI hiện hành | Chọn từ danh sách địa điểm seed **168 phường/xã/đặc khu theo địa giới mới**. Thẻ AQI có US AQI, PM2.5, nhãn/nguồn, thời điểm và trạng thái stale/thiếu/lỗi. | Chọn vùng trong session/store khác với lưu vùng tài khoản. Chưa có geolocation thiết bị/ánh xạ tự động. Các vùng gần nhau có thể cùng giá trị CAMS. [Seed](../supabase/migrations/20261022170757_seed_locations_hcmc.sql) · [Current](../src/app/api/air-quality/current/route.ts) |
| Thời tiết và lời gợi ý | API thời tiết có mưa, xác suất mưa, ẩm, gió, hướng gió, UV, thời lượng nắng; thẻ hiển thị các trường qua ViewModel. Lời gợi ý phi y tế sinh ở job 9Router, rồi đọc qua advisory API. | Phụ thuộc dữ liệu đã đồng bộ. Khóa LLM nằm server, không chuyển vào client. Handoff ghi key/gateway từ xa trả 401 cho advisory ở một lượt 06/12. [Weather](../src/app/api/weather/current/route.ts) · [Advisories sync](../src/app/api/sync/advisories/route.ts) · [9Router](../src/lib/ninerouter.ts) · [Handoff][qa-handoff] |
| Bản đồ | Một endpoint snapshot thay 168 request current. Chọn marker hoặc qua danh sách, fallback khi thiếu token, không tải được nền hoặc trình duyệt không khởi tạo được Mapbox. | Marker đại diện khu vực lưới và có số liệu dựa trên mô hình. Mapbox thật cần token; ca style mô phỏng không xác nhận tile production. [Map API](../src/app/api/map/snapshot/route.ts) · [Map hook](../src/hooks/use-map-canvas.ts) |
| Lịch sử và dự báo | Lịch sử mặc định 24 giờ. Handler forecast đọc mốc tương lai, mặc định 24 giờ, trần code là 72 giờ. API có PM2.5, US/EU AQI nhưng biểu đồ main vẽ US AQI. | UI main mới đủ một phần UC-02 so với D-07. Ứng viên thêm lựa chọn AQI/PM2.5 và issue time, nhưng source vẫn khởi tạo `metric = "aqi"` và gọi forecast không truyền `hours`. Range 48h/7d chưa có UI như D-09. [Main ViewModel](../src/hooks/use-environment.ts) · [Forecast main](../src/app/api/air-quality/forecast/route.ts) · [ViewModel ứng viên][qa-env] |
| Tài khoản và ngưỡng | Profile read/update qua `/api/me`. Dashboard có thêm/sửa ngưỡng AQI hoặc PM2.5, bật/tắt và xóa. Tài khoản thường xem được khu vực riêng. | Schema đã có `user_locations`, saved-area CRUD đầy đủ của UC-05 nằm trên ứng viên với `/api/me/locations` và UI. Ứng viên còn sửa cận input `0 < value <= 3000`. [Account hook](../src/hooks/use-account.ts) · [Thresholds API](../src/app/api/me/thresholds/route.ts) · [Saved-area code][qa-saved] |
| Thông báo | API list/unread và PATCH đánh dấu đã đọc có trên main. Job tạo thông báo theo ngưỡng. Route `/notifications` trên main redirect tới khu ngưỡng. | Ứng viên có card và deep link `/app#app-notifications`, bổ sung điều kiện ngày lịch Việt Nam. Cần xác thực cron và deploy của bản tích hợp. [Entry main](../src/app/notifications/page.tsx) · [Notifications API](../src/app/api/me/notifications/route.ts) · [Ứng viên][qa-branch] |

Các trang `/air-quality`, `/weather`, `/forecast`, `/map`, `/profile` thuộc hệ điều hướng app, còn các mục `/features`, `/data-sources`, `/story`, `/demo` phục vụ giới thiệu hoặc tương thích. Nếu cần trình diễn một luồng cụ thể, xác định page chính và redirect từ source của đúng SHA. [Cây route main][main-routes] · [Screen flow](design/pa3/screen-flow.mmd) · [Figma evidence](design/pa3/figma-evidence.md)

### 5.4 Dữ liệu, thời gian, quyền và tính nhất quán

- **PM2.5 và AQI.** PM2.5 là nồng độ hạt mịn `µg/m³`. AQI là chỉ số truyền thông chất lượng không khí. DiDung hiển thị US AQI do provider trả về, giữ PM2.5 với đơn vị riêng. Kho CAMS Global có ô lưới xấp xỉ 45 km theo tài liệu dùng lúc thiết kế. Seed 168 vị trí cải thiện cách chọn vùng, còn độ phân giải của mô hình vẫn do provider quyết định. [Backend spec §3][backend] · [Open-Meteo Air Quality][open-aq] · [AirNow][airnow]
- **Ba thời điểm.** `valid_at` hoặc `target_time` là mốc giá trị áp dụng, `fetched_at` là lúc DiDung tải, còn `issue_time` hoặc `forecasts.generated_at` của ứng viên là giờ khởi tạo CAMS đã xác minh. Main forecast đọc trực tiếp các giờ tương lai từ `air_quality_model`. Ứng viên pin `domains=cams_global`, đọc metadata trước/sau để đối chiếu cùng run, lưu provenance và dùng `issue_time: null` khi chỉ còn chuỗi fallback. [Forecast main](../src/app/api/air-quality/forecast/route.ts) · [Forecast ứng viên][qa-forecast] · [Handoff][qa-handoff]
- **Thiếu, cũ và lỗi.** Trình bày null riêng, so thời điểm hiệu lực với mốc 3 giờ, định dạng sang Asia/Ho_Chi_Minh và giữ nguồn. `airPresentation()` bảo vệ null trước khi phân loại, vì hàm `aqiToLevel(null)` ở Model trả mặc định moderate. Đây là lý do cần kiểm edge case cả khi helper và DTO độc lập. [AQI helper](../src/lib/air-quality.ts) · [Presentation](../src/lib/api/presentation.ts)
- **DB theo migration.** Đếm **11 bảng** trong SQL hiện tại: `provinces`, `locations`, `air_quality_model`, `weather_data`, `forecasts`, `data_sync_log`, `advisories`, `profiles`, `user_locations`, `alert_thresholds`, `notifications`. README có dòng đếm lịch sử khác. `profiles` auto-create qua trigger sau signup; dữ liệu preference gắn user + location; duy nhất `user_locations(user_id, location_id)`; các time series có khóa theo vùng/thời gian; `notifications.dedup_key` unique. [SQL data](../supabase/migrations/20261022160542_create_environment_data_tables.sql) · [SQL user](../supabase/migrations/20261022160549_create_user_domain_tables.sql) · [Trigger profile](../supabase/migrations/20261023133705_create_handle_new_user_trigger.sql) · [ADR/data design][pa3]
- **Idempotency của job.** Cùng dữ liệu nguồn và khóa duy nhất thì upsert tránh thêm bản ghi trùng. Job alert lấy reading mới nhất hợp lệ trong cửa sổ, chọn đúng metric và tạo khóa `<threshold_id>:<ngày>`. Main lấy ngày qua UTC. Ứng viên dùng ngày lịch Việt Nam, đúng với D-08; 17:00 UTC là 00:00 Việt Nam ngày kế. Bật/tắt ngưỡng thay đổi cấu hình riêng của người dùng. [Job main](../src/app/api/jobs/evaluate-alerts/route.ts) · [Sửa ngày alert][qa-alert] · [Sổ lỗi][qa-defects]
- **AuthN, AuthZ và RLS.** AuthN xác thực session, AuthZ quyết định quyền theo role/owner, RLS áp điều kiện ở DB. Các handler yêu cầu user trước khi đọc dữ liệu môi trường hoặc `/api/me`; kiểm quyền làm việc với bản ghi riêng dùng user-scoped Supabase client và policies theo `auth.uid()`. Một số bảng môi trường có chính sách public-read riêng ở Supabase. Server admin client dành cho job, tách khỏi request thông thường. Kiểm A/B bằng hai session người dùng mới đo được isolation thực. [Server auth](../src/lib/api/require-user.ts) · [RLS SQL](../supabase/migrations/20261022160555_enable_rls_and_policies.sql) · [Supabase SSR][supabase-ssr] · [Supabase RLS][supabase-rls]
- **Biến môi trường.** Chỉ ghi tên biến khi trình bày. `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `NEXT_PUBLIC_MAPBOX_TOKEN` phục vụ client/browser. `SUPABASE_SECRET_KEY`, `CRON_SECRET` và `NINEROUTER_API_KEY` chỉ dùng server; cron secret khớp giá trị Vault. Gateway có `NINEROUTER_BASE_URL` và `NINEROUTER_MODEL`, hiện manifest env mẫu là `ag/gemini-3.8-flash-low`. [Env mẫu](../.env.example) · [Admin client](../src/lib/supabase/admin.ts)

## 6. PA4, kết quả QA và bàn giao PA5

### 6.1 Thiết kế kiểm thử và cách báo cáo

| Mức kiểm thử | Đối chiếu và ví dụ |
| --- | --- |
| **Unit/component** | Kiểm quy tắc hoặc module riêng, ví dụ phân nhóm AQI, lớp trình bày số/trạng thái null, cận freshness. |
| **Integration/API** | Kiểm hợp đồng và phối hợp giữa handler, fixture/DB và provider, ví dụ sync từ chối sai đơn vị, retry sau 429, danh sách thông báo gắn đúng user. |
| **System/E2E** | Kiểm phần mềm qua luồng đầy đủ trên bản build, ví dụ login → chọn vùng → lỗi HTTP thẻ AQI → retry → dữ liệu quay lại. Chromium smoke qua fixture bao phủ các đường chính. |
| **Acceptance/UAT** | Kiểm nhu cầu thật và tiêu chí nghiệm thu với người dùng/đại diện. Ví dụ 5 người đại diện tự chọn vùng và đọc AQI, ghi thời gian, số đạt và điều kiện thử. |

Test level là phạm vi đối tượng thử, test type là mục tiêu như chức năng, bảo mật, độ tin cậy, usability, accessibility hoặc hiệu năng. **Static review** rà đặc tả/diagram/source. **Dynamic test** chạy hệ thống. **Confirmation/retest** chạy lại lỗi đã sửa, **regression** kiểm luồng lân cận vẫn hoạt động. Fixture giúp tái lập và chủ động tạo lỗi, còn Cloud thật kiểm cấu hình/tích hợp ngoài process. Đo local→Cloud không tự suy sang capacity production. [PA4 §2–3][pa4] · [ISTQB CTFL][istqb]

| Kỹ thuật | Ví dụ trả lời có input và kỳ vọng |
| --- | --- |
| **Equivalence partitioning (EP)** | Nhóm input có cùng xử lý như reading hợp lệ, thiếu giá trị, timestamp không hợp lệ, sai đơn vị. Lấy đại diện cho mỗi nhóm và giữ ưu tiên theo rủi ro. |
| **Boundary value analysis (BVA)** | 50/51, 100/101, 150/151 đổi nhóm AQI; đúng 3 giờ vẫn còn hạn, vượt 3 giờ là cũ. D-07 có điểm +1h, +6h và kiểm giờ ngoài khoảng mặc định. Cận threshold fix có `0`, số dương nhỏ nhất theo metric, `3000` và trên `3000`. |
| **Decision table** | Nếu rule bật, reading hợp lệ/còn hạn, value ≥ ngưỡng và chưa gửi cùng ngày VN → tạo notice. Tắt rule, data stale, nhỏ hơn ngưỡng hoặc đã gửi → bỏ qua. Thử riêng equality và mốc 16:59:59/17:00:00 UTC. |
| **State transition** | Thẻ AQI `ready → unavailable → ready` khi request lỗi và retry thành công. Notice `unread → read` vẫn giữ sau reload. |
| **Use-case/scenario** | UC-05 xem, thêm, sửa, xóa khu vực. Kèm bài kiểm persistence, dữ liệu lỗi và quyền giữa hai tài khoản. |
| **Accessibility audit** | Đo AA 4,5:1 cho chữ thường, 3:1 cho chữ lớn và chỉ báo phi văn bản cần thiết, kiểm keyboard/focus, không dùng màu làm kênh duy nhất, kiểm responsive và reduced motion. |

[PA4 §3–4][pa4] · [Catalog QA][qa-cases] · [WCAG 2.2][wcag] · [PA3 Accessibility](design/pa3/accessibility-review.md)

**Entry** cần baseline, fixture/tài khoản QA, build đáp ứng và TC/expected đã xác định. **Exit của PA4** cần plan được review, 18 đặc tả ưu tiên, catalog đủ và RTM có ca cho yêu cầu Must. **Exit của thực thi** cần kết quả, evidence và xử lý các ca bị chặn theo điều kiện bàn giao. PA4 local ghi mục tiêu chạy 100% Must, ≥90% ca Must đã chạy đạt và 0 Critical/High còn mở. Bản export từ Google Docs diễn đạt 100% ca Must có thể thực thi, đồng thời ghi ca Blocked làm hụt execution coverage. Khi chốt PA5, cần nêu rõ hai mẫu số cùng trạng thái các ca bị chặn. Ghi `Pass`, `Fail`, `Blocked`, `Not Run`, `Partial` hoặc `N/A` cùng lý do. Mẫu defect `TC ID | FR/NFR | SHA | môi trường | input/bước | expected | actual | evidence | severity | priority | owner | retest`. Severity là mức ảnh hưởng, priority là thứ tự xử lý. [PA4 §2.6–2.9][pa4] · [Sổ lỗi][qa-defects]

### 6.2 Ba cách đếm và các lần kiểm chứng

| Dữ kiện | Đơn vị và ý nghĩa |
| --- | --- |
| **34 mã TC, 18 ca chi tiết, 19/19 requirement rows** | PA4 bản local và bản editable đã rà. 19 = 11 FR Must + 8 NFR. Bao phủ **thiết kế** vì mọi dòng có ít nhất một TC được lập kế hoạch. 18 đặc tả gồm 5 kỹ thuật, 6 UI/system, 6 nghiệp vụ, 1 đo hiệu năng. [PA4 §4–5][pa4] · [PA4 editable][pa4-editable] |
| **69 đặc tả** | Catalog kỹ thuật trên ứng viên, **64 ca theo use case Must + 5 NFR**. ID dự thảo báo cáo (`TC-UI-…`, `TC-B-…`, `TC-Q-…`, mã kỹ thuật tùy revision) và ID kỹ thuật repo (`TC-02-02`, `TC-NFR-05`…) cần crosswalk theo nội dung/expected. [Catalog][qa-cases] · [Handoff][qa-handoff] |
| **73/73 Unit/API và 31/31 Chromium smoke** | Lượt hồi quy được hồ sơ ghi ngày 06/12, working tree tại HEAD `887c718`. TSC, lint, build cũng được ghi đạt. Đây là lượt test runner, một mã ca có thể có nhiều biến thể. [Handoff §3][qa-handoff] |
| **13/13 API PA4, 12/12 Web Must, RLS Cloud 1/1** | Hồ sơ 06/12 ghi các suite đạt trong môi trường tương ứng. RLS Cloud thực dùng project chung và hai tài khoản QA A/B, có tạo và dọn một ngưỡng kiểm thử. Ba ca `@optional` tách khỏi Web Must. [Handoff §3/5][qa-handoff] |
| **Lượt đầu 04/12** | Bản sản phẩm `a255879` với fixture: 14 mã đã thực thi, 4 Pass, 8 Fail, 2 Pass phần đã chạy, 6 mã Blocked, còn 5 ca tay/UAT. Có lỗi thiếu saved-area API, metric PM2.5 UI, notification route, sai đơn vị, thiếu pin/meta CAMS, retry 429, issue time và dedup theo UTC. [Kết quả sơ bộ][qa-remaining] |
| **DID-61 login trên bản deploy cũ** | Report có 10 TC chính, 7 Pass, 0 Fail, 3 Blocked. OAuth subcase thành công trong lần lịch sử đó; login mật khẩu đúng/sai có xác nhận M01. Các blocker gồm session hết hạn/invalid, offline/5xx và rate limit còn thiếu bằng chứng. [QA login](test/login/login-test-report.md) |
| **CI GitHub** | Có run success cho `a255879` với cấu hình lint/typecheck/build. Chưa thấy run cho `4aa13ac` hoặc `ace946d` ở lượt đọc hiện tại. Ứng viên thêm Unit/API và browser smoke ở workflow; đã có local QA trong hồ sơ. [CI main][ci-main] · [CI ứng viên][qa-ci] |

Khi được hỏi tỷ lệ, nêu mẫu số. **Design coverage** dùng số yêu cầu có TC / tổng yêu cầu xét. **Execution coverage** dùng số ca đã chạy / tổng ca trong kế hoạch thực thi xét. **Pass rate** dùng số ca Pass / số ca đã chạy theo quy ước đã công bố, và báo riêng Partial hoặc Blocked. Code coverage (statement, branch) lại đo phần code được thực thi. Bốn số đo phục vụ câu hỏi khác nhau. [PA4 §2.6/5][pa4] · [ISTQB CTFL][istqb]

### 6.3 Bằng chứng tay, giới hạn và chốt PA4

- **Các sửa đổi đã ghi nhận.** Ứng viên có saved-area CRUD, PM2.5 toggle, notification card/route, retry trên AQI card, nhãn lời gợi ý cũ, validation nguồn, pin/kiểm CAMS metadata, issue time và đổi ngày dedup. Hồ sơ ghi `TC-NFR-01` Pass sau sửa, cặp đã đo ≥4,79:1, không tràn ngang ở 390×844 và 1440×900, keyboard `/auth` ổn trong kiểm tay đó. Đây là phép đo chọn mẫu. [Spec sửa lỗi][qa-manual] · [Handoff][qa-handoff]
- **Hiệu năng, Mapbox và thông báo.** Mô phỏng local→Cloud 3×50, 0% lỗi, P95 current ≤1437,9 ms và map snapshot ≤1710,3 ms. Mapbox dùng style/token giả lập, render 168 marker. `TC-11-07` ghi điều hướng đúng card, unread 8→7 bền vững và B chỉ thấy notice của B. Nếu câu hỏi yêu cầu chứng minh đủ một chu kỳ cron thật tạo notice, cần có dấu vết cron tương ứng. [Handoff][qa-handoff]
- **Cron và deploy còn mở.** Job weather/air quality chạy tay trả 200, hồ sơ nêu 8.064 dòng của lần đồng bộ được ghi lại. Job advisory trả 500 với 9Router 401, giao diện hiển thị lời gợi ý cũ. Chưa có đọc `cron.job_run_details` trong phép kiểm đó. Token Mapbox thật, OAuth thật và bản deploy mới cần kiểm trên đúng môi trường. UAT năm người của NFR-03 còn chờ. [Handoff][qa-handoff] · [DID-24][did24]
- **Bản PA4 hiện tại.** Bản PDF local và bản xuất từ phiên rà Google Docs đều 27 trang, nội dung khác revision. Local còn ghi ứng viên `e4c3a85`; bản editable đã ghi `4aa13ac`. Chốt expected D-07 cho default PM2.5 1–6 giờ, vì `TC-UI-07` đang lấy +12h làm kết quả đạt và fixture thiếu +2 đến +5. Ghi rõ UI lịch sử đã kiểm 24h, 48h/7d là mục tiêu của D-09 và ca đổi range cần đúng bước. Cập nhật phần issue time đã có bằng chứng trên nhánh ứng viên, R5 đang dùng 11 ô–khung từ v1, và thống nhất 401/403 theo SRS với 404 ở một số API cho tài nguyên không thuộc owner. Review chéo, xác nhận phân bổ đóng góp, ngắt trang, xuất PDF đúng revision và biên nhận là các mục còn cần đối chiếu trước khi chốt. [PA4 local][pa4] · [PA4 editable][pa4-editable] · [PA3 §8][pa3] · [Handoff][qa-handoff]
- **Mốc và rubric.** Handoff ghi Test Plan 35%, Test Design 25%, Test Cases 25%, Traceability 15%. Các mốc nội bộ 06/12 catalog/RTM, 07/12 review, 08/12 18:00 khóa báo cáo. Ngày nộp ghi 09/12 trong epic, due date 14/12 của DID-102 được giải thích là dự phòng. Giờ đóng Moodle và biên nhận vẫn chưa có xác minh trực tiếp ở lượt này. [Handoff §4][qa-handoff] · [DID-23][did23] · [DID-102][did102]
- **Chuyển PA5.** Rà lại requirement và expected, giữ mã TC qua lần chạy, nhập kết quả thực tế kèm SHA/env, xử lý blocker tích hợp, chạy retest và regression, xác minh CI trên đúng push/PR, đối chiếu deploy và gom log/ảnh/video đã khử dữ liệu nhạy cảm. Với báo cáo thực thi, ưu tiên minh chứng có thể lặp lại và ghi rõ giới hạn còn lại. [Handoff §6][qa-handoff] · [DID-24][did24]

## 7. Nghiên cứu ngập, Data Audit và EDA

### 7.1 Phạm vi và nguồn

**Dòng nghiên cứu offline** dùng TP.HCM **trước sáp nhập**, kỳ 01/09–30/11/2025. Dùng ranh tham chiếu GADM 4.1 `VNM.25_1` và lưới MODIS. Phạm vi này khác khu vực phục vụ ứng dụng, vốn seed 168 đơn vị sau sáp nhập. Đầu ra hiện phù hợp cho audit, EDA, xếp hạng ưu tiên rà soát và kiểm tra ca. Chức năng flood/tide vẫn nằm ngoài MVP theo PA3 D-10. [Audit preprocess](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [README flood](../didung-flood-ml/README.md) · [PA3 §8][pa3]

| Nguồn | Vai trò và giới hạn |
| --- | --- |
| **GADM, lưới MODIS** | Xác định ô giao polygon và phạm vi địa lý. Ranh học thuật là bản tham chiếu, khác đường bờ/diện tích quy hoạch. Lưới phân tích khoảng 250 m (bước 0,0020833°) và khóa ô ổn định. |
| **NASA MODIS MCDWD** | Ảnh lũ quan sát theo ngày UTC; mặt nước và mây ảnh hưởng khả năng quan sát. Mã 255 ở sản phẩm 1-day cloud-shadow masked nghĩa là thiếu quan sát; mã 3 là tín hiệu vệ tinh cần đối chiếu với thời điểm và bằng chứng mặt đường. [NASA Earthdata][modis] |
| **NASADEM, JRC Global Surface Water** | Cao độ, độ dốc, độ trũng tương đối và mặt nước thường xuyên. NoData khác cao độ âm. JRC lịch sử hỗ trợ loại trừ bề mặt thường xuyên ngập nước khi xếp hạng ứng viên đất. [NASADEM][nasadem] · [JRC][jrc] |
| **Open-Meteo ECMWF IFS Single Runs** | Mưa dự báo theo 16 vùng đại diện; giữ init time, availability giả định và decision time. Mưa lặp giữa ô cùng vùng có chung dự báo. Các nguồn ERA5/ERA5-Land/IFS historical có mục đích EDA hồi cứu; độ phủ/độ phân giải khác nhau. [Single Runs][single-runs] · [Audit feature engineering](specs/2026-12-04-hcm-cu-audit-feature-engineering.md) |
| **Bản tin Đài KTTV Nam Bộ** | Triều Phú An, Nhà Bè, thời điểm phát và giờ đỉnh. Chọn bulletin khả dụng trước giờ quyết định. Nếu thiếu thì giữ null. Hai mực triều giữ riêng và không coi là mực nước của mọi ô. [Audit preprocess](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Bản tin 05/11][tide] · [Bản lưu local](../didung-flood-ml/data/raw/tide/hcm/HCMC_TVHN_20251105.pdf) |
| **IRD DataSuds V1, tin/ảnh/video, UDC, FEDS, cổng dữ liệu mở** | Bằng chứng hiện trường có độ chính xác vị trí/thời gian khác nhau. Đọc báo gốc để gán đoạn đường và giờ; hotspot hoặc danh sách tuyến nguy cơ là đầu mối. Cần kiểm version, license và khả năng xem archive. [Dataset IRD][ird] · [Spec rà IFS](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md) |
| **IRD kênh rạch, WorldCover, OSM và địa vật** | Đề xuất feature khoảng cách tới thủy hệ, tỷ lệ xây dựng và tra địa chỉ theo ô. Độ gần sông và độ phủ xây dựng là proxy cho cơ chế, còn năng lực thoát nước thực cần dữ liệu hạ tầng. Tránh dùng snapshot phát sinh sau kỳ rồi tuyên bố mô phỏng quá khứ hoàn toàn. [Spec xếp hạng ô](specs/2026-12-05-hcm-cu-xep-hang-o-ngap.md) · [Rà IFS trước](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md) |

### 7.2 Pipeline và quyết định về độ phân giải

1. **Raw/manifest.** Giữ bản gốc HDF4, HGT/GeoTIFF, JSON theo run, IRD và PDF; ghi dataset/version, URL/tham số, thời điểm tải, checksum và lỗi. Môi trường Python 3.12, JupyterLab và thư viện theo `requirements.txt`. Earthdata/CMR dùng để tìm granule, tile, extent và metadata. CMR metadata mô tả tệp/sản phẩm và độ phủ, còn raster chứa giá trị pixel. MODIS đọc bằng `pyhdf` khi Rasterio wheel thiếu driver HDF4. [README flood](../didung-flood-ml/README.md) · [CMR API][cmr]
2. **Interim.** Chuẩn CRS, tọa độ, timestamp, unit, NoData; join theo khóa; lưu lookup, manifest và label reviews có `source_ref`, `reason`, `event_id`. Dùng GeoPackage để xem hình học và Parquet để lưu bảng. Mẫu review ban đầu dùng `(cell_id, local_date)`; phiên bản 3h thêm khóa khung. [Spec rebuild](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Spec 3h](specs/2026-12-05-hcm-cu-label-khung-3-gio.md)
3. **Processed.** Tách bảng một dòng/vùng–ngày hoặc vùng–khung, bảng đặc trưng tĩnh ô, bảng triều theo trạm, bảng quan sát/lịch sử và bảng nhãn. Lưu schema/quality report cùng phiên bản. Thời gian nghiệp vụ theo `Asia/Ho_Chi_Minh`, `local_date` dạng `YYYY-MM-DD`, UTC nguồn giữ riêng. [Spec feature engineering](specs/2026-12-04-hcm-cu-feature-engineering-open-meteo.md) · [Spec 3h](specs/2026-12-05-hcm-cu-label-khung-3-gio.md)
4. **Feature nhìn được tại thời điểm dự báo.** Ví dụ quyết định ở 00:00 ICT, dùng run 06:00 UTC ngày trước với độ trễ khả dụng giả định 6 giờ, tương ứng 19:00 ICT hôm trước. Đừng lấy actual/ERA5 hồi cứu, MODIS cuối ngày hoặc tin hiện trường sau sự kiện làm feature online. Có thể dùng chúng làm kiểm chứng hoặc phân tích sau sự kiện. Mưa 0 hợp lệ nếu đủ giờ, thiếu giờ cần giữ null. [Audit feature engineering](specs/2026-12-04-hcm-cu-audit-feature-engineering.md)
5. **Vùng IFS trước, ô sau.** Fit và so sánh theo đơn vị thực của tín hiệu mưa, rồi join điểm vùng về ô theo `weather_zone_id` và dùng địa hình, kênh rạch, land cover để ưu tiên kiểm tra ô. 16 vùng IFS có thể gán phủ ranh phân tích bằng tâm gần nhất, nhưng mức đại diện thay đổi theo khoảng cách. Phủ hình học chỉ chứng minh mọi ô có phép gán. Độ phân giải gán không chứng minh mưa dự báo độc lập theo ô hay xác định được đường nào ngập. [Spec xếp hạng ô](specs/2026-12-05-hcm-cu-xep-hang-o-ngap.md) · [Spec rà IFS](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md)
6. **Khung 3 giờ.** Tám khung theo giờ Việt Nam mỗi ngày. Ngày UTC của ảnh MODIS, bản tin không có giờ hoặc thời điểm đăng không được tự kéo thành nhãn từng khung. Một location trong tin có thể đề xuất nhiều ô; chỉ gán khi định vị và khung giờ đáp ứng tiêu chí. Báo cáo cùng đợt dùng chung event ID để chia tập. [Spec 3h](specs/2026-12-05-hcm-cu-label-khung-3-gio.md) · [Nguồn rà IFS](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md)

### 7.3 Số liệu và giới hạn huấn luyện

| Mốc hoặc bảng | Dữ kiện dùng trong vấn đáp |
| --- | --- |
| **Audit rebuild theo ngày** | 41.222 ô × 91 ngày = **3.751.202** ô–ngày. 16 × 91 = **1.456** vùng–ngày mưa đủ; **1.344/1.456** đủ mưa và hai trạm triều (84/91 ngày). **36.945** ô ứng viên đất, **4.277** ô chủ yếu là nước thường xuyên. Khoảng cách tâm ô → tâm IFS trung vị 5,25 km, P95 9,59 km, max 14,71 km. [Audit rebuild](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) |
| **MODIS và IRD** | **585.681/3.751.202** ô–ngày UTC có quan sát, **84,39%** mang mã thiếu 255. Trung vị phủ theo ngày 4,94%, 20 ngày UTC không có quan sát toàn vùng theo EDA. IRD có 21 báo cáo trong kỳ; ở snapshot EDA có 13 dòng CSV có nguồn, 2 nhãn ngập cùng đợt và 0 khô. [Kết luận EDA](../didung-flood-ml/reports/eda-hcm-cu/ket-luan.md) |
| **Feature engineering** | Mưa/ngày 1.456/1.456. Phú An + mưa quanh đỉnh có 1.376/1.456; bảng có hai trạm yêu cầu chặt hơn nên 1.344/1.456. Runoff đủ 1.008/1.456. ERA5-Land soil moisture đủ 1.365/1.456. Không gán số 0 cho dữ liệu thiếu. [Audit feature](specs/2026-12-04-hcm-cu-audit-feature-engineering.md) |
| **Bảng 3h v1** | **728** time slots, **11.648** vùng–khung, **1.456** trạm–khung; bảng nhãn 16 dòng gồm **11 ngập, 0 khô và 5 thiếu target**. Đây là số PA4 §6.1 còn dùng. [Quality report v1](../didung-flood-ml/data/processed/hcm_old_3h_v1/quality_report.json) |
| **Bảng 3h v3** | Bảng nhãn 97 dòng gồm **92 ngập, 0 khô, 5 thiếu target**, 10 nhóm sự kiện theo quality report, hai cụm triều lớn đóng góp **54/92**. Các case xác nhận theo ngày mà thiếu khung được giữ riêng. [Quality report v3](../didung-flood-ml/data/processed/hcm_old_3h_v3/quality_report.json) |
| **Bảng rà vùng v15** | Có **80** ô–khung ngập trong bảng bằng chứng của lượt rà, **0** khô, 37 vùng–khung ngập; lọc chọn được 8/37 vùng–khung, rain baseline chọn 5/37. Có 11/80 ô–khung nằm trong vùng đã chọn, 0 ở danh sách ô ưu tiên được kiểm của lượt này. Đây là replay khả năng chọn trên tập có báo cáo, chưa đánh giá false positives. Khóa có thể trùng với bảng chính. [Quality report v15](../didung-flood-ml/data/processed/hcm_old_zone_review_v15/quality_report.json) |
| **Pilot nhãn 500 m V2** | **38** khóa đã rà, **15 ngập qua vòng một, 0 khô, 23 Unknown**, 15 nhãn chờ rà chéo. V2 thêm 2 khóa từ đợt tối 08/11. Mục tiêu 500 là mục tiêu thu thập, còn 485 nếu 15 nhãn qua rà chéo. Đây là lưới khác nên không cộng trực tiếp vào 92 hay 80. [Audit pilot V2](../didung-flood-ml/data/processed/pilot_flood_labels_500m_v2/label_audit.md) · [Nguồn hiện trường 08/11][flood-news] |

**Cột cần đếm trong bảng huấn luyện.** Đối chiếu trực tiếp Parquet v1/v3 theo `target` cho kết quả 11/92 giá trị 1 và 5 null ở mỗi bản. Cột thô `flood_label` có 16/97 giá trị 1 vì lưu cả quan sát ngập chưa đủ điều kiện làm target. Kiểm CSV pilot V2 thấy 15 hàng `accepted` ở vòng một và 23 `unknown`. Đọc lại 91 row groups của Parquet MODIS, riêng cột `cell_id`, đếm được 3.751.202 dòng. [Parquet v1](../didung-flood-ml/data/processed/hcm_old_3h_v1/cell_labels_3h.parquet) · [Parquet v3](../didung-flood-ml/data/processed/hcm_old_3h_v3/cell_labels_3h.parquet) · [CSV rà V2](../didung-flood-ml/data/processed/pilot_flood_labels_500m_v2/label_review.csv)

**Diễn giải EDA.** Ngày 06/11 dự báo vùng có mưa thấp, triều Phú An và Nhà Bè cao (1,77 và 1,78 m). Đây là ca kiểm tra vì sao chỉ dùng mưa có thể bỏ sót ngập theo triều. Spearman của tổng mưa ngày và cực đại giờ 0,922; đỉnh hai trạm có 0,986 trong 84 ngày đủ dữ liệu. Chúng cho thấy các feature có thông tin trùng trong kỳ. So sánh bộ đặc trưng trên tập ngày chung, theo dõi hiệu quả khi thêm biến và giữ kiểm chứng độc lập với thống kê mô tả. [Kết luận EDA](../didung-flood-ml/reports/eda-hcm-cu/ket-luan.md)

**Cách chọn nhãn và model.** Nhãn dương cần vị trí, thời gian, nguồn, provenance và lý do phù hợp. Nhãn khô 3h cần bằng chứng quan sát đủ thời gian trên đoạn xác định và thiết bị hoạt động hoặc nguồn tương đương. Không mưa, không có bài báo, ảnh chụp một lúc, camera live không có archive và MODIS bị che đều giữ **Unknown**. Đợt rà nguồn công khai giữ FEDS/UDC, tin, ảnh, clip, bản đồ hotspot, IRD và cổng dữ liệu mở ở mức bằng chứng phù hợp. Chất lượng nhãn, số đợt độc lập và cả hai lớp quan trọng hơn mục tiêu số dòng 500 hoặc 570. Có thể thử ranking theo phân vị, baseline mưa/triều, anomaly detection hoặc phân cụm trên feature đủ chất lượng để ưu tiên rà. Positive–unlabeled, semi-supervised hoặc self-training là hướng nghiên cứu, chưa có đủ evidence để kết luận phân loại ngập/khô toàn thành phố. Anomaly score không thay thế xác suất/nguy cơ đã hiệu chuẩn. [Spec unsupervised](specs/2026-12-04-hcm-cu-eda-unsupervised.md) · [Spec cơ chế](specs/2026-12-06-hcm-cu-xep-hang-theo-co-che-ngap.md) · [Rà bằng chứng](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md)

**Tránh leakage và phóng đại.** Đừng chia random theo hàng khi nhiều ô cùng lặp mưa của một vùng và nhiều dòng cùng đợt. Chia theo ngày/event, fit scaler/phân vị trên tập trước thời điểm đánh giá, giữ holdout theo đợt và kiểm tra cả không gian nếu mục tiêu là suy rộng sang vùng khác. Có đủ positive và negative đã rà trong tập holdout mới có thể đánh giá precision/recall có căn cứ. Chỉ với positive đã biết, tỷ lệ tìm trúng trong đó mô tả tập kiểm tra, độ phủ sự kiện và sai dương thực tế cần bằng chứng bổ sung. Việc tách cơ chế mưa/triều và thí điểm tại Thanh Đa giúp tổ chức thu thập, chưa quyết định model production. [Thí điểm Thanh Đa](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md) · [Spec 3h](specs/2026-12-05-hcm-cu-label-khung-3-gio.md)

**DID-99 PM2.5 là việc riêng.** Cần target PM2.5 lịch sử có provenance, phủ theo khu vực/giờ, thiếu dữ liệu và đánh giá theo thời gian. Có thể so với persistence bằng MAE/RMSE khi có tập đánh giá đúng. Nghiên cứu ngập không cung cấp nhãn PM2.5 và không chứng minh mô hình PM2.5 tự huấn luyện. Hiện app dùng dự báo provider. [PA4 §6.1][pa4] · [DID-99][did99] · [Forecast main](../src/app/api/air-quality/forecast/route.ts)

## 8. Các phiên làm việc và dấu vết bàn giao

### 8.1 Tháng 10–11 qua Git, báo cáo và AI log

| Mốc | Bối cảnh còn giá trị để bàn giao | Chứng cứ |
| --- | --- | --- |
| **11–20/10 · Ý tưởng, proposal và process** | Log W2 của Đạt ghi quá trình dựng ý tưởng, làm rõ scope, viết plan, yêu cầu đối chiếu số và bằng chứng. PA0 vào repo; PA1 cập nhật vision, phạm vi, stack, WBS và cách làm việc. Review README có approval, merge PA1 có bằng chứng Git. | [AI log W2](ai-usage/week2/ntdat-logs.md) · [PA0][pa0] · [PA1][pa1] · [PR #2][pr2] · [PR #3][pr3] |
| **21–24/10 · Evidence và backend** | Weekly W3, evidence index, AI log tổng hợp; scaffolding Next + neumorphism, schema/RLS, seed, cron, API và OAuth. Đã chọn Open-Meteo sau data spike. | [PR #4][pr4] · [PR #5][pr5] · [PR #6][pr6] · [PR #7][pr7] · [PR #8][pr8] · [Backend spec][backend] |
| **24–31/10 · UI và nguồn dữ liệu** | Context 24/10 ghi landing mềm, storytelling, mẫu preview, nút login và dọn bản thử. Cần đọc như snapshot. Spec kết nối backend, spec UI 27/10, preview cùng plan và Figma phản ánh hướng được đưa vào tích hợp sau đó. Có tài liệu proposal Full local Docker Compose, còn môi trường của repo theo AGENTS dùng Supabase Cloud. | [CONTEXT.md](../CONTEXT.md) · [Spec 24/10](specs/2026-10-24-frontend-backend-integration.md) · [Docker proposal](specs/2026-10-24-local-docker-compose.md) · [Preview 27/10](previews/2026-10-27-frontend-preview.html) · [PR #9][pr9] · [PR #10][pr10] |
| **02–07/11 · Site separation, PA2 và QA login** | Tách public landing, auth, dashboard và admin shell. Bổ sung SRS và accessibility review. Hồ sơ 03/11 có minutes, decision/pending register, yêu cầu human review; login QA có evidence M01 và blocker theo môi trường. | [PR #11][pr11] · [PR #12][pr12] · [PR #14][pr14] · [AI log W4–W5](<ai-usage/week4 - week5/team_ai_logs.md>) · [PA2 decisions](management/decisions/pa2-scope-decision.md) · [QA login](test/login/login-test-report.md) |
| **09–22/11 · PA3 và corrective action** | W7 trễ mốc. W6/W7 được lưu với cutoff và cập nhật sau kỳ; có revert các báo cáo đưa lên main nhầm, sau đó giao qua PR #15. PA3 bổ sung thiết kế, mapping C4/UML/UI, evidence Figma/runtime, D-06–D-11 và RTM; merge thành `a255879`. | [W6](management/weekly/W6-status.docx) · [W7](management/weekly/W7-status.docx) · [PR #15][pr15] · [PR #16][pr16] · [PA3][pa3] · [PA3 checklist](design/pa3/completion-checklist.md) |

### 8.2 Tháng 12 qua T3, hồ sơ QA và log cục bộ

- **01–07/12 · Thu thập dataset và dựng pipeline.** Phiên bắt đầu từ yêu cầu setup/tải dữ liệu, làm rõ NASADEM/CMR, IRD và IFS Single Runs. Sau đó scaffold `feat/flood-ml` (`a227aab`), chuyển từ pilot/lưới rộng sang audit HCM cũ, thêm script preprocess, readiness gate và EDA. Rà `source_ref` theo manifest và `cell_id` qua GeoPackage. Thử chuyển ngày sang khung 3h, gán event ID, khảo sát lọc theo mưa/triều và pilot Thanh Đa, rà nguồn công khai. Kết quả cuối thread ở pilot V2 là 15 ngập qua vòng 1, 0 khô, 23 Unknown trong 38 khóa; số này thuộc pilot 500 m. [Tải Dataset cho EDA](t3-thread://v2/a92dbd04-1c3a-48b6-97fc-36d4c553e6e6/2e5245b6-8705-4ce2-98d9-f9a50393a333) · [Nhánh flood][flood-branch] · [README flood](../didung-flood-ml/README.md)
- **04–08/12 · Giải thích Data Audit, chọn độ hạt và rà PA4.** Phiên làm rõ vì sao millions ô–ngày không tương đương millions mẫu độc lập; giữ mưa/triều ở cấp vùng, thử độ trũng/kênh/land cover theo ô, xem hướng unsupervised và khả năng semi-supervised, bổ sung event ID, kiểm nhãn và chuyển cấu trúc sang 3h. Người dùng yêu cầu chỉ dùng nguồn công khai. Mục tiêu 500 nhãn giữ vai trò kế hoạch thu thập. Phiên cuối đã đọc Google Docs PA4 và ghi các chỗ cần chốt, đặc biệt default PM2.5, range lịch sử, số liệu nhãn v1 → v3, kết quả theo SHA và trạng thái review. [Phân tích Data Audit và EDA](t3-thread://v2/a92dbd04-1c3a-48b6-97fc-36d4c553e6e6/3c49ce84-ddb0-4681-9d86-0f1fcc69f96b) · [PA4 editable][pa4-editable]
- **03/12 và 05/12 · Công cụ preview dữ liệu.** Log Codex cục bộ ghi đã kiểm Python/Jupyter, Rainbow CSV, GeoPackage Viewer, đọc HDF4 bằng notebook và `pyhdf`. Phiên lỗi “end of file expected” đã đọc được toàn bộ **91 row groups, 3.751.202 dòng** của Parquet MODIS bằng PyArrow. Phép kiểm khoanh vùng lỗi ở đường đọc của extension, kết quả đổi backend hoặc cập nhật extension chưa được người dùng xác nhận. [Notebook không gian/độ phủ](../didung-flood-ml/notebooks/chat_luong_du_lieu/03_khong_gian_va_do_phu.ipynb) · [README flood](../didung-flood-ml/README.md) · [Parquet Visualizer][parquet-viewer]
- **04/12 · Nâng Next.js trong worktree riêng.** Log Codex ghi `7b24464` trên nhánh local, nâng Next và cấu hình ESLint tương ứng, chạy với Node 22. Báo cáo phiên ghi typecheck/lint/build, 73 Vitest, 31 Playwright đạt; bốn lỗi PA4 API lặp trên cả 16.4.2 và 16.5.0. Kết quả phiên gắn với worktree đó. Nhánh remote và manifest chính kiểm ở §1 vẫn là baseline khác. Có thể đối chiếu commit cục bộ bằng `git show 7b24464 -- package.json next.config.ts`. [Ghi chú bản phát hành Next.js][next-release] · [Manifest main](../package.json)
- **Đầu tháng 12 · PA4 và kỹ thuật PA5.** Có nhánh contract tests riêng (`ace946d`) và nhánh ứng viên saved-area/PA4 (`4aa13ac`), gồm spec 03/12, ca thiết kế, ledger lỗi, sửa UI/API, fixture và handoff 06/12. Hồ sơ test vẫn giữ bằng chứng lệch giữa các bản. Điều này cho phép giải thích phát hiện lỗi → triage → sửa → retest → regression → chờ tích hợp. [Nhánh API][api-branch] · [Nhánh PA4][qa-branch] · [Defects][qa-defects] · [Handoff][qa-handoff]
- **08/12 · Tổng hợp vấn đáp.** Phiên này đối chiếu repo, GitHub refs/PR/CI, PA0–PA4, W2–W7, hai thread T3, log Codex cục bộ đúng dự án, file audit local, HTTP công khai và tài liệu chính thống. Một số bản xuất/Parquet/quality report là dữ liệu local bị Git ignore; link trong tài liệu này mở được ở workspace có dữ liệu. Các chat hoặc file ngoài môi trường truy cập, revision Moodle và xác nhận của từng thành viên thuộc phạm vi chưa kiểm chứng. [Tổng hợp quy trình và chức năng đồ án](t3-thread://v2/a92dbd04-1c3a-48b6-97fc-36d4c553e6e6/6f8f9573-2f46-46b6-a34f-aa87a43272f2)

## 9. Bộ câu hỏi vấn đáp

| Câu hỏi | Trả lời có bằng chứng |
| --- | --- |
| **1. DiDung phục vụ ai và giải quyết vấn đề gì?** | Người dân và người di chuyển/hoạt động ngoài trời cần thấy AQI/PM2.5, thời tiết và cảnh báo theo ngưỡng ở cùng nơi, với mốc thời gian và nguồn rõ. [PA1 §2][pa1] |
| **2. Vì sao scope thay đổi sau PA0?** | Khảo sát độ phủ và độ tin cậy dữ liệu chưa đủ cho ngập/triều, trong khi PM2.5/AQI từ nguồn mô hình có thể làm MVP. PA1 đưa ngập ra khỏi MVP, PA3 D-10 ghi rõ hoãn. [PA0][pa0] · [PA1][pa1] · [PA3 §8][pa3] |
| **3. Nhóm theo quy trình gì?** | Phase gates của môn học, vòng lặp trong từng pha và change control. Có họp, Jira và PR. Giải thích Scrum bằng Scrum accountabilities/events/artifacts khi giảng viên hỏi lý thuyết. [PA1 §4.1][pa1] · [Scrum Guide][scrum] |
| **4. Dùng MoSCoW thế nào?** | Must là điều kiện nghiệm thu scope, Should có giá trị nhưng có thể hoãn, Could là mở rộng nếu có năng lực, Won't chỉ ra việc loại khỏi đợt. PA1 F03 so baseline là Should, F08 lời khuyên Could, F04 flood Won't cho MVP. [PA1 §2.5][pa1] |
| **5. 260 giờ và 8 tuần liên hệ thế nào?** | 260 là tổng effort lá WBS. 8 tuần là duration của đường găng A–B–C–F–I–J trong kế hoạch với giả định capacity. Một task có thể lâu vì chờ dependency dù effort ít. [PA1 §4.2–4.6][pa1] |
| **6. Một Jira issue ở Done có chứng minh nhóm đã nộp?** | Cần kiểm biên nhận Moodle, bản đúng revision, thời điểm và người nộp. Jira state chỉ cho biết phần workflow đã cập nhật. [Evidence PA2](management/evidence/pa2-evidence-index.md) · [W6](management/weekly/W6-status.docx) |
| **7. Kể một corrective action có thật.** | W6 thiếu task báo cáo nên nhóm ghi ngày viết thật 17/11 và tạo DID-87 cho W8. Báo cáo W7 giữ số liệu đến 15/11 và ghi thay đổi sau cutoff riêng. [W6](management/weekly/W6-status.docx) · [W7](management/weekly/W7-status.docx) · [PR #15][pr15] |
| **8. FR, NFR, BR, UC, AC và TC khác nhau thế nào?** | Lấy FR-08 đánh giá ngưỡng, BR-05 về freshness/không trùng, UC-11 luồng scheduler, AC kiểm điều kiện tạo thông báo, TC với fixture test equality và cận ngày, NFR-05 về hành vi khi dữ liệu không hợp lệ. [PA2 §5–7][pa2] · [PA4 §3–5][pa4] |
| **9. Dùng RTM để xử lý một thay đổi ra sao?** | Tìm các requirement/use case chịu tác động, truy thiết kế, code và test, sửa expected theo quyết định đã duyệt. Ví dụ D-08 đổi per-crossing thành stateless + giới hạn mỗi ngày, cần cập nhật AC, route, test và báo cáo cùng nhau. [PA3 §7–8][pa3] · [Job alert][qa-alert] |
| **10. C4, UML sequence và ERD trả lời câu hỏi nào?** | C4 giải thích hệ thống/ranh giới/container/component, sequence giải thích thứ tự runtime trong một flow, ERD giải thích quan hệ/khóa dữ liệu persisted. [PA3 §3–5][pa3] |
| **11. Vì sao MVVM hợp với app?** | Model giữ nghiệp vụ và nguồn; ViewModel điều phối UI state và API; View render. Khi đổi region, hook đổi khóa và tải resource, component dùng view state. Có thể kiểm tra từng boundary. [AGENTS.md](../AGENTS.md) · [Hook môi trường](../src/hooks/use-environment.ts) |
| **12. Tại sao dùng pg_cron với pg_net?** | Chạy đúng lịch từ Supabase, gọi route có secret. Logic vẫn ở Next, dễ truy vết với code và CI. Biết lịch không đủ để nói một lần cron đã chạy đúng. [Migration cron](../supabase/migrations/20261024045615_set_production_domain_for_cron_jobs.sql) |
| **13. OpenAQ đâu rồi? AQI có phải đo ở phường?** | Kết quả khảo sát nguồn lúc đó quá thưa nên loại OpenAQ. Open-Meteo/CAMS là mô hình. 168 tọa độ hỗ trợ chọn vùng. [Backend §3][backend] · [Air Quality API][open-aq] |
| **14. Khi mất nguồn ngoài, tránh hiển thị sai thế nào?** | Báo thiếu/lỗi/cũ, giữ nguồn và timestamp thật, không suy dữ liệu thiếu thành 0. Thiết kế PA3 và ứng viên thêm retry, provenance và validation cho các đoạn tương ứng. [Presentation](../src/lib/api/presentation.ts) · [Handoff][qa-handoff] |
| **15. Issue time khác fetched time thế nào?** | Issue là giờ run nguồn đã xác minh, fetched là giờ app đọc, valid/target là giờ giá trị áp dụng. Test dùng ba mốc khác nhau để phát hiện dùng nhầm. [PA3 D-07][pa3] · [Forecast ứng viên][qa-forecast] |
| **16. Auth và RLS bổ sung nhau ra sao?** | Kiểm phiên và quyền ở app, policies ở DB chặn truy cập chéo theo owner. Chạy fixture để test logic, dùng Cloud với user A/B để kiểm cấu hình thực. [RLS SQL](../supabase/migrations/20261022160555_enable_rls_and_policies.sql) · [Handoff][qa-handoff] |
| **17. Trong job alert, đúng bằng ngưỡng và đúng 3 giờ có tạo notice?** | Có thể tạo nếu active, giá trị hợp lệ, chưa gửi cùng ngày VN. D-08 dùng ≥ ngưỡng và freshness đến đúng 3 giờ. Kiểm 17:00 UTC là 00:00 VN; main cũ dedup theo UTC, ứng viên đã sửa. [PA3 §8][pa3] · [Job ứng viên][qa-alert] |
| **18. Chức năng nào hiện dùng được trên source?** | Nêu landing demo, auth, dashboard AQI/thời tiết/lời gợi ý, map/fallback, lịch sử và forecast, ngưỡng. Sau đó gắn saved areas, notification center, retry và issue time với ứng viên; Vercel khác source. [Main][main] · [Ứng viên][qa-branch] · [Vercel][deploy] |
| **19. 19/19 có nghĩa app đạt hết kiểm thử?** | Đó là 19 hàng FR/NFR có ca thiết kế. Kết quả thực thi phải dùng thống kê Pass/Fail/Blocked/Not Run theo SHA và env. [PA4 §5][pa4] |
| **20. Nêu một lỗi phát hiện bằng boundary test.** | Dedup (TC-11-04) đổi ngày sai vì dùng ngày UTC. Fixture chạy qua 17:00 UTC, trước sửa thấy số 1, 1, 2; kỳ vọng 1, 2, 2. Có code sửa theo lịch VN và kết quả retest đã ghi. [Kết quả sơ bộ][qa-remaining] · [Handoff][qa-handoff] |
| **21. Có thể phát biểu đã đạt WCAG 2.2 AA toàn app không?** | Hồ sơ mới có kết quả trên cặp token/viewport và một số luồng bàn phím. Phạm vi AA cần kiểm đủ tiêu chí áp dụng cho luồng và môi trường đã xác định. [WCAG 2.2][wcag] · [PA3 checklist](design/pa3/accessibility-review.md) · [Handoff][qa-handoff] |
| **22. Cần công việc gì trước khi nghiệm thu PA5?** | Chốt expected baseline, tích hợp/CI, deploy đúng SHA, kiểm dịch vụ thật và cron, UAT, đưa actual/results/evidence vào báo cáo. Template PA4 ghi ≥90% ca Must đã chạy pass, zero Critical/High mở. Ghi rõ số ca Must bị chặn khi báo phần bao phủ thực thi. [PA4 §2.6][pa4] · [Handoff §6][qa-handoff] |
| **23. Vì sao 3,75 triệu hàng chưa đủ train chi tiết?** | Nhiều ô lặp tín hiệu của 16 vùng IFS. MODIS thiếu quan sát phần lớn thời gian; có ít đợt có nhãn và chưa có negative chuẩn. Dùng tín hiệu thô để chọn vùng, feature tĩnh để ưu tiên ô, bằng chứng độc lập để đánh giá. [Audit rebuild](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Kết luận EDA](../didung-flood-ml/reports/eda-hcm-cu/ket-luan.md) |
| **24. Phân biệt số 11, 92, 80 và 15.** | 11 là số ô–khung ngập ở bảng 3h v1, 92 ở bảng chính v3, 80 từ bảng rà vùng v15, 15 ở pilot 500 m V2 đang chờ review vòng hai. Hỏi lại bảng và khóa trước khi chọn số. [Audit v1](../didung-flood-ml/data/processed/hcm_old_3h_v1/quality_report.json) · [Audit v3](../didung-flood-ml/data/processed/hcm_old_3h_v3/quality_report.json) · [Audit v15](../didung-flood-ml/data/processed/hcm_old_zone_review_v15/quality_report.json) · [Pilot V2](../didung-flood-ml/data/processed/pilot_flood_labels_500m_v2/label_audit.md) |
| **25. Làm gì để tránh leakage?** | Giữ decision/issue/availability time, tách feature online khỏi dữ liệu hồi cứu hoặc nhãn, chia theo thời gian/event và fit biến đổi trên train. [Audit feature engineering](specs/2026-12-04-hcm-cu-audit-feature-engineering.md) · [Spec 3h](specs/2026-12-05-hcm-cu-label-khung-3-gio.md) |
| **26. Một ngày không có tin ngập có làm nhãn khô được không?** | Để Unknown. Muốn khẳng định đoạn đường khô trong khung cần nguồn có thời và địa điểm đủ chính xác, bao phủ thời gian, có dấu hiệu thiết bị/quan sát hoạt động. [Rà IFS](specs/2026-12-06-hcm-cu-ra-ngap-ifs-truoc.md) · [Label V2](../didung-flood-ml/data/processed/pilot_flood_labels_500m_v2/label_audit.md) |
| **27. EDA khác audit thế nào?** | Audit kiểm tính sẵn có, provenance, kiểu, miền, khóa, thiếu dữ liệu và chất lượng ghép. EDA dùng dữ liệu đã hiểu để xem độ phủ, phân bố, tương quan, cơ chế và hệ quả chọn feature. [Audit preprocess](specs/2026-12-04-hcm-cu-audit-sau-preprocess.md) · [Kết luận EDA](../didung-flood-ml/reports/eda-hcm-cu/ket-luan.md) |
| **28. Bạn dùng AI trong đồ án như thế nào?** | Nêu task cụ thể, AI tạo gì, mình kiểm bằng nguồn nào, sửa gì, đâu là evidence và ai review. Ví dụ đối chiếu 69 đặc tả suite với 34 ca báo cáo để tránh nhầm design coverage với lượt chạy. [AI log W3](ai-usage/week3/team-logs.md) · [PA4 §6][pa4] |
| **29. Nếu demo Vercel không vào `/app` thì giải thích sao?** | Đọc đúng URL/build trước demo. Ngày 08/12 khách gặp 404 ở `/app` trên Vercel dù route có trong main. Có thể trình bày source, fixture hoặc bằng chứng local/Cloud với SHA đã ghi. [Vercel][deploy] · [Source `/app`](../src/app/app/page.tsx) · [Handoff][qa-handoff] |

## 10. Chỉ mục nguồn

| Khi cần tìm | Mở ở đây |
| --- | --- |
| Bài nộp theo mốc | [PA0 §2–4][pa0] · [PA1 §2–7][pa1] · [PA2 §5–11][pa2] · [PA3 §3–9][pa3] · [PA4 bản local][pa4] · [PA4 editable][pa4-editable] |
| Quản lý, rule và evidence | [AGENTS.md](../AGENTS.md) · [README](../README.md) · [CONTEXT.md](../CONTEXT.md) · [Evidence PA1](management/evidence/pa1-evidence-index.md) · [Evidence PA2](management/evidence/pa2-evidence-index.md) · [Decision PA2](management/decisions/pa2-scope-decision.md) · [Jira board][board] |
| Thiết kế và review | [PA3 Design][pa3] · [Screen specs](design/pa3/screen-specifications.md) · [Design principles](design/pa3/design-patterns.md) · [Figma](https://www.figma.com/design/Ev67pGKl766yRwq4R7nu7G/DiDung-design?node-id=24-30405) · [PA3 Browser evidence](design/pa3/browser-evidence.md) |
| QA và tích hợp | [Handoff][qa-handoff] · [Test plan kỹ thuật][qa-plan] · [Catalog][qa-cases] · [Defects][qa-defects] · [Run sơ bộ][qa-remaining] · [CI main][ci-main] |
| Kỹ nghệ phần mềm và kiểm thử | [IEEE Computer Society SWEBOK][swebok] · [Agile Manifesto][agile] · [Scrum Guide][scrum] · [ISTQB CTFL v4.0.1][istqb] · [C4 Model][c4] · [OMG UML][uml] · [WCAG 2.2][wcag] · [Conventional Commits][conventional] |
| Nền tảng, dữ liệu và metadata | [Next.js Proxy][next-proxy] · [Supabase SSR][supabase-ssr] · [Supabase RLS][supabase-rls] · [Open-Meteo Weather][open-weather] · [Open-Meteo Air Quality][open-aq] · [Open-Meteo Single Runs][single-runs] · [AirNow EPA][airnow] · [MODIS][modis] · [CMR][cmr] · [IRD][ird] |

**Cách kiểm chứng bản tổng hợp.** Đọc trực tiếp PA0–PA4 và W2–W7, đối chiếu code với SHA, so hai bản xuất PA4, đọc hồ sơ QA/EDA và kiểm GET công khai. Số nhãn chính được đối chiếu trực tiếp từ Parquet/CSV. Google Docs trong phiên này không truy cập lại được qua web tool. Nội dung nghi vấn được kiểm trên bản PDF export từ phiên rà trước, lưu riêng khỏi PDF workspace. Lượt tổng hợp này không chạy lại toàn bộ suite, không xác minh Moodle và không đăng nhập vào production. Các trạng thái test có nguồn từ CI công khai hoặc hồ sơ thực thi được ghi tên. Bản tổng hợp không sửa code, báo cáo gốc, Jira hay deploy.

[pa0]: ../pa/PA0/10-PA0.pdf
[pa1]: ../pa/PA1/10-PA1.pdf
[pa2]: ../pa/PA2/10-PA2.pdf
[pa3]: ../pa/PA3/10-PA3.pdf
[pa4]: ../pa/PA4/10-PA4.pdf
[pa4-editable]: https://docs.google.com/document/d/1CMeGU2wBpRw5DwQc1rka08P59ONGcgq4y1z0GUK0pM8/edit
[main]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/a2558799fac406e04fd72baef29a4ebce6851573
[main-routes]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/a255879/src/app
[flood-branch]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/e71885926110f65c27b5a234acba823ace8b208f
[api-branch]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/ace946db55a409ef7b96933beab6cf66172d0784
[api-plan]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/ace946d/docs/test/ci-test-plan.md
[qa-branch]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/tree/4aa13ac76ab535d495889af7c3b434b62b2368a9
[qa-handoff]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/test/pa4-pa5-handoff.md
[qa-plan]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-03-pa4-use-case-testing/plan.md
[qa-cases]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-03-pa4-use-case-testing/test-cases.md
[qa-defects]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-03-pa4-use-case-testing/defects.md
[qa-remaining]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-03-pa4-use-case-testing/remaining-cases.md
[qa-manual]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/docs/specs/2026-12-06-pa4-manual-test-defects.md
[qa-saved]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/hooks/use-saved-locations.ts
[qa-forecast]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/app/api/air-quality/forecast/route.ts
[qa-env]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/hooks/use-environment.ts
[qa-alert]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/src/app/api/jobs/evaluate-alerts/route.ts
[qa-ci]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/blob/4aa13ac/.github/workflows/ci.yml
[ci-main]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/actions/runs/45027743948
[backend]: specs/2026-10-22-backend-schema.md
[pr1]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/1
[pr2]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/2
[pr3]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/3
[pr4]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/4
[pr5]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/5
[pr6]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/6
[pr7]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/7
[pr8]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/8
[pr9]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/9
[pr10]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/10
[pr11]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/11
[pr12]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/12
[pr13]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/13
[pr14]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/14
[pr15]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/15
[pr16]: https://github.com/entidy06/DiDung-Air-quality-assessment-service/pull/16
[board]: https://ntdat2428.atlassian.net/jira/software/projects/DID/boards/2
[did23]: https://ntdat2428.atlassian.net/browse/DID-23
[did24]: https://ntdat2428.atlassian.net/browse/DID-24
[did87]: https://ntdat2428.atlassian.net/browse/DID-87
[did99]: https://ntdat2428.atlassian.net/browse/DID-99
[did102]: https://ntdat2428.atlassian.net/browse/DID-102
[deploy]: https://didung-air-quality.vercel.app/
[next-release]: https://github.com/vercel/next.js/releases/tag/v16.5.0
[swebok]: https://www.computer.org/education/bodies-of-knowledge/software-engineering/topics
[agile]: https://agilemanifesto.org/principles.html
[scrum]: https://scrumguides.org/scrum-guide.html
[istqb]: https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf
[c4]: https://c4model.com/diagrams
[uml]: https://www.omg.org/spec/UML/2.5.1/
[wcag]: https://www.w3.org/TR/WCAG22/
[conventional]: https://www.conventionalcommits.org/en/v1.0.0/
[next-proxy]: https://nextjs.org/docs/app/api-reference/file-conventions/proxy
[supabase-ssr]: https://supabase.com/docs/guides/auth/server-side/creating-a-client?queryGroups=framework&framework=nextjs
[supabase-rls]: https://supabase.com/docs/guides/database/postgres/row-level-security
[open-weather]: https://open-meteo.com/en/docs
[open-aq]: https://open-meteo.com/en/docs/air-quality-api
[single-runs]: https://open-meteo.com/en/docs/single-runs-api
[airnow]: https://www.airnow.gov/aqi/aqi-basics/using-air-quality-index/
[modis]: https://www.earthdata.nasa.gov/s3fs-public/2025-04/MCDWD_VCDWD_UserGuide_RevE_04.22.25.pdf?VersionId=Po3vfVbnwG3mscki7ncvcRSCxpe0HY60#page=27
[nasadem]: https://portal.opentopography.org/datasetMetadata?otCollectionID=OT.032021.4326.2
[jrc]: https://global-surface-water.appspot.com/download
[cmr]: https://cmr.earthdata.nasa.gov/search/site/docs/search/api.html
[ird]: https://doi.org/10.23708/8Y16HU
[tide]: https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/11-2025/HCMC_TVHN_20251105.pdf
[flood-news]: https://tuoitre.vn/nld/bi-bom-tren-nhieu-tuyen-duong-trung-tam-tp-hcm-toi-cuoi-tuan-xe-chet-may-nuoc-tran-vao-quan-196251108192442568.htm
[parquet-viewer]: https://marketplace.visualstudio.com/items?itemName=lucien-martijn.parquet-visualizer
