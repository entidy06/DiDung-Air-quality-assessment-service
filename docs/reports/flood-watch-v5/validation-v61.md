# FloodNet V6.1 · Xếp thời điểm ngập tại TP.HCM, 16/12/2026

**Giữ V5.3 trên bản đồ.** Trong 17 ca báo ghi nhận, cả E4 học lại và nhánh mưa có xu hướng đều xếp đúng đoạn vào top 5% ở 17/17 ca. Nhưng khi cố định đoạn và giờ, cả hai chỉ đưa 2/17 ngày ngập vào top 10% ngày trong tháng. IFS đơn thuần có tỷ lệ ngày đứng trước thấp hơn khi cân đều theo đợt. Chưa thể kết luận mô hình dự báo được xác suất ngập.

[Giao thức trước chấm](../../specs/2026-12-15-flood-v61.md) · [Bằng chứng](evidence-v61.csv) · [URL, EXIF và SHA-256](sources-v61.csv) · [Từng ca](cases-v61.csv) · [Tổng hợp](summary-v61.csv) · [Shapley](explain-v61.csv) · [Thiếu dữ liệu](missing-v61.csv) · [Bản tin triều](bulletins-v61.csv) · [Manifest](manifest-v61.json).

## Kết quả hồi cứu

Tỷ lệ đối thủ đứng trước ca ngập, **thấp hơn tốt hơn**. Tính riêng từng ca, lấy trung bình trong đợt rồi trung bình 10 đợt. So với 25.681 đoạn cùng khung, 240 hoặc 248 khung cùng đoạn trong tháng, và 30 hoặc 31 ngày cùng đoạn cùng giờ. Đồng điểm chia đều thứ hạng kỳ vọng. Ba cột cuối đếm ca theo top, mỗi ca cùng trọng số; các số lẻ là credit khi đồng hạng hoặc cắt qua biên top.

| Mô hình | Đoạn | Khung trong tháng | Ngày cùng giờ | Top 5% đoạn /17 | Top 10% khung /17 | Top 10% ngày /17 |
|---|---:|---:|---:|---:|---:|---:|
| E4-8D gốc, 21 P | 2,13% | 27,39% | 46,68% | 13 | 4 | 1 |
| E4-refit, 40 P | 1,87% | 21,07% | 45,94% | 17 | 3 | 2 |
| trend, 40 P | 1,86% | 20,61% | 45,72% | 17 | 4 | 2 |
| static, 40 P | 2,41% | 50,00% | 50,00% | 15 | 1,70 | 1,70 |
| IFS, tổng mưa 3 giờ | 55,18% | 32,77% | 40,74% | 0,15 | 2 | 1,55 |
| V5.3 original_drop0 | 39,66% | 67,23% | 59,26% | 0 | 1,00 | 3,97 |

Mức cải thiện của `trend` so với E4 học lại chỉ 0,46 điểm phần trăm ở phép xếp khung. Cả bốn ca top 10% khung của `trend` đều thuộc tháng 9. Top 1/5/10% đoạn đạt 4/17, 17/17, 17/17. Không có bằng chứng đủ mạnh để chọn biến thể thắng. `rr` trong bảng tổng hợp là MRR, `mean_ahead` cân theo ca, `event_ahead` cân theo đợt. Với `trend`, tỷ lệ ngày đứng trước cân theo ca là **51,51%**, khác 45,72% cân theo đợt.

| Kỳ | Ca / đợt | trend: đoạn | Khung | Ngày cùng giờ | IFS: ngày cùng giờ |
|---|---:|---:|---:|---:|---:|
| 07/2026 | 1 / 1 | 1,47% | 23,08% | 73,33% | 0,00% |
| 08/2026 | 0 / 0 | — | — | — | — |
| 09/2026 | 6 / 5 | 1,65% | 11,13% | 32,76% | 32,41% |
| 10/2026 | 5 / 2 | 2,26% | 39,68% | 58,89% | 63,75% |
| 11/2026 | 5 / 2 | 2,18% | 24,02% | 51,15% | 58,91% |

Không tháng nào `trend` vượt cả static và IFS ở cả ba phép. Tháng 8 có đủ dự báo nhưng chưa có P đạt chuẩn; không diễn giải là không ngập. Ví dụ: Ung Văn Khiêm 10/09 18–21h đứng 272/25.681, khung 1/240 và ngày 1/30. Phạm Hữu Lầu 26/10 15–18h đứng 959/25.681 nhưng khung 130/248, ngày 30/31; IFS 0 mm. Không suy nguyên nhân từ mưa dự báo.

### Độ nhạy và giới hạn

- Trên 12 ca thuộc 8 đợt ở tên đường không có P lúc học, `trend` đạt 2,23% / 22,06% / 41,81%; IFS cùng giờ 33,66%. Đây không phải giữ nguyên vùng địa lý độc lập: các đoạn vẫn có thể góp vào học biểu diễn và nền.
- Bỏ lần lượt một đợt, tỷ lệ ngày đứng trước của `trend` dao động 40,31–50,80%; bỏ riêng 15/07 thì thứ tự hai mô hình đảo lại (42,65% so với IFS 45,27%). Đây là độ nhạy mô tả, không phải khoảng tin cậy. Nhóm EXIF đạt 54,93%, giờ tường thuật 41,26%; Thanh Niên 49,71%, Tuổi Trẻ 29,62%. Tập con chồng lấn.
- Bỏ hai mốc sát biên P09/P16: 2,00% / 22,00% / 43,16%. Bỏ P15 đối chiếu ảnh: 1,85% / 20,98% / 46,18%. Bỏ đoạn gộp có nhịp cầu: 1,79% / 24,33% / 45,08%. IFS vẫn xếp ngày tốt hơn trong cả ba kiểm tra.
- Chỉ học 28 P có giờ trực tiếp hoặc EXIF: `trend-timed` đạt 2,58% / 23,66% / 43,47%; `E4-refit-timed` đạt 2,33% / 23,15% / 41,57%. Giữ nguyên tập chấm. Che thêm độ ẩm đất ở toàn bộ kỳ chấm làm `trend` đạt 2,17% / 20,51% / 46,29%.
- 13/17 ca từ Thanh Niên, 4/17 từ Tuổi Trẻ; 14/17 lúc 15–21h, 8/17 trong một vùng có 5.043/25.681 đoạn. Chỉ 3/14 vùng và 4/8 khung có ca; không có hẻm. Trung vị chiều dài 12 đoạn có ca là 952 m, toàn mạng 121 m. Đoạn dài dễ được nhắc tên, dễ định vị và có nhiều cơ hội ngập một phần. Điểm tĩnh cao có thể phản ánh cách chọn mẫu. Không tính precision hay tỷ lệ báo động giả từ các đoạn không có báo cáo.

## Bằng chứng và dữ liệu

Đã khóa 45 hồ sơ trước chấm, nối `file` và `photo` với `file` trong bảng nguồn. 31 HTML và 84 ảnh, 44 ảnh có DateTimeOriginal. 17 khóa P trên 12 đoạn: 8 EXIF (giờ máy ảnh giả định ICT, không phải đồng hồ chuẩn), 9 giờ tường thuật. Bảy quan sát khô yếu, 10 thiếu vị trí, 5 thiếu giờ/ngày, 4 trùng, 2 bối cảnh. Trường trống là chưa xác định. Giờ gần 18h của P09 thuộc phía trước biên, không đổi thành 18h. Gộp ngày liền nhau để giảm đếm lặp, kể cả 25–26/11; không khẳng định cùng cơ chế thủy văn. Lịch này không phải lấy mẫu ngẫu nhiên hay kiểm định tiền cứu.

Đối chiếu đoạn OSM đã khóa theo giao lộ, tên đường duy nhất trong khu vực hoặc chiều dài ngập vượt nhánh ngắn. Không gán mặt cầu từ ảnh đường dưới cầu. P15 đối chiếu sạp rau, biển và trụ ở [ảnh giao lộ 26/10](https://thanhnien.vn/trieu-cuong-ngay-2610-nhieu-tuyen-duong-tphcm-ngap-nuoc-ngay-gio-tan-tam-185261026181858523.htm) với [ảnh 25/11](https://thanhnien.vn/tphcm-van-hanh-cong-ngan-trieu-10000-ti-dong-nhieu-diem-nong-khu-nam-het-ngap-nuoc-185261125183615731.htm). Không đếm lại ảnh ngày 25 trong tin ngày 26–27. Không chuyển P sang đường giao nếu thiếu xác nhận riêng. Ở [Lê Văn Thọ ngày 26/11](https://thanhnien.vn/mua-lon-o-tphcm-duong-nguyen-van-khoi-lai-ngap-hon-2-tieng-nuoc-chua-rut-het-18526112617173513.htm), chú thích 14:45 và ảnh 15:59:28 xác nhận hai khung trên cùng đoạn và cùng đợt.

**Dự báo.** 153 run [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) mới và 90 run V6.0 (02/04–30/06). [ECMWF IFS](https://open-meteo.com/en/docs/ecmwf-api), 06 UTC ngày trước, giả định trễ 6 giờ, chốt 00:00 ICT. Đây là giả định về tính sẵn có, không có nhật ký nhận tin hồi cứu. Kiểm lưới 16 ô nguồn, đơn vị và 36 giờ, lấy giờ kết thúc 01–24 ICT; 14 ô có đường. Đủ lịch sử và mưa cho 17.136 vùng–khung, tương ứng 31.433.544 đoạn–khung tiềm năng. Thiếu runoff cả 17.136; thiếu `soil_mean` 2.448 ở hai ô không có tín hiệu dương. Giữ mặt nạ thiếu. Có 5 P dự báo 0 mm. Không dùng lượng mưa thực đo sau cutoff.

**Thủy văn tách riêng.** 150 PDF của 153 ngày phát trước ngày đích, 148 bản qua kiểm tra Phú An và Nhà Bè, phát 08:30–09:29 ICT. Ba URL 01/08, 30/08, 04/09 trả 404; hai bản 23–24/08 không qua kiểm tra bốn cặp cực trị. Có 1.147/1.184 cặp đủ giờ và mực nước. Không điền từ bản tin phát sau cutoff. [Tám cống](https://thanhnien.vn/8-cong-ngan-trieu-dang-van-hanh-tai-khu-nam-tphcm-nam-o-dau-185261130003626262.htm) bắt đầu đợt đóng thử lúc 11:50 ngày 25/11. [Ghi nhận 05:00 ngày 29/11](https://thanhnien.vn/dong-cong-ngan-trieu-xuyen-2-dem-lien-tiep-loat-ron-ngap-phia-nam-tphcm-ra-sao-185261129121418046.htm) ngoài/trong cống (m): Phú Xuân 1,77/0,68; Tân Thuận 1,85/0,80; Mương Chuối 1,76/0,71. Đây là số liệu báo thuật lại sau cutoff. Trong V5.2, sáu cống lớn chưa rõ hệ tọa độ, hai cống nhỏ thiếu tọa độ; không nhầm Cầu Kinh quận 7 với Hóc Môn. 5.286 ứng viên trạm, 0 liên kết đã xác minh. Thiếu nhật ký van theo giờ và vùng bảo vệ nên chưa dùng nhánh 12D.

## Học và tái lập

Giữ riêng các tháng V6.0. Học 09–11/2025: 40 P, nền đều 25.681 × 728 gồm cả P. Dùng [nnPU](https://arxiv.org/abs/1703.00593) và quy tắc [V5.9](nnpu.md), π giả định 0,001. Sáu cấu hình × ba seed 17/29/43, 3.600 bước Adam. Monitor dùng lại P, không phải kiểm định. `static` chỉ có DAE 4D, `E4-refit` thêm PCA mưa 2D và thủy văn/giờ 2D đóng băng fold 11. `trend` thay riêng PCA mưa: 8 biến gốc, log1p của tổng, cực đại và bốn tích lũy 6/12/24/72h, hai chênh lệch `mưa_3h − trước_6h/2` và `2 × trước_6h − trước_12h`. Chuẩn hóa, bù trung bình, nối mặt nạ thiếu, fit SVD 2D trên 10.192 vùng–khung học. Không dùng kỳ chấm để fit. Điểm là logit trung bình ba seed. 85 dòng Shapley cho năm mô hình động, kiểm tra bốn nhóm cộng với nền bằng logit; hiệu ứng tương tác mưa × ẩm nằm trong nhóm thủy văn. Không giải thích như quan hệ nhân quả.

Trong `didung-flood-ml/`, dùng cache nguồn gốc `reports/flood-watch-v5/v61-sources/`, V5.5–6.0 và hai môi trường hiện có:

```sh
.venv/bin/python src/flood_weather_v61.py
OPENBLAS_NUM_THREADS=1 reports/flood-watch-v5/v58-runtime/bin/python src/flood_validate_v61.py
```

[Dự báo và bản tin](../../../didung-flood-ml/src/flood_weather_v61.py) · [Học và chấm](../../../didung-flood-ml/src/flood_validate_v61.py). Hai lượt khớp SHA-256 12/12 tệp trong `reports/flood-watch-v5/v61/`, gồm 459 dòng hạng, 891 dòng tổng hợp, trọng số, encoder, lịch học và manifest. Kiểm SHA 418 tệp nguồn mới. Nguồn ảnh, PDF, parquet và trọng số nghiên cứu lưu local. Tham chiếu: [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html), [log1p](https://numpy.org/doc/stable/reference/generated/numpy.log1p.html), [pandas merge](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html), [PyTorch Adam](https://docs.pytorch.org/docs/stable/generated/torch.optim.Adam.html), [Pillow EXIF](https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.getexif), [hiệu chỉnh](https://scikit-learn.org/stable/modules/calibration.html).

## Điều kiện chuyển sang xác suất

[Lịch 04–31/01/2027](sample-v60.csv) tái tạo trùng 448 lượt, 383 đoạn, mỗi vùng × khung có bốn lượt, một mỗi tuần. Xác suất chọn `1/(7 × số đoạn vùng)`, tổng trọng số nghịch đảo 5.752.544 đoạn–khung. Chưa thu lượt nào. Cần lưu giờ bắt đầu/kết thúc, phần đường quan sát, khoảng gián đoạn và lý do mất quan sát theo vùng, giờ, mưa; không loại im lặng hoặc thay lượt hỏng. Trọng số chọn không tự sửa được mất quan sát liên quan đến ngập. Nếu tăng mẫu nguy cơ cao, lưu xác suất chọn kết hợp.

Chưa xác minh kho camera lịch sử quan sát đủ toàn đoạn × 180 phút. Ngay cả [16:00](https://tuoitre.vn/du-an-ngan-trieu-10000-ti-hieu-qua-ra-sao-trong-dinh-trieu-cuong-ngay-25-11-100261125170422463.htm) và 17:08:26 cùng khô ở Phạm Hữu Lầu – 15B ngày 25/11 cũng không chứng minh khô suốt khung. Bảy ghi nhận khô yếu cũ và bảy mới đều chưa đủ. Không có nhãn âm chắc chắn, chưa nhận dạng được π hay cơ chế đưa tin, chưa có tập hiệu chỉnh và kiểm định đại diện tách đợt. `probability = null`, `cause = null`; giữ xếp hạng tương đối V5.3.
