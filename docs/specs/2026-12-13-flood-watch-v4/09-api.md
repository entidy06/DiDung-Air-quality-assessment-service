# 09 · API dự báo theo tên đường và tọa độ

[Tổng quan](../2026-12-13-flood-watch-v4.md) · V4.1 đã duyệt · [Bản vẽ](preview.html)

## Hợp đồng GET /api/map/flood

Dùng cùng cơ chế xác thực với [API bản đồ AQI](../../../src/app/api/map/snapshot/route.ts). Nhận `window=current|next|tomorrow`, mặc định current. Máy chủ chọn khung đang diễn ra, khung ba giờ kế hoặc ngày mai theo UTC+7. Không nhận tọa độ cá nhân. Chỉ trả lần chốt published mới nhất đúng khoảng hiệu lực và phiên quy tắc được bật. Đọc tất cả địa điểm trong một lần tải phía web.

Kết quả là [GeoJSON FeatureCollection](https://www.rfc-editor.org/rfc/rfc7946) với thành viên bổ sung meta. Hình học dùng WGS84 **[kinh độ, vĩ độ]**. Mỗi feature có ID duy nhất, tên, phạm vi, điểm neo và dữ liệu đã tính. Với đoạn đường, anchor dùng để đặt nhãn, geometry dùng để tô đường. Thiếu hình học đã rà thì chỉ đếm trong danh sách chờ, không tạo ghim. Không bao giờ dùng [0,0] thay số thiếu.

### Ví dụ rút gọn còn hai vị trí

Minh họa cấu trúc dữ liệu, **không phải dự báo thật**. Tọa độ lấy từ [các nút OSM đã đối chiếu](01-sites.md), đường trong ví dụ đã giản lược để dễ đọc. Hệ thống thật phải lấy toàn bộ chuỗi đã rà. Trạm gắn với T2, ngưỡng, mưa và nguy cơ chỉ là giả định minh họa. Giá trị trạm tham chiếu [bảng kết quả V2](../../reports/tide-d1-v2/final/predictions.csv).

```json
{
  "type": "FeatureCollection",
  "meta": {
    "mode": "illustration",
    "window": "tomorrow",
    "run_id": "example-day",
    "decision_at": "2026-11-09T12:00:00+07:00",
    "valid_from": "2026-11-10T00:00:00+07:00",
    "valid_to": "2026-11-11T00:00:00+07:00",
    "rules_version": "4.1",
    "status": "ready",
    "coverage": {"catalog": 2, "mapped": 2, "flagged": 2, "unknown": 0, "unlocated": 0},
    "sources": ["Open-Meteo IFS", "Bản tin thủy văn", "OpenStreetMap contributors"]
  },
  "features": [
    {
      "type": "Feature",
      "id": "R3",
      "geometry": {"type": "Point", "coordinates": [106.7319535, 10.7307983]},
      "properties": {
        "street_name": "Huỳnh Tấn Phát",
        "display_name": "Huỳnh Tấn Phát – Phú Thuận",
        "longitude": 106.7319535, "latitude": 10.7307983,
        "result": "rain", "rain_flag": true, "tide_flag": null,
        "rain_max_3h_mm": 18, "p90_mm": 14, "rain_windows": ["15:00–18:00"],
        "station_id": null, "tide_basis": "none",
        "reason_codes": ["RAIN_P90", "NO_STATION_LINK"]
      }
    },
    {
      "type": "Feature",
      "id": "T2",
      "geometry": {
        "type": "LineString",
        "coordinates": [
          [106.7158332,10.7518694], [106.7170129,10.7518712],
          [106.7179057,10.7521197], [106.7195904,10.7531600],
          [106.7203638,10.7541008], [106.7208779,10.7549852],
          [106.7212772,10.7558794]
        ]
      },
      "properties": {
        "street_name": "Trần Xuân Soạn",
        "display_name": "Trần Xuân Soạn · Lâm Văn Bền – Huỳnh Tấn Phát",
        "from_name": "Lâm Văn Bền", "to_name": "Huỳnh Tấn Phát",
        "longitude": 106.7195904, "latitude": 10.7531600,
        "result": "both", "rain_flag": true, "tide_flag": true,
        "rain_max_3h_mm": 18, "p90_mm": 14, "rain_windows": ["15:00–18:00"],
        "station_id": "nha_be", "tide_basis": "official_peak",
        "raw_daily_max_m": 1.57, "ridge_daily_max_m": 1.57340875,
        "model": "v2-ridge-100", "reason_codes": ["RAIN_P90","LINKED_PEAK_BD_II"]
      }
    }
  ]
}
```

## Ràng buộc đầu ra

- `meta` dùng chung cho mọi feature cùng hạn. Thực tế luôn có mode live, phiên, trạng thái, mốc hiệu lực, số đã rà, số không đủ dữ liệu, số chưa định vị, số chưa đạt, nguồn và các cảnh báo địa bàn chính thức đã đối chiếu. Không trả ví dụ khi thiếu dữ liệu thật. Bản thử dùng gói minh họa riêng.
- Các trường chi tiết đầy đủ gồm phiên địa điểm, mã vùng, thông tin giờ nguồn, các khung mưa và số giờ hợp lệ, danh sách trạm kèm các đỉnh gốc có giờ, nguồn có liên kết, trạng thái V2 và lý do. Với current hoặc next, trả tổng mưa khung bằng `rain_3h_mm` và để số cực đại ngày của model trống. Không gán giờ đỉnh cho Ridge. Nếu có nhiều trạm, nêu rõ trạm tạo tín hiệu.
- Trả feature cho rain, tide, both và advisory đúng phạm vi. Số địa điểm duy nhất là số ID được vẽ. Nếu kết quả bị loại do hình học, ghi nguyên nhân và đếm thiếu định vị. Danh sách chờ chỉ gồm mã, tên và lý do. Không trả tọa độ suy đoán.
- 200 với danh sách rỗng và trạng thái ready khi đã đánh giá đầy đủ nhưng chưa có tín hiệu. partial khi thiếu một phần, pending khi ngày mai chưa đến giờ chốt, unavailable khi không có phiên hợp lệ. 400 nếu window sai, 401 nếu chưa đăng nhập, 503 khi DB lỗi. Không cache chia sẻ giữa người dùng, không lộ lỗi nội bộ. Ghi rõ “chưa có dữ liệu” nếu nguồn thiếu.
- Bản đồ đọc geometry từ feature. Danh sách và khung chi tiết tra dữ liệu gốc theo ID, tránh mất các trường lồng nhau qua sự kiện Mapbox. Chọn một đoạn thì đưa cả đoạn vào khung nhìn. Không phát sinh request theo từng ghim.
- **Nghiệm thu** — Kiểm tra được tên, tọa độ và thời hạn từ phản hồi mà không gọi dịch vụ tra tên ngược. Truy ra một điểm và một đoạn từ ID nguồn tới UI. Khi không có dữ liệu thật đủ điều kiện, ghi nhận giới hạn và chỉ trình diễn bằng ví dụ tách biệt.
