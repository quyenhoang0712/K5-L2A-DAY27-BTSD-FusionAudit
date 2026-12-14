# Báo cáo cá nhân — Hồ Đăng Mạnh — 03092

## 1. Thông tin thành viên

- Họ tên: Hồ Đăng Mạnh
- MSSV: 03092
- Email: Chưa xác nhận
- Bí danh & vai trò trong nhóm: P4 – Trưởng QC

## 2. Phần việc phụ trách và đóng góp cụ thể

- Phụ trách Seq04, kiểm tra kích thước, LiDAR support và quyết định bàn giao.
- Đối chứng chiều dài Car trong khoảng 3–6 m.
- Ngưỡng no_support_frames = 3 và min_points = 10.
- Track 5 dài 9,50 m suốt 20 frame, vượt trần 6 m.
- Bằng chứng CVAT f7 do MJ hỗ trợ xác minh cho thấy cuboid dài thừa ở hai đầu cụm điểm.
- Track 90 có 0 điểm LiDAR hợp lệ trong 8 frame liên tiếp, từ f4 đến f11.
- Tại f7 có 37 điểm thô nhưng không còn điểm sau lọc.
- Điều chỉnh nhận định kỹ thuật: có điểm thô trong box không đủ chứng minh có vật thể thật; cần loại điểm mặt đất và kiểm cụm nổi.
- Đề xuất Rework đúng track bị lỗi, không quy lỗi track thành lỗi toàn camera.
- Phân biệt calibration và đồng bộ bằng độ lệch trên vật thể tĩnh và động; giữ Hold nếu thiếu bằng chứng.

Ghi chú: Nội dung tổng hợp theo phân công trong TEAM.md và bằng chứng QC chung. Việc trực tiếp thực hiện từng thao tác cần thành viên xác nhận; nhóm sử dụng AI hỗ trợ kiểm định theo sự cho phép của Coach.

## 3. Bằng chứng

- ket-qua/track_health_04.csv
- ket-qua/flags_04.csv
- ket-qua/check_report.md: Q06, Q07
- ket-qua/qc6.csv
- ket-qua/decision.md

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời đề xuất: Nghi lỗi đồng bộ thuộc SNS; chưa loại trừ PRC nếu phép ghép detection không đúng.

2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời đề xuất: Để kết quả QC Holdout phản ánh năng lực thật của bộ kiểm định đã khóa, không tối ưu theo dữ liệu kiểm tra.

3. **Cờ implied_speed báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời đề xuất: Có thể do ID Swap hoặc lỗi vị trí nhãn. Mở frame sau bước nhảy để kiểm cuboid, cụm điểm và ID của hai vật thể lân cận.

