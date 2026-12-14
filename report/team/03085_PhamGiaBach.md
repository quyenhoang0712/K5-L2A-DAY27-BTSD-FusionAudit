# Báo cáo cá nhân — Phạm Gia Bách — 03085

## 1. Thông tin thành viên

- Họ tên: Phạm Gia Bách
- MSSV: 03085
- Email: Chưa xác nhận
- Bí danh & vai trò trong nhóm: P2 – Người chạy lệnh và kiểm thử

## 2. Phần việc phụ trách và đóng góp cụ thể

- Phụ trách Seq02 và quy trình thực nghiệm Holdout Seq05.
- Đối chứng ngưỡng moving_px = 6 px và calib_deg = 0,5°.
- Seq02 có gap lớn nhất 4,48 px và residual trung vị theo frame lớn nhất 4,13 px.
- Bộ kiểm định không sinh cờ trên Seq02.
- Hai ảnh CVAT tại f10 cam03 và cam05 được dùng đối chứng; không thấy lỗi mới ở vùng quan sát rõ.
- Điều chỉnh nhận định kỹ thuật: không có cờ không đồng nghĩa dữ liệu sạch hoàn toàn. Seq02 vẫn Hold do thiếu độ phủ.
- Holdout chạy đúng một lần sau tag lock-d27 tại commit 95b68d4.
- Holdout phát hiện 7 cờ, quy về hai sự kiện calibration và ID Swap.
- Phân biệt calibration và đồng bộ bằng việc đối chiếu residual của nhóm xe đỗ và xe chạy theo thời gian.

Ghi chú: Nội dung tổng hợp theo phân công trong TEAM.md và bằng chứng QC chung. Việc trực tiếp thực hiện từng thao tác cần thành viên xác nhận; nhóm sử dụng AI hỗ trợ kiểm định theo sự cho phép của Coach.

## 3. Bằng chứng

- ket-qua/track_health_02.csv
- ket-qua/flags_02.csv
- ket-qua/flags_holdout.csv
- ket-qua/check_report.md
- Tag lock-d27 và checkpoint Holdout.

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời đề xuất: Nghi đồng bộ cảm biến (SNS). Cần đối chiếu timestamp và kiểm tra ghép vật thể để loại trừ PRC.

2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời đề xuất: Holdout phải độc lập với quá trình chọn ngưỡng, tránh data leakage và đánh giá quá lạc quan.

3. **Cờ implied_speed báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời đề xuất: Có thể do hoán đổi ID hoặc sai khoảng thời gian giữa hai frame. Kiểm timestamp bằng mã và mở một frame tại điểm nhảy để đối chiếu ID với cụm LiDAR.

