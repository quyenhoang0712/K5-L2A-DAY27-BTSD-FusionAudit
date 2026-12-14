# Xưởng tính năng CVAT — BTSD Fusion Audit V4

## 1. Các tính năng đề xuất và triển khai

| Tính năng | Bằng chứng thực nghiệm | Giá trị |
|---|---|---|
| Camera Doctor + CUSUM | Seq01 cam03 lệch từ f8; Seq03 cam05 gap 9,67 px | Phát hiện điểm thay đổi, hỗ trợ phân biệt calibration và time-sync |
| Physics Validator | Seq03 Track 4/6, gia tốc biểu kiến 837,86–849,75 m/s² | Phát hiện bất thường động học và nghi vấn ID Swap |
| Audit Router | 240 ảnh camera Practice, ngân sách 30 lượt | Xếp ưu tiên kiểm tra và đề xuất phân bổ lượt mở ảnh |
| Event Aggregation | 4 cờ acceleration cùng một ID Swap | Gom cờ liên quan thành sự kiện để tránh đếm trùng |
| Interactive Dashboard | Tổng hợp cờ, camera, track và sự kiện | Hỗ trợ điều phối và quyết định QC |

## 2. Cách chạy lại trên Practice

Chạy trên bản sao chỉ chứa sequence 01–04, không đưa Holdout vào.

    python ket-qua/tinh-nang/fusion_audit/pipeline.py analyze --data data --acceleration 30
    python ket-qua/tinh-nang/fusion_audit/dashboard.py

## 3. So sánh trước và sau hiệu chỉnh trên Practice

| Chỉ số | Trước | Sau | Mức giảm |
|---|---:|---:|---:|
| Cờ acceleration | 280 | 4 | 98,57% |
| Sự kiện ứng viên | 89 | 8 | 91,01% |
| Lượt mở ảnh đề xuất | 24 | 10 | 58,33% |

So sánh giữa cấu hình acceleration 10 và 30 m/s².

Đây là mức giảm ứng viên và lượt đề xuất, không phải mức tăng
Precision, Recall hoặc số lượt mở ảnh thực tế tiết kiệm được.

## 4. Kiểm thử

- 44/44 automated tests PASS.
- Thời gian kiểm thử: 3,92 giây.
- Engine chính thức giữ nguyên sau lock-d27.
- Dashboard hỗ trợ quyết định, không tự sửa annotation.

## 5. Giới hạn

- Chưa có ground truth độc lập để tính Recall.
- Nearest-centre matching có thể ghép sai vật thể.
- Ground clearance phụ thuộc chất lượng ground proxy.
- CUSUM và regression cần đối chứng nguyên nhân.
- Chưa đo thời gian thao tác hoặc số click thực tế trước/sau.
- Không tuyên bố thay thế kiểm định trực quan.

## 6. Trình diễn

Demo dự kiến dưới 2 phút:
1. Xem tổng quan camera và sự kiện bất thường.
2. Mở nhóm cờ ID Swap.
3. Xem đề xuất lượt kiểm tra.
4. Giải thích giới hạn và quyết định Hold/Rework.
