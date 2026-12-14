# Quyết định bàn giao · Day 27 · Bản dự thảo

**Practice: 8/8 cờ xác nhận, 7 sự kiện.** QC6 đánh Rework riêng cam03 Seq01 từ f8. Cam05 Seq03 có dấu hiệu moving_only nhưng Hold nguyên nhân; các camera chưa đủ độ phủ vẫn Hold. Cờ track không được cộng vào lỗi camera. Rework là quyết định QC, chưa chỉnh dữ liệu. Xem [phần việc còn thiếu](check_report.md#việc-còn-thiếu-trước-khi-release). Kết quả sequence 05 ở mục Holdout bên dưới.

| Sequence | Đơn vị nhỏ nhất đang nghi vấn | Quyết định dự thảo | Con số làm bằng chứng | Điều kiện để mở lại |
| --- | --- | --- | --- | --- |
| 01 | cam03 f8–19 | Rework (SNS, chưa sửa) | Viền chiếu lệch trên nhiều vật thể từ f8, khớp bước extrinsic 0,90° và residual trung vị 19,25 px. | Kiểm extrinsic rồi đối chứng lại cả xe đỗ và xe chạy trong phạm vi bị ảnh hưởng. |
| 01 | Track 3 f10–19 | Rework (đề xuất, chưa sửa) | CVAT: 4,35→5,44 m cùng ID; cuối đoạn box dài hơn cụm điểm. | Rà vị trí đầu/đuôi theo LiDAR trước khi sửa đúng đoạn; chưa quy lỗi cho người hay mô hình. |
| 02 | Mỗi camera, riêng lẻ | Hold | 0 cờ; gap tối đa 4,48 px. | Đã đối chứng cam03/cam05 tại f10 qua CVAT API. Chưa đủ độ phủ, cam01 chưa xem. Không suy Release cả sequence chỉ từ 0 cờ. |
| 03 | cam05 f0–9 | Hold | Gap 9,67 px theo từng frame; f10–19 còn 2,42 px. | F5–6 đối chiếu ID 3 đỗ và ID 7 chạy, xác nhận dấu hiệu. Cần timestamp/association để phân biệt SNS/PRC trước khi Rework. |
| 03 | Track 2 f6–9 | Rework (đề xuất, chưa sửa) | Trực quan xác nhận mũi hướng lật tại 5→6 trên cùng cụm; mã ghi 180° và trở lại tại f10. | Xác định hướng đầu xe thật trước khi sửa yaw; phải xác nhận phạm vi cuối đoạn. |
| 03 | Hai track 4 và 6 tại ranh f11→12 | Rework (đề xuất, chưa sửa) | Màu hai instance đổi chéo trên hai cụm LiDAR đứng gần nguyên vị trí; ghép chéo chỉ 0,06–0,10 m. | Xác định đến frame nào ID bị hoán đổi trước khi sửa, rồi kiểm lại tính liên tục. |
| 04 | Track 5 f0–19 | Rework (đề xuất, chưa sửa) | Car dài 9,50 m; f7 Top/Side rõ phần thừa hai đầu cụm. | Xác định lại hai đầu box trên LiDAR và kiểm nhãn lớp trước khi sửa. |
| 04 | Track 90 f4–11 | Rework (đề xuất, chưa sửa) | F7 không có cụm nổi trên Side/Front; 0 điểm sau lọc ở cả 8 frame. | Rà nguồn tạo nhãn và độ phủ trước khi thay đổi track; LBL/MDL chưa phân định. |

Các camera không có cờ trực tiếp không bị gán lỗi track theo suy đoán. Không nhân hai cờ tốc độ thành hai sự kiện đổi ID độc lập. Sau khi rà, cập nhật audit log và cờ đúng/sai trước, rồi cập nhật từng dòng QC6 và quyết định tương ứng.

## Holdout Seq05

Đã kiểm 7/7 cờ; quy về **2 sự kiện**. 4 cờ acceleration là hệ quả của ID swap. Precision theo cờ 7/7; Recall N/A. Không Release cả sequence.

| Sequence | Đơn vị nhỏ nhất | Quyết định | Con số làm bằng chứng | Điều kiện |
|---|---|---|---|---|
| 05 | cam01 f12–19 | Rework (SNS) | f11→12: 2,82→12,37 px; 0,75° quy đổi cho f12–19, extrinsic đổi 0,70°. | Đối chiếu/khôi phục extrinsic và kiểm lại hình chiếu xe đỗ lẫn xe chạy; time-sync chưa chốt. |
| 05 | Track 3 và 8, ranh f14→15 | Rework (LBL: lỗi danh tính nhãn; chưa quy người gây lỗi) | Nối cùng ID 9,46/9,09 m, nối chéo 0,038/0,654 m trong 0,1 s; 4 cờ gia tốc quy về ca này. | Xác định frame kết thúc hoán đổi, sau đó kiểm lại nối ID ở hai đầu và các cửa sổ gia tốc. Chưa sửa track. |
| 05 | cam03, cam05 (đánh giá riêng từng camera) | Hold | 0 ảnh dùng làm bằng chứng trên mỗi camera; hai panel tự mở f11 chỉ tính quỹ. | Đối chứng calibration và time-sync có chủ đích trước khi Release. |
