# Báo cáo cá nhân — Hoàng Kim Chi — 03172

## 1. Thông tin thành viên

- Họ tên: Hoàng Kim Chi
- MSSV: 03172
- Email: Chưa xác nhận
- Bí danh & vai trò trong nhóm: P3 – Trưởng nhật ký và điều phối

## 2. Phần việc phụ trách và đóng góp cụ thể

- Phụ trách Seq01, tổng hợp nhật ký, báo cáo nhóm và nội dung thuyết trình.
- Đối chứng calib_min_frames = 3 và size_cv = 0,05.
- Seq01 cam03: extrinsic đổi 0,90° tại f7→8; residual tăng từ 2,97 lên 20,27 px.
- Trung vị residual sau bước nhảy là 19,25 px.
- Bằng chứng CVAT do MJ hỗ trợ xác minh cho thấy nhiều hình chiếu cùng lệch sau f8.
- Track 3 có chiều dài tăng từ 4,352 lên 5,440 m, tương đương 25%, trong khi chiều rộng và chiều cao không đổi.
- Điều chỉnh nhận định kỹ thuật: cam03 bị lệch trên cả xe đỗ và xe chạy, phù hợp calibration hơn time-sync.
- Tổng ngân sách kiểm ảnh của nhóm: Practice 24 lượt, Holdout 6 lượt.
- Các panel tự mở vẫn được tính vào ngân sách; ghi rõ ngoại lệ nhật ký.
- Phân biệt calibration và đồng bộ dựa trên sự thay đổi residual của cả hai nhóm vật thể.

Ghi chú: Nội dung tổng hợp theo phân công trong TEAM.md và bằng chứng QC chung. Việc trực tiếp thực hiện từng thao tác cần thành viên xác nhận; nhóm sử dụng AI hỗ trợ kiểm định theo sự cho phép của Coach.

## 3. Bằng chứng

- ket-qua/track_health_01.csv
- ket-qua/flags_01.csv
- ket-qua/audit_log.csv
- ket-qua/check_report.md: Q01, Q02
- report/team/group_report.md
- ket-qua/present.pdf: nhiệm vụ điều phối.

## 4. Exit ticket (3 câu)

1. **Xe đỗ khớp ảnh nhưng xe chạy lệch 10 px. Lỗi nhiều khả năng ở đâu, mã nguyên nhân gì?**
   - Trả lời đề xuất: Nghi time-sync thuộc SNS; nếu xe đỗ vẫn khớp thì chưa có bằng chứng mạnh cho lỗi extrinsic toàn camera.

2. **Vì sao phải khóa ngưỡng trước khi chạy sequence 05?**
   - Trả lời đề xuất: Để cố định điều kiện thực nghiệm và bảo đảm nhật ký, kết quả Holdout có thể truy xuất về cấu hình đã khóa.

3. **Cờ implied_speed báo 80 m/s ở một xe con. Hai nguyên nhân có thể, và một lượt mở ảnh để phân biệt.**
   - Trả lời đề xuất: Có thể do đổi ID hoặc cuboid bị dịch sai. Mở frame sau bước nhảy và kiểm hai xe lân cận, đối chiếu vị trí và ID với frame trước.

