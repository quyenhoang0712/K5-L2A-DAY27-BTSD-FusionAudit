# Báo cáo cá nhân — Hoàng Quang Quyền — 03082

## 1. Thông tin thành viên

- Họ tên: Hoàng Quang Quyền
- MSSV: 03082
- Email: Chưa xác nhận
- Bí danh & vai trò trong nhóm: P1 – Trưởng guideline và thuật toán

## 2. Phần việc phụ trách và đóng góp cụ thể

- Phụ trách Seq03, xây dựng ngưỡng và mở rộng bộ kiểm định.
- Ngưỡng moving_px = 6 px; moving_speed_ms = 1 m/s; yaw_jump_deg = 120°; v_max_car_ms = 50 m/s.
- Seq03 cam05 có gap trung vị 9,67 px tại f0–9, giảm còn 2,42 px tại f10–19.
- Track 2 đảo yaw 180° tại f5→6.
- Track 4 và 6 có tốc độ biểu kiến 84,46 và 84,44 m/s. Ghép chéo chỉ lệch 0,099 và 0,061 m.
- Kết quả CVAT do MJ hỗ trợ xác minh cho thấy hai ID đổi chéo giữa hai cụm LiDAR.
- Điều chỉnh nhận định kỹ thuật: tốc độ bất thường không phải xe chạy nhanh thật mà phù hợp với ID Swap.
- Bốn cờ acceleration bổ sung cùng liên quan sự kiện này, không tính thành bốn lỗi độc lập.
- Phân biệt calibration và đồng bộ: nếu cả xe đỗ và xe chạy lệch, ưu tiên kiểm extrinsic; nếu chủ yếu xe chạy lệch, kiểm timestamp và association.

Ghi chú: Nội dung tổng hợp theo phân công trong TEAM.md và bằng chứng QC chung. Việc trực tiếp thực hiện từng thao tác cần thành viên xác nhận; nhóm sử dụng AI hỗ trợ kiểm định theo sự cho phép của Coach.

## 3. Bằng chứng

- ket-qua/thresholds.yaml
- ket-qua/track_health_03.csv
- ket-qua/flags_03.csv
- ket-qua/check_report.md: Q03, Q04, Q05a, Q05b
- scripts/fusion_checks_l2.py
- ket-qua/tinh-nang/fusion_audit/

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời đề xuất: Nghi lỗi đồng bộ thời gian (SNS), nhưng cần loại trừ lỗi association thuộc PRC trước khi kết luận.

2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời đề xuất: Khóa ngưỡng để tránh điều chỉnh thuật toán theo Holdout, bảo đảm đánh giá khả năng tổng quát hóa.

3. **Cờ implied_speed báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời đề xuất: Có thể là ID Swap hoặc sai tọa độ cuboid. Mở frame sau bước nhảy, kiểm hai cụm LiDAR và đối chiếu ID với frame trước đã có.

