# Báo cáo nhóm · Day 27

## 1. Thông tin nhóm

- Tên nhóm: BTSD
- Lớp: L2A
- Nhánh thực hiện: C theo định hướng trong TEAM.md; engine đã khóa gồm 6 rule gốc và 2 rule bổ sung. CUSUM và Regression thuộc phần mở rộng riêng.
- Tag: lock-d27
- Commit khóa: 95b68d4

| MSSV | Họ tên | Phân công |
|---|---|---|
| 03082 | Hoàng Quang Quyền | P1 – Guideline, thuật toán, Seq03 |
| 03085 | Phạm Gia Bách | P2 – Kiểm thử, Seq02, Holdout |
| 03172 | Hoàng Kim Chi | P3 – Nhật ký, Seq01, tổng hợp |
| 03092 | Hồ Đăng Mạnh | P4 – QC, Seq04, quyết định bàn giao |

## 2. Tóm tắt ngưỡng và kết quả kiểm định

| Ngưỡng | Giá trị |
|---|---:|
| Calibration | 0,5° |
| Calibration min frames | 3 |
| Moving gap | 6 px |
| Moving speed | 1 m/s |
| Size CV | 0,05 |
| Yaw jump | 120° |
| Maximum car speed | 50 m/s |
| No support frames | 3 |
| Minimum LiDAR points | 10 |
| Acceleration | 30 m/s² |
| Ground clearance | 0,3 m |

Practice gồm 4 sequence, 80 frame và 240 ảnh camera.

- 332/332 file local khớp ZIP gốc theo SHA-256.
- CVAT Seq01 và Seq02: 400/400 keyframe annotation khớp nguồn.
- Seq03 và Seq04 chưa đối chiếu annotation toàn bộ qua API.
- 8 cờ gốc đã xác minh đúng, quy về 7 sự kiện.
- 4 cờ acceleration bổ sung liên quan ID Swap, chưa xác minh riêng.
- Precision trên cờ Practice đã kiểm: 8/8 = 100%.
- Recall: N/A do thiếu danh sách lỗi độc lập.
- Quỹ mở ảnh: 30/30 lượt, Practice 24 và Holdout 6.

Calibration làm lệch hình chiếu của cả xe đỗ và xe chạy; dấu hiệu moving_only nghi đồng bộ nhưng cần kiểm timestamp và association.

## 3. Kết quả sequence kiểm tra (sequence 05)

Holdout chạy một lần sau khi khóa tag lock-d27.

| Nhóm cờ | Số cờ | Kết quả |
|---|---:|---|
| Calibration | 1 | Đúng |
| Implied speed | 2 | Đúng |
| Acceleration jump | 4 | Đúng |
| Tổng | 7 | 7/7 |

Bảy cờ quy về hai sự kiện:

- Cam01 f12–19: calibration 0,75° quy đổi, extrinsic đổi 0,70°. Residual tăng từ 2,82 lên 12,37 px tại f11→12.
- Track 3 và 8: ID Swap tại f14→15. Khoảng dịch cùng ID 9,46/9,09 m; ghép chéo chỉ 0,038/0,654 m.

Precision Holdout: 100% trên 7 cờ đã kiểm. Recall: N/A.
Bốn cờ acceleration không phải bốn sự kiện độc lập.

## 4. Quyết định bàn giao và điều kiện

| Sequence | Quyết định |
|---|---|
| 01 | Rework cam03 f8–19 và Track 3 f10–19 |
| 02 | Hold do chưa đủ độ phủ |
| 03 | Hold cam05 về nguyên nhân sync; Rework Track 2 và cặp Track 4/6 |
| 04 | Rework Track 5 và Track 90 |
| 05 | Rework cam01 f12–19 và cặp Track 3/8; Hold cam03/cam05 |

Phạm vi chi tiết xem qc6.csv và decision.md.
Không Release toàn sequence chỉ vì không có cờ. Rework là quyết định QC, chưa sửa annotation. Chưa xác định đầy đủ thời điểm kết thúc các ca ID Swap.

## 5. Tổng hợp đóng góp và phần nâng cao

Phân công theo TEAM.md; báo cáo cá nhân trình bày bằng chứng thuộc phạm vi từng thành viên. Thành viên cần xác nhận phần thực hiện và Exit ticket trước khi nộp.

Phần mở rộng Fusion Audit gồm acceleration, ground clearance, gom sự kiện, phân tích chuỗi thời gian, ưu tiên kiểm tra và dashboard.

AI hỗ trợ phân tích mã, số liệu và xác minh CVAT theo sự cho phép của Coach. Không ghi nhận thao tác AI thành thao tác trực tiếp của thành viên.

Hạn chế:
- Chưa có ground truth độc lập để tính Recall.
- T1 chưa xác minh trực quan riêng cho hai track.
- Một số panel toàn cảnh trong audit log chưa gắn Track ID thực.
- Cần Coach xác nhận ngoại lệ cách ghi nhật ký.
- Không chỉnh engine, thresholds hoặc tag sau Holdout.
