# DiDung FloodNet V5.7–V5.8 · 15/12/2026

**Đã có vector 12 chiều cho 34/34 ca ngập và 51.362 lượt đoạn–khung của hai khung Supabase Local.** Đủ đầu vào thí nghiệm PU ở V5.9. Chưa biết tỷ lệ ngập thực, chưa có mẫu khô trọn đoạn suốt 180 phút; chưa thể hiệu chỉnh xác suất.

## V5.7 · Nhãn và phạm vi địa lý

- TP.HCM cũ, 09–11/2025: **34 dương** trên 24 đoạn, 13 đợt; **18.695.734 chưa gán nhãn**, **0 âm xác nhận**. Giữ 7 quan sát khô riêng. 10 ca dương có giờ điểm để tính độ gần tâm, 9 có chiều dài báo nêu quy được về đoạn. Khoảng bất định về giờ không phải thời gian quan sát liên tục. Nguồn, vị trí và độ tin cậy nhãn lưu riêng.
- [Groundsource v2](https://doi.org/10.5281/zenodo.24553440) của Mayo và cộng sự (CC BY 4.0), MD5 khớp Zenodo. Theo điểm đại diện trong [GADM 4.1](https://gadm.org/license.html) trước sáp nhập: 10.816 bản ghi Việt Nam, **1.292 Nam Bộ** (19 tỉnh/thành), **695 TP.HCM**. Riêng kỳ nghiên cứu: 274 Nam Bộ, 75 TP.HCM, trong đó 26 loại `ROUTE`. Có 16/34 ca dương giao vùng cùng ngày. Không có giờ xác nhận; không cộng thêm ca hay coi là kiểm chứng độc lập.

## V5.8 · Kết quả học biểu diễn

Sai số tái tạo MSE trên biến chuẩn hóa có dữ liệu, thấp hơn tốt hơn **trong cùng hàng**. Hai lượt học đến hết tháng 9 và tháng 10, đánh giá tháng kế tiếp; không tách cùng đợt. Nhóm tĩnh học 20.451 đoạn, đánh giá 5.230 đoạn khác tên đường. Mỗi nhóm nén 4 chiều, phân 4 cụm trên PCA. AE và DAE dùng một lớp ẩn tanh, Adam 0,01, 80 epoch, seed 17; DAE thêm nhiễu chuẩn σ=0,2.

| Nhóm đánh giá | PCA | AE | DAE |
|---|---:|---:|---:|
| Thời tiết tháng 10 | **0,08284** | 0,08916 | 0,09076 |
| Thời tiết tháng 11 | **0,05008** | 0,05135 | 0,05350 |
| Địa hình và đường | 0,33568 | 0,33358 | **0,33157** |
| Thủy văn và giờ tháng 10 | **0,02896** | 0,08921 | 0,09658 |
| Thủy văn và giờ tháng 11 | **0,02268** | 0,02396 | 0,02690 |

**Ứng viên V5.9:** PCA thời tiết + DAE không gian + PCA thủy văn và giờ. Đây là kết quả tái tạo đầu vào, chưa đo khả năng dự báo ngập. Đối chứng với PCA cả ba nhóm và feature gốc. Tháng 11 đã xem, cần đợt mới để kiểm định độc lập.

- [Chronos-T5-tiny](https://huggingface.co/amazon/chronos-t5-tiny) đóng băng, EOS 256 chiều, lưu riêng hệ số tỷ lệ. Chuỗi IFS 72 giờ gồm 69 giờ trước và 3 giờ dự báo, có tại mốc chốt theo giả định trễ 6 giờ. 10.192 vùng–khung mưa, 8.736 độ ẩm đất (loại chuỗi toàn 0 ở hai vùng). 90 chuỗi 14 ngày đỉnh triều dự báo tại Phú An và Nhà Bè, chỉ khảo sát tại trạm vì chưa có liên kết xác minh.
- [AlphaEarth 2024](https://developers.google.com/earth-engine/datasets/catalog/GOOGLE_SATELLITE_EMBEDDING_V1_ANNUAL), [bản COG và cách giải mã](https://source.coop/tge-labs/aef) CC BY 4.0. Trung bình 64 chiều của pixel 10 m có tâm trong đệm 20 m, đủ **25.681/25.681 đoạn**. PCA 4 chiều giữ 75,93% phương sai tập học; tương quan tuyệt đối lớn nhất với tỷ lệ xây dựng trên tập giữ lại là 0,767. Dùng hồi cứu, chưa xác minh thời điểm từng ảnh có sẵn; OSM 2026 cũng là giả định tĩnh. The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind.

<details><summary>Tái lập và kiểm tra</summary>

Từ `didung-flood-ml/`, dùng dữ liệu V5.5–5.6 và kho tải local dưới `reports/flood-watch-v5/`: `v57-sources/groundsource.parquet`, `v58-sources/aef_index.parquet`, `v58-sources/chronos-t5-tiny/{config.json,generation_config.json,model.safetensors}` từ revision `29d808298f1a62493e7b9a5e08529d0d930fa189`. Mã SHA trọng số trùng [revision tháng 2/2025](https://huggingface.co/amazon/chronos-t5-tiny/tree/5a41e2955cdb6388412de8ebec9b8e0e9c7e52b4). AlphaEarth dùng tệp thưa, chỉ đọc 33 khối đã tải và kiểm hash; không dùng làm ảnh đầy đủ.

```sh
R=reports/flood-watch-v5/v58-runtime
.venv/bin/python -m venv "$R"
"$R/bin/python" -m pip install -r requirements-v58.txt
.venv/bin/python src/flood_pu_v57.py
.venv/bin/python src/flood_alpha_v58.py
"$R/bin/python" src/flood_chronos_v58.py
OPENBLAS_NUM_THREADS=1 "$R/bin/python" src/flood_embed_v58.py
```

`unlabeled_day(day)` loại khóa dương theo ngày; `vectors(keys, month)` ghép 12 chiều theo lô, chọn tháng 10 hoặc 11. Trường thiếu có cờ riêng, bù trung bình tập học. Snapshot 08:26 ICT 15/12/2026 chỉ có mưa và giờ, không tự bổ sung runoff, độ ẩm hoặc triều. Chạy lại trùng SHA-256 cả 33 tệp chung hai lần; đối chiếu [V5.7](manifest-v57.json), [V5.8](manifest-v58.json). Nguồn kỹ thuật: [Chronos](https://github.com/amazon-science/chronos-forecasting/blob/main/src/chronos/chronos.py), [PyTorch](https://docs.pytorch.org/docs/2.9/generated/torch.optim.Adam.html), [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.sjoin.html), [Rasterio](https://rasterio.readthedocs.io/en/stable/topics/windowed-rw.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html).
</details>
