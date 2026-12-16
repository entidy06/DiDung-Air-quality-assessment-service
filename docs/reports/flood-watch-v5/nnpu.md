# V5.9 · Xếp hạng PU hồi cứu tại TP.HCM

[Quyết định cuối V5.8](regional-pu.md) · [Mã chạy](../../../didung-flood-ml/src/flood_nnpu_v59.py) · [Tổng hợp](summary-v59.csv) · [Manifest](manifest-v59.json).

## Thiết kế

Chỉ nghiên cứu ngoại tuyến. Học tháng 9 (9 ca, 3 đợt), đánh giá tháng 10 (12 ca, 5 đợt); học tháng 9–10 (21 ca, 8 đợt), đánh giá tháng 11 (19 ca, 5 đợt). Không dùng tháng đánh giá để chọn epoch. Tháng 11 đã được xem từ các vòng trước. Mỗi ca so trong 25.681 đoạn cùng khung. V5.0 và V5.3 dùng trọng số gốc học trên 6 ca trước tháng 11, khác cả tập học lẫn thuật toán; đối chiếu lại đủ 5 ca benchmark gốc. Không quy toàn bộ chênh lệch cho PU.

- **5.9.1–2**: đầu ra logit, logistic tuyến tính hoặc tanh 4, 8, 8–4, dropout 0/20%. [Rủi ro nnPU](https://arxiv.org/abs/1703.00593) chia cho π để ổn định thang gradient: `mean_P softplus(-f) + max(0, mean_nền softplus(f)/π − mean_P softplus(f)) + 0,005 ΣW²`. Cắt trực tiếp tại 0, không bước đảo gradient. Dùng cùng mục tiêu cho logistic. Bias cuối khởi tạo `logit(π)`. Xếp theo logit trung bình ba seed 17/29/43. Không xuất xác suất.
- Mỗi bước dùng mọi P tập học và 2.048 mẫu có hoàn lại, đều theo đoạn và khung trước mốc chia, **bao gồm cả P** trong quần thể. Không lấy mẫu theo tin, không coi U là khô. Chuẩn hóa trên 32.768 lượt nền lịch sử, điền thiếu bằng trung bình tập fit; E0 và phần động E8 kèm mask. Adam 0,02; tối đa 200 bước, mỗi 5 bước kiểm mục tiêu trên cùng P và 8.192 lượt nền cố định khác seed, dừng sau 25 bước không giảm 0,0001. Đây là tiêu chí hội tụ nội bộ, không phải validation độc lập.
- **5.9.3**: E0 đặc trưng gốc, E1 PCA, E2 AE, E3 DAE, E4 Spatial DAE + Weather PCA + Hydro/Time PCA. E4 4/6/8/12D lần lượt lấy 2+1+1, 2+2+2, 4+2+2 và 4+4+4 chiều đầu. Các chiều DAE không được sắp theo phương sai. E5 thay Weather bằng Chronos mưa PCA 4D và scale; E6 thay Spatial bằng AlphaEarth PCA 4D; E7 thay cả hai; E8 ghép đặc trưng thủ công với cả hai. Encoder V5.8 đóng băng. Không dùng giờ quan sát, nguồn tin, nhãn nhóm, station chưa xác minh hoặc Groundsource làm đầu vào.
- **5.9.4**: π tham chiếu 0,1% chỉ là giả định. Dải 0,01–2%; bỏ thời gian suy từ ngữ cảnh (`timed`); loại 5.230 đoạn theo tên khỏi cả P, nền và fit encoder tĩnh (`heldout_roads`), vẫn xếp trên toàn mạng. Nhóm báo cáo `unseen` chỉ loại tên từng có P trước tháng đánh giá, có thể đã thấy trong nền. Không đồng nhất hai phép đo.

## Chỉ số

`event_ahead`: tỷ lệ đoạn đứng trước ca ngập, trung bình theo từng đợt rồi lấy trung bình đều giữa các đợt, thấp hơn tốt hơn. `mean_ahead` cân đều mỗi ca. Đồng điểm tính nửa nhóm còn lại; MRR và Recall@Top 1/5/10% lấy kỳ vọng khi phá hòa ngẫu nhiên. Recall chỉ tính trên **ca được ghi nhận**; xếp đúng top 10% không chứng minh 90% đoạn còn lại khô.

| Mô hình | Tháng 10: đứng trước / top 10% | Tháng 11: đứng trước / top 10% |
|---|---:|---:|
| IFS | 55,17% / 8,89% | 65,03% / 2,67% |
| V5.0 | — | 46,93% / 2 trên 19 |
| V5.3 | — | 44,44% / 2 trên 19 |
| Logistic PU E4 12D | 38,89% / 4 trên 12 | 27,92% / 12 trên 19 |
| nnPU E4 12D, 4 nút | 26,47% / 6 trên 12 | 11,41% / 9 trên 19 |
| nnPU E0, 4 nút | 34,18% / 8 trên 12 | 13,14% / 14 trên 19 |
| nnPU E4 8D, 4 nút | 19,86% / 8 trên 12 | 5,34% / 16 trên 19 |
| nnPU E5 Chronos, 4 nút | 18,24% / 6 trên 12 | 6,22% / 15 trên 19 |
| nnPU chỉ Spatial DAE | 26,33% / 8 trên 12 | 6,06% / 17 trên 19 |
| nnPU chỉ 4 chiều động E4 8D | 48,80% / 2,07% | 51,74% / 3,62% |
| nnPU với 3 đặc trưng V5.3 | 36,96% / 3 trên 12 | 42,95% / 3 trên 19 |

**Đánh giá độ bền.** 47 cấu hình mỗi fold × 3 seed, 282 lượt học, 54.995 bước. E4 8D, tanh 4 nút (41 tham số) là ứng viên kiểm tra tiếp, chọn sau khi xem kết quả. Tháng 11 có 7/19 ca top 1%, 15/19 top 5%, 16/19 top 10%. E4 12D với 8–4 nút và dropout 20% cũng đạt 16/19 và chỉ 4,29% đứng trước theo đợt, nhưng tháng 10 là 38,32%, kém 8D. Không kết luận mô hình thắng từ tháng 11.

- E4 8D qua sáu giả định π: 7–8/12 và 16–17/19 vào top 10%. Tách seed ở π tham chiếu: 7–8/12 và 15–17/19. Độ ổn định thứ hạng không xác nhận giá trị π.
- Tên chưa có P trong tập học: 6/10 và 11/14. Loại hẳn đường giữ lại khỏi quá trình học: 0/2 tháng 10, 5/5 tháng 11, quá ít để kết luận. Bỏ cả khi học lẫn đánh giá các ca suy giờ: 3/4 tháng 10 (một đợt), 13/15 tháng 11 (bốn đợt).
- Kiểm tra bổ sung sau khi xem kết quả: chỉ đặc trưng tĩnh đã đạt 17/19 tháng 11. Chỉ nhánh động phân biệt được tối đa 14 vùng trong cùng khung. Điểm cao khi xếp đường chưa chứng minh dự báo được lúc nào ngập. Có thể đang tái hiện cả mức phơi nhiễm và sở thích chọn địa điểm của báo chí.

## Kiểm tra thời gian trên cùng đoạn

[Hạng thời gian](temporal-v59.csv) là kiểm tra bổ sung hồi cứu, không dùng để huấn luyện hay quyết định tại giờ chốt. Cố định đoạn, xếp khung ngập với 248/240 khung tháng 10/11, rồi so riêng cùng giờ mỗi ngày để giảm ảnh hưởng giờ cao điểm. Các khung khác vẫn chưa biết nhãn. Tỷ lệ khung đứng trước trung bình theo đợt, càng thấp càng tốt:

| Mô hình | Cả tháng 10 / 11 | Cùng giờ tháng 10 / 11 |
|---|---:|---:|
| Chỉ tĩnh | 50% / 50% | 50% / 50% |
| Mưa IFS | 23,85% / 27,87% | 40,58% / 27,59% |
| E4 8D | 30,83% / 22,30% | 36,63% / 28,41% |
| E4 12D | 21,43% / 37,53% | 30,47% / 35,37% |
| E5 Chronos | 17,60% / 44,00% | 32,03% / 56,03% |

**Kết luận:** E4 8D có tín hiệu thời gian nhưng chưa vượt IFS nhất quán. Tháng 11 chỉ 5/19 ca lọt top 10% khung của chính đoạn đó; cùng giờ chỉ 3/19. Đợt triều 05–08/11 có 50,57% ngày cùng giờ đứng trước. Ưu tiên kiểm chứng độc lập E4 8D, chỉ tĩnh và IFS trên cùng mẫu đường–giờ, bổ sung liên kết triều có kiểm chứng. Không thay V5.3 trên bản đồ, không suy nguyên nhân hay hiệu chỉnh xác suất. Rủi ro còn lại: tháng đã xem, ít đợt, tin thiên lệch, OSM hồi cứu và thời điểm sẵn có của AlphaEarth.

## Tái lập

Từ `didung-flood-ml/`: `OPENBLAS_NUM_THREADS=1 reports/flood-watch-v5/v58-runtime/bin/python src/flood_nnpu_v59.py`. Môi trường V5.8 CPU. Kết quả ở `reports/flood-watch-v5/v59/`: scaler và trọng số `weights.npz`, lịch sử mỗi 5 bước `epochs.csv`, hạng từng ca `cases.csv`, tổng hợp `summary.csv`. Chạy lại sau khi bổ sung kiểm tra thời gian, SHA-256 cả bốn tệp khớp. API: [PyTorch Linear](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Linear.html), [Softplus](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.softplus.html), [Dropout](https://docs.pytorch.org/docs/2.9/generated/torch.nn.Dropout.html), [Adam](https://docs.pytorch.org/docs/2.9/generated/torch.optim.Adam.html), [NumPy RNG](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.integers.html).
