# V5.8.6–8 · Đánh giá trước V5.9, 15/12/2026

**Đủ chạy thí nghiệm xếp hạng offline có điều kiện. Chưa đủ ước lượng xác suất.** Tăng từ 34 lên 40 khóa, nhưng chỉ thêm một đoạn, một tên đường và không thêm đợt dương cấp đoạn. 9/12/19 ca tháng 9/10/11 thuộc 3/5/5 nhóm; tháng 11 đã xem. Tách tháng không tách cùng đợt hoặc cùng bài. Cả hai fold đủ vector hữu hạn, scaler/encoder động học trước mốc chia. Không đưa dữ liệu chọn theo sự kiện vào nền PU.

## V5.8.6 · Vùng và nguồn

[Groundsource v2, CC BY 4.0](https://doi.org/10.5281/zenodo.24553440), tỉnh theo điểm đại diện [GADM 4.1](https://gadm.org/). Giữ đủ 1.292 UUID Nam Bộ, 1.287 tổ hợp WKB và khoảng ngày khác nhau. 09–11/2025: 274 hồ sơ, 272 sau gộp trùng chính xác ở 18 tỉnh/thành cũ. Không suy ra 272 đợt độc lập. 924 lượt vùng–ngày trên 70 ngày, 882 điểm–ngày tại 116 ô IFS. [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api): 7.392 khung 3 giờ; 488 lượt trùng lưới V5.5, khớp chu kỳ và lượng mưa. Chốt 00:00 ICT, chu kỳ 06 UTC hôm trước, trễ giả định 6 giờ. 9 lượt vùng–ngày dự báo 0 mm cả ngày. Điểm đại diện không đo mưa trên toàn vùng; ngày trong khoảng sự kiện không mặc nhiên ngập.

[40 khóa](labels-v588.csv) trên 25 đoạn, 24 tên đường, 31 bài, 21 ngày, 30 tổ hợp vùng–khung. Giữ 34 khóa cũ. Sàng lọc 202 hồ sơ yếu, nâng 5, thêm một quan sát khác trong cùng bài 20/11:

- [Trần Xuân Soạn 09/09, 16:30](https://tuoitre.vn/trieu-cuong-ket-hop-mua-gay-ngap-nguoi-dan-tp-hcm-bi-bom-gio-tan-tam-20250902103304037.htm) dưới cầu Tân Thuận 2; [Rạch Cùng 22/10](https://tuoitre.vn/plo/trieu-cuong-dang-cao-nguoi-dan-bi-bom-loi-ve-nha-trong-dem-109876998.htm), ảnh gốc EXIF 18:16:21.
- [Bùi Viện 04/11, khoảng 23:30](https://lifestyle.zingnews.vn/pho-tay-bui-vien-ngap-sau-mua-lon-o-tphcm-post1599949.html): theo nội dung, ảnh và ngày xuất bản, mở bài sai tháng. Không cộng ghi nhận sau nửa đêm có xung đột ngày. [Phạm Hữu Lầu 06/11](https://thanhnien.vn/hon-4-gio-song-cung-trieu-cuong-vuot-lich-su-tren-duong-pham-huu-lau-tphcm-185251106215624532.htm): giờ sau 18:00 suy từ diễn biến, đánh dấu `bounded`; ca trước 18:00 trùng khóa cũ.
- [20/11, Báo Tin tức](https://baotintuc.vn/tp-ho-chi-minh-trieu-cuong-dang-cao-nhieu-tuyen-duong-ngap-sau-post586335.html): D1 khu Era Town lúc 15:30, đoạn mô tả 500 m khớp [tim đường](https://www.openstreetmap.org/way/205341984) 497 m; Trần Xuân Soạn dưới cầu Tân Thuận 2 gần 17:00. Cùng bài, cùng nhóm triều 19–21/11.

## V5.8.7 · [Nhóm MIL](bags-v588.csv)

8 nhóm địa phương có bằng chứng ngập ít nhất một trong 2–4 đoạn cùng khung, tổng 21 thành viên. Giả định mặt đường trong phạm vi đã rà được mạng OSM biểu diễn. Ví dụ [Nguyễn Văn Khối 09/11 lúc 18:30](https://thanhnien.vn/tphcm-mua-lon-cuoi-tuan-duong-nguyen-van-khoi-ngap-hon-4-tieng-van-chua-rut-18525110919353676.htm): giữ cả bốn đoạn, không đoán hai đầu phạm vi 400 m. Nhãn chỉ ở cấp nhóm. Các khóa thành viên vẫn thuộc U. Không dùng nhóm để huấn luyện V5.9.

Rà 26 ROUTE TP.HCM: 7 giao vùng–ngày với P, 4 không ghép được đoạn, 2 giao nhóm địa phương, 13 chỉ là ứng viên. Cộng 3 nhóm địa phương thiếu giờ thành 16 nhóm chưa xác nhận, 1.160 thành viên. Không có khóa trùng giữa các nhóm xuất ra hoặc giao P. 18 UUID Nam Bộ giao ngày và hình học đoạn dương, không coi là nguồn độc lập. Không xác minh được URL gốc từ schema Groundsource. `weak-review.csv` lưu kết quả sàng lọc từng hồ sơ; chưa rà thủ công mọi bài. [Quy ước MIL](https://proceedings.mlr.press/v80/ilse18a.html).

## V5.8.8 · Class prior và sai lệch

40 P, 18.695.728 U, 0 Negative đủ 180 phút toàn đoạn. 7 ảnh EXIF, 21 giờ tường thuật, 12 suy ngữ cảnh. 8/40 dự báo 0 mm trong khung. 27/40 ca cùng một vùng chiếm 19,64% mạng; 28/40 ca lúc 15–21h; 2/40 ca ở đường có tên bắt đầu `hẻm ` dù chiếm 12.711/25.681 đoạn. Đây là chênh lệch ghi nhận, không phân tách được nguy cơ thực và thiên lệch đưa tin.

Nếu 40 ca đúng thì 0,000214% là cận dưới thực nghiệm theo khóa đơn, không phải π. Nếu cả 8 bag đúng và rời nhau, cận dưới là 48/18.695.768. Với π giả định 0,01 / 0,05 / 0,1 / 0,5 / 1 / 2%, tỷ lệ ca ngập phải được ghi nhận thành P tương ứng 2,140 / 0,428 / 0,214 / 0,0428 / 0,0214 / 0,0107%. Không thể phân biệt sáu giả định chỉ từ số tin.

Không có căn cứ xác suất được ghi nhận đồng đều (SCAR), cũng chưa đo được hằng số hay hàm chọn mẫu [SAR](https://proceedings.mlr.press/v94/bekker18a.html). [TIcE](https://dtai.cs.kuleuven.be/research/tice) thiếu cơ sở SCAR và miền gần thuần dương; [KM2](https://proceedings.mlr.press/v48/ramaswamy16.html) thiếu mẫu đại diện phân phối dương và điều kiện tách hỗn hợp. Không ép ra ước lượng điểm. Cần lấy mẫu độc lập theo đường, giờ và vùng, theo dõi toàn đoạn đủ 180 phút, ghi cả ngập lẫn khô và xác suất chọn mẫu.

## Tái lập

Từ `didung-flood-ml/`, chạy `.venv/bin/python src/flood_south_v586.py` rồi `.venv/bin/python src/flood_bags_v58.py`. Dùng cache cục bộ V5.5–8 và `v586-sources/` (70 JSON, 6 HTML, 1 JPEG). [Manifest](manifest-v588.json): chạy lại khớp SHA-256 hai bảng vùng và bảy bảng kiểm kê. Đối chiếu SHA V5.0/V5.3, mạng đoạn và đầu vào V5.5–8. API: [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.GeoSeries.union_all.html), [Shapely](https://shapely.readthedocs.io/en/stable/reference/shapely.intersection.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html), [Pillow](https://pillow.readthedocs.io/en/stable/reference/Image.html).
