# FloodNet V6.3 · Lưu dự báo hằng ngày, 16/12/2026

[Giao thức](../../specs/2026-12-16-flood-v63.md) · [Lệnh hằng ngày](../../../didung-flood-ml/src/flood_daily_v63.py) · [Khảo sát camera](../../../didung-flood-ml/src/flood_camera_v63.py) · [Nguồn và SHA-256](sources-v63.csv) · [Mực nước 8 cống](gates-v63.csv).

## Vận hành

Đã bật timer systemd người dùng tại máy khảo sát. Mỗi tối từ 19:10 đến 23:40 ICT kiểm tra ngày mai mỗi 30 phút. Hôm nay được kiểm tra lúc phút 10 mỗi giờ 00–18 và cả các lần 19:10, 19:40, 20:10, 20:40 nếu thiếu phiên. `Persistent=true` cho phép chạy bù khi phiên người dùng hoạt động trở lại; không đánh thức máy, không giả lập giờ nhận. Cần giữ nguyên đường dẫn và checkout chứa mã chạy. Kiểm tra lại tệp đã có, không tính lại hạng để thay phiên đầu. Dự báo và trạm lưu riêng, có thể thành công độc lập. Khi một phần lỗi, journal ghi lỗi và timer sẽ gọi lại ở mốc kế tiếp.

Từ gốc repo trên máy có cache, hai môi trường Python, `pdftotext` và systemd người dùng:

```sh
npm run flood:daily -- --prepare
npm run flood:daily
systemctl --user list-timers --all 'didung-flood-v63*'
journalctl --user -u "$(systemd-escape --path --template=didung-flood-v63@.service "$PWD")" -n 15 --no-pager
```

Cài trên máy khác sau khi chuẩn bị encoder, hoặc bật lại:

```sh
systemctl --user link "$PWD/scripts/didung-flood-v63@.service" "$PWD/scripts/didung-flood-v63@.timer"
systemctl --user enable --now "$(systemd-escape --path --template=didung-flood-v63@.timer "$PWD")"
```

Dừng lịch, giữ dữ liệu:

```sh
systemctl --user disable --now "$(systemd-escape --path --template=didung-flood-v63@.timer "$PWD")"
```

Gốc lưu `didung-flood-ml/reports/flood-watch-v5/`. [V6.2](survey-v62.md) đọc `v62/forecasts/<ngày>/` như trước. `v63/<ngày>/` lưu PDF, cực trị, vector trạm, thời điểm đọc xong PDF và tạo xong vector. Khi dùng cho khảo sát phải đối chiếu `available` và `start_ict > ready_ict` của **chính trạm**, không lấy giờ của Trend. Bản tin phát ngày trước không chứng minh đã nhận trước nửa đêm.

Ngày 16/12, dịch vụ đã kiểm lại phiên Trend 01:23:14 (179.767 điểm kịp 7 khung), không thay phiên. Lúc 08:03:44 đọc lại [bản tin lưu ngày phát 15/12](https://www.phongchonglutbaotphcm.gov.vn/phocadownload/2026/12-2026/HCMC_TVHN_20261215.pdf), tạo 16 vector, khớp cả 16 với phép chiếu hồi cứu, chỉ 10 kịp 5 khung từ 09:00. Chạy lại giữ SHA-256 hai phiên. Lượt này chưa kiểm chứng tải tự động ngày mai khi nguồn vừa phát.

## PCA triều chỉ theo trạm

Phú An và Nhà Bè, chia khung 3 giờ ICT. Trong 700 cặp kỳ 09–11/2025, loại 31 cặp phát trước hai ngày. Giữ 669 cặp phát ngày liền trước. Với mỗi loại cực trị chọn mốc dự báo gần giữa khung nhất trong ngày, đồng khoảng cách chọn mốc sớm. Dùng hai mực nước, hai độ lệch giờ có dấu (mốc trừ giữa khung), đỉnh cao nhất, đáy thấp nhất, số đỉnh và số đáy. Giá trị dự báo gần nhất không phải mực nước liên tục trong khung.

Chuẩn hóa và fit SVD không nhãn trên 1.392/1.456 trạm–khung kỳ học. Hai trục giữ 29,46% và 18,06% phương sai chuẩn hóa (tổng 47,53%). Đây là tỷ lệ phương sai, không phải độ chính xác ngập. Đóng băng rồi chiếu 2.384/2.464 trạm–khung 07–11/2026 và riêng 16/12. Tổng 3.776 vector, 144 khóa thiếu giữ trống cả hai chiều. Hai lượt chuẩn bị khớp manifest. `v63/encoder/tide.npz` lưu thứ tự biến, trung bình, độ lệch chuẩn, cơ sở PCA; `stations.parquet` giữ cả biến đầu vào. Không dùng vector vào Trend: 0 liên kết trạm–đoạn được xác minh trong dữ liệu đã khóa.

## Camera: khoanh vùng kiểm tra, chưa xác nhận độ phủ

[Sở KH&CN](https://dost.hochiminhcity.gov.vn/hoat-dong-so-khcn/gan-canh-bao-va-giam-sat-ngap-voi-van-hanh-do-thi-thong-minh) nêu 6 tên đường năm 2021, trùng chính xác 75 đoạn trên mạng nhưng 0 lượt đã chọn. Không suy góc nhìn từ tên đường. Trang WebGIS nêu trong bài không phân giải được tên miền khi rà. [Hướng dẫn giao thông](https://giaothong.hochiminhcity.gov.vn/Userguide) mô tả cập nhật ảnh và camera ngừng hoạt động; chưa thấy kho video lịch sử đủ 180 phút. [Nền tảng báo ngập](https://thongtinthoatnuoc.tphcm.gov.vn/) yêu cầu đăng nhập. [Cổng dữ liệu mở](https://opendata.hochiminhcity.gov.vn/search/type/dataset) không trả kết quả với từng từ khóa `ngập`, `camera`, `triều` tại thời điểm rà.

Khảo sát một lần bằng bản lưu [danh mục cộng đồng 10/12](https://github.com/MeoPaoo/camera-giao-thong-data/tree/4cc3cd58a6989e23448bc2560a0f90a815eaf01a), không kết nối luồng. Nguồn danh mục: Cổng giao thông, WME WazeVN của tranlong5252, [ghi công và điều khoản](https://github.com/MeoPaoo/camera-giao-thong-data/blob/4cc3cd58a6989e23448bc2560a0f90a815eaf01a/THIRD_PARTY_NOTICES.md), [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Tải `cameras.json` từ URL đã ghim trong bảng nguồn vào `v63-sources/`, chạy `didung-flood-ml/.venv/bin/python didung-flood-ml/src/flood_camera_v63.py`. Đo khoảng cách gần nhất và xa nhất từ điểm danh mục đến đường tâm đoạn ở EPSG:32648. `v63/camera/review.csv` có 96 cặp lượt–camera trong 200 m, thuộc 53 lượt. 794 ID, 783 tọa độ khác nhau, 68 ID có URL video.

Trong bán kính 50 m, 21 lượt có ít nhất một điểm của đoạn ở gần, 4 lượt có cả đường tâm trong bán kính một camera: V098, V280, V297, V370. Chỉ V280 có URL video trong nhóm này, nhưng danh mục gắn camera ở Bến Lức, Long An cũ. Cần rà biên địa bàn. V151 có cầu, V232 có tên đường khác tên camera. Không có lượt nào đã chứng minh đúng mặt đường, góc nhìn và video liên tục; giữ cả 448 lượt trong mẫu, không thay bằng điểm thuận tiện.

## Mực nước cống: chỉ đối chiếu sau sự kiện

24 khóa cống–giờ thuộc 4 thời điểm. [Cổng Thông tin Chính phủ](https://tphcm.chinhphu.vn/cong-ngan-trieu-van-hanh-lien-hoan-nhieu-tuyen-duong-tphcm-kho-rao-101261125205827072.htm) đăng [bảng 8 cống](https://tphcm.cdnchinhphu.vn/334895287454388224/2026/11/25/bang-kiem-soat-1795614638102144786463.jpg) lúc 15:00 và 16:30 ngày 25/11. [Thanh Niên](https://thanhnien.vn/dong-cong-ngan-trieu-xuyen-2-dem-lien-tiep-loat-ron-ngap-phia-nam-tphcm-ra-sao-185261129121418046.htm) nêu thêm số liệu 16:30 ngày 28/11 và 05:00 ngày 29/11. 19/19 cặp đủ hai phía khớp hiệu ngoài trừ trong; 5 dòng chỉ biết chênh lệch. Bến Nghé lúc 16:30 dùng 1,80 và −0,10 m theo bảng; con số 1,00 m ngoài cống trong bài `tn26` không khớp chênh lệch 1,90 m.

[SGGP](https://dttc.sggp.org.vn/van-hanh-thu-nghiem-cac-cong-ngan-trieu-nhieu-vi-tri-chua-khep-kin-gay-ngap-cuc-bo-post139646.html) nêu chu kỳ báo cáo 15–30 phút. [HĐND](https://hdnd.hochiminhcity.gov.vn/tin-tuc/tin-tong-hop/tphcm-van-hanh-he-thong-ngan-trieu-sau-10-nam-cho-doi) nêu 29 điểm quan trắc, `sggp19` nêu 19 điểm cho 6 cống; chưa rõ cùng phạm vi. Các mốc 11:30, 11:40, 11:50 có thể là các bước khác nhau. Chưa có nhật ký trạng thái từng van hoặc vùng bảo vệ xác minh. Không suy thời lượng đóng van, mức nước mặt đường, nhãn khô hay nguyên nhân ngập. Chưa đủ điều kiện hiệu chỉnh xác suất.

Tài liệu kỹ thuật: [systemd timer](https://github.com/systemd/systemd/blob/main/man/systemd.timer.xml), [unit](https://github.com/systemd/systemd/blob/main/man/systemd.unit.xml), [Open-Meteo](https://open-meteo.com/en/docs/single-runs-api), [Requests](https://requests.readthedocs.io/en/latest/user/quickstart/), [Python](https://docs.python.org/3.12/library/subprocess.html), [NumPy SVD](https://numpy.org/doc/stable/reference/generated/numpy.linalg.svd.html), [pandas](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.to_parquet.html), [GeoPandas](https://geopandas.org/en/stable/docs/reference/api/geopandas.points_from_xy.html), [Shapely](https://shapely.readthedocs.io/en/stable/reference/shapely.hausdorff_distance.html).
