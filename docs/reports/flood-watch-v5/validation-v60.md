# FloodNet V6.0 · Kiểm tra ngoài kỳ tại TP.HCM, 15/12/2026

**Chưa đạt điều kiện thay V5.3 hoặc công bố xác suất.** E4-8D đưa 5/5 ghi nhận vào top 10% đoạn đường, nhưng mô hình chỉ dùng thông tin tĩnh cũng đạt 5/5 và có hạng trung bình theo đợt tốt hơn. Cố định đoạn, chỉ 2/5 lọt top 10% khung trong tháng; giữ cả giờ trong ngày còn 1/5. Đây là xếp hạng trên các ca được đưa tin, không phải độ chính xác 100%.

[Giao thức trước khi chấm](../../specs/2026-12-15-flood-v60.md) · [Ghi nhận và mốc định vị](evidence-v60.csv) · [URL và SHA-256](sources-v60.csv) · [Hạng từng ca](cases-v60.csv) · [Tập con](summary-v60.csv) · [Đóng góp](explain-v60.csv) · [Manifest](manifest-v60.json).

## Ngoài kỳ huấn luyện

Giữ nguyên [V5.9](nnpu.md), fold 11 học 21 ca thuộc 8 đợt tháng 9–10/2025, không dùng tháng 11 để học lại. E4-8D (4 Spatial DAE, 2 Weather PCA, 2 Hydro/Time PCA), tanh 4 nút, trung bình logit của seed 17/29/43. π = 0,001 chỉ là giả định học. So với nhánh chỉ tĩnh đã học riêng, mưa IFS và V5.3 `original_drop0` (học 6 ca). Kiểm lại 190/190 cặp hạng và số đồng hạng tháng 11, gồm 4 mô hình xếp đoạn và 3 mô hình xếp thời gian, mỗi phép trên 19 ca.

Hai tháng mới có **5 ghi nhận chính, 4 đoạn, 2 vùng IFS, 3 đợt**. Tách theo ngày, đợt và bài gốc so với tập học. Mốc đường có thể lặp; báo chí và camera trích lại vẫn thiên lệch. Đã xem một số bài và kiểm tra khả dụng dữ liệu trước khi viết giao thức; khóa 7 dòng bằng chứng trước khi chấm. Đây là kiểm tra ngoài kỳ có chủ đích, không phải kiểm định tiền cứu độc lập đại diện cho toàn thành phố.

| Ngày, giờ ICT | Đoạn và bằng chứng | Hạng E4 / 25.681 | Hạng khung trong tháng | Hạng ngày cùng giờ |
|---|---|---:|---:|---:|
| 04/12/2025 17:30 | [Đặng Thùy Trâm, cuối đường gần công viên](https://tuoitre.vn/trieu-cuong-o-tp-hcm-den-hen-lai-len-vao-gio-tan-tam-20251130123021141.htm) | 657 | 3/248 | 2/31 |
| 05/12 17:19:32 | [Trần Xuân Soạn, ảnh biển Tân Mỹ, EXIF](https://thanhnien.vn/trieu-cuong-dat-dinh-toi-nay-512-nhieu-tuyen-duong-khu-nam-tphcm-ngap-nhu-song-185251205191802036.htm) | 29 | 27/248 | 9/31 |
| 05/12 18:00 | Phạm Hữu Lầu gần giao 15B, cùng bài, sát ranh khung | 2.076 | 229/248 | 25/31 |
| 11/06/2026 sau 21h | [Đặng Thùy Trâm, phần dài nối khu Bình Lợi đang thi công](https://tuoitre.vn/duong-dang-thuy-tram-ngap-tu-phia-ho-hao-cong-trinh-thanh-bay-sau-mua-20260611211343799.htm) | 772 | 84/240 | 14/30 |
| 15/06 18:08:56 | [42 Quốc Hương, đồng hồ camera UDI Maps](https://vietnamnet.vn/mua-lon-gio-tan-tam-o-tphcm-nhieu-nguoi-bat-luc-dat-xe-may-giua-bien-nuoc-2526146.html) | 489 | 14/240 | 8/30 |

Định vị theo mặt đường: mốc Tân Mỹ giao đúng một đoạn Trần Xuân Soạn, ba nhánh 15B giao cùng một đoạn Phạm Hữu Lầu. Ở Đặng Thùy Trâm, đoạn 1.068 m chứa các lối nối Bình Lợi; bài ngày 11/06 nói gần như toàn tuyến ngập, không có tọa độ điểm đo. Camera số 42 đã đối chiếu từ nghiên cứu trước, không lấy lại nhãn tháng 10. Chỉ một ảnh, không kiểm tra được sai lệch đồng hồ. Giữ riêng hai ca suy giờ: [Đinh Bộ Lĩnh – Nguyễn Xí](https://tuoitre.vn/tp-hcm-mua-dong-gio-tan-tam-nguoi-dan-chat-vat-nhich-tung-chut-tren-duong-dinh-bo-linh-20260611193318943.htm) hạng 593 và [R12 về Thủ Thiêm](https://tuoitre.vn/duong-ngap-sau-con-mua-lon-o-tp-hcm-nguoi-dan-vat-va-dat-xe-may-giua-dong-nuoc-20260616173941001.htm) hạng 22.966. Không tính giờ xử lý ảnh hay đăng bài là giờ chụp. Các tin trùng, thiếu mốc hoặc không rõ nhánh giao lộ không tăng số ca.

## So sánh đã khóa

Tỷ lệ đứng trước thấp hơn tốt hơn. Tính nửa số đối thủ đồng điểm, trung bình từng đợt rồi cân đều ba đợt (04–05/12, 11/06, 15–16/06). Top 10% cân từng ca, chia điểm kỳ vọng khi đồng hạng. Đối thủ chưa biết nhãn. So sánh thời gian chỉ là chẩn đoán hồi cứu.

| Mô hình | Đoạn đứng trước | Khung đứng trước | Ngày cùng giờ đứng trước | Top 10% đoạn |
|---|---:|---:|---:|---:|
| E4-8D | 2,83% | 24,91% | 35,21% | 5/5 |
| Chỉ tĩnh | 1,90% | 50,00% | 50,00% | 5/5 |
| IFS | 39,23% | 53,23% | 50,20% | 14,83% |
| V5.3 | 15,14% | 46,77% | 49,80% | 2/5 |

- E4 top 1/5/10% theo đoạn: 1/5, 4/5, 5/5. Ba ca trên hai tên đường chưa có P khi fit đều vào top 10%; các đường vẫn có thể đã vào nền. Ở cả tháng 12 và tháng 6, E4 xếp thời gian tốt hơn IFS nhưng xếp đoạn kém hơn chỉ tĩnh. Khác tháng 10/2025 đã xem, khi E4 thua IFS về xếp khung.
- Bỏ ca sát biên 18:00, tỷ lệ khung đứng trước giảm từ 24,91% xuống 15,28%. Chỉ dùng EXIF và đồng hồ camera còn hai ca, không ca nào lọt top 10% ngày cùng giờ. Cỡ mẫu quá nhỏ để suy ra độ ổn định. Đường Đặng Thùy Trâm đang [thay đổi hạ tầng](https://thanhnien.vn/tphcm-vi-sao-duong-dang-thuy-tram-van-ngap-du-dang-thi-cong-chong-ngap-185260611164028972.htm), OSM 01/06/2026 dùng hồi cứu tháng 12/2025 là giả định tĩnh.

### Kiểm tra độ nhạy bổ sung sau khi chấm

- D11 có giờ tường thuật nhưng vị trí suy từ phạm vi ngập và các đường nối. Nếu yêu cầu mốc điểm thay vì suy đoạn, bỏ D11 thì còn **4 ca, 2 đợt**. E4 đạt 4/4, 2/4 và 1/4 ở top 10% theo ba phép so. Tỷ lệ đoạn đứng trước của E4 là 2,74%, vẫn kém nhánh tĩnh 2,12%.
- Đặt riêng `forecast_runoff_sum_mm` của cả tháng 12 thành thiếu, giữ mô hình cố định rồi gọi lại `evaluate` cho D04, T05, P05. Hạng đoạn lần lượt là 505, 22, 1.977; hạng khung là 3, 26, 215. Cả ba ca gốc có runoff dự báo bằng 0. Mask thiếu khác giá trị 0; chưa biết hạng tháng 6 sẽ ra sao nếu có runoff thật.

## Dữ liệu, triều và giải thích

151 JSON [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api), 16 điểm nguồn, 14 vùng có đoạn; 31 ngày tháng 12 và 120 ngày từ 03/03 đến 30/06. Tái dùng lịch sử V5.5 cho tháng 12. Lấy giờ kết thúc 01–24 ICT từ chu kỳ 06 UTC ngày trước, giả định trễ 6 giờ, chốt 00:00 ICT. Không có nhật ký nhận thật cho hai tháng. Khớp lịch sử V5.5/5.8 trước khi mở rộng. Đủ mưa và lịch sử 90 ngày cho 6.832 vùng–khung, tương ứng 12.532.328 tổ hợp có thể ghép, chỉ chấm những lát cần so. Thiếu runoff 1.456/3.472 khung tháng 12 và toàn bộ 3.360 khung tháng 6; 8 trị số âm tháng 3 chỉ thuộc kỳ đệm, giữ bản gốc và đánh dấu thiếu. Hai vùng có độ ẩm toàn 0 nên thiếu 976 giá trị theo V5.8. Dùng mask của encoder đã khóa.

Rà 13 bài, 69 tệp ảnh (64 SHA riêng) và 6 PDF, lưu riêng ngoài Git. Đối chiếu bảng bằng `pdftotext -layout`. Bản tin Nam Bộ phát [03/12 lúc 09:02](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/12-2025/HCMC_TVHN_20251203.pdf) dự báo đỉnh chiều 04/12 Phú An và Nhà Bè cùng 1,62 m; [04/12 lúc 08:54](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2025/12-2025/HCMC_TVHN_20251204.pdf) dự báo 05/12 lúc 17h lần lượt 1,67 và 1,66 m. Ba bản tháng 6 có trong danh sách nguồn. [Bản tin 15/12/2026 số 349](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261215.pdf) phát 08:56, chỉ rà ngoại tuyến. Chưa có liên kết trạm–đoạn `verified` hay nhật ký van phù hợp. Không đưa triều trạm vào điểm hoặc kết luận nguyên nhân.

[Shapley](https://shap.readthedocs.io/en/latest/generated/shap.ExactExplainer.html) tính trực tiếp trên 16 tổ hợp, trung bình 24 thứ tự của bốn nhóm: tĩnh, mưa, thủy văn (kể cả tương tác mưa × đất và mask), giờ. Tách phần sin/cos qua phép chiếu PCA tuyến tính; nền là vector trung bình của scaler, phần giờ ở tâm PCA. Đây là giải thích theo một mốc, có tổ hợp giả định không tồn tại ngoài thực tế. Tổng khớp logit, không phải xác suất. Ví dụ Phạm Hữu Lầu: nền −8,73, tĩnh +1,91, mưa −1,46, thủy văn −0,11, giờ +0,11. IFS dự báo 0 mm nhưng đường được ghi nhận ngập; mô hình bỏ lỡ thời điểm dù xếp đoạn cao.

## Điều kiện hiệu chỉnh và chạy local

7 quan sát khô cũ không đủ 180 phút toàn đoạn. [FEDS](https://thongtinthoatnuoc.tphcm.gov.vn/) trả HTTP 403; [cổng dữ liệu](https://opendata.hochiminhcity.gov.vn/) và [giao thông](https://giaothong.hochiminhcity.gov.vn/) hết thời gian chờ. Chưa xác nhận kho lịch sử đáp ứng yêu cầu. `negative=0`, π thực chưa biết, `probability=null`, `cause=null`. Không dùng sigmoid, Brier, Log Loss hay tỷ lệ báo động giả từ P/U.

[Lịch đề xuất](sample-v60.csv) cho 04–31/01/2027: 448 lượt, 383 đoạn, seed 600. Mỗi tuần × vùng × khung chọn đều một ngày và một đoạn, xác suất chọn mỗi khóa `1/(7 × số đoạn vùng)`. Đây là thiết kế thử, chưa thu thập hay đặt lịch tự động. Lưu thời gian quan sát, độ phủ mặt đường và thời gian, nguồn, tình trạng mất quan sát, mã đợt, giờ nhận dự báo. Ngập một phần trong khung là 1; chỉ gán 0 khi xác nhận khô toàn đoạn đủ 180 phút. Thiếu bằng chứng giữ trống, không đổi mẫu theo điểm. Phân tích thiếu quan sát trước khi dùng trọng số nghịch xác suất chọn. Cần thêm mùa, đủ hai lớp và tách đợt học, [hiệu chỉnh](https://scikit-learn.org/stable/modules/calibration.html), kiểm định trước khi đánh giá xác suất.

Phát lại snapshot lưu ngày 15/12/2026 khung 06–09 và 09–12 ICT: 51.362 điểm hữu hạn, chỉ 5/14 vùng mỗi khung có đủ lịch sử 72h và phân vị. Không thay bản đồ hay ghi DB. `shadow.parquet` là kết quả nghiên cứu cố định, không phải dự báo hiện tại.

## Tái lập

Trong `didung-flood-ml/`, dùng kho đã lưu `reports/flood-watch-v5/v60-sources/`, V5.5–V5.9 và hai môi trường cũ. [Tạo bảng](../../../didung-flood-ml/src/flood_weather_v60.py) rồi [chấm điểm](../../../didung-flood-ml/src/flood_validate_v60.py):

```sh
.venv/bin/python src/flood_weather_v60.py
OPENBLAS_NUM_THREADS=1 reports/flood-watch-v5/v58-runtime/bin/python src/flood_validate_v60.py
```

Hai lượt khớp SHA-256 cả 7 đầu ra và manifest. Kho nguồn nằm ngoài Git; bản tải mới có thể khác byte, phải rà lại trước khi thay khóa. API đối chiếu: [ECMWF](https://open-meteo.com/en/docs/ecmwf-api), [Requests](https://requests.readthedocs.io/en/latest/user/quickstart/), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.rolling.html), [NumPy](https://numpy.org/doc/stable/reference/generated/numpy.load.html), [chọn mẫu](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.choice.html), [PyTorch 2.9](https://docs.pytorch.org/docs/2.9/generated/torch.nn.functional.linear.html), [Pillow EXIF](https://pillow.readthedocs.io/en/stable/reference/Image.html), [itertools](https://docs.python.org/3/library/itertools.html).
