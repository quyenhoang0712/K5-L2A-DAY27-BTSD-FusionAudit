# Bảng đúng/sai bộ kiểm tra · Day 27 · BTSD

Phạm vi: Practice sequence 01–04, 20 frame/sequence, dùng mã tại `dea0e81` và `ket-qua/thresholds.yaml` (SHA-256 bắt đầu `f513acb9c9a3`). Chạy lại các hàm kiểm **trong bộ nhớ**; khớp cả 8 dòng cờ với CSV hiện có, theo sequence **2 / 0 / 4 / 2**. Không có Track ID trùng trong cùng frame; điều đó không loại trừ đổi ID qua thời gian. Không chạy sequence 05/Holdout.

| Luật | Seq | Cờ | Đã xem | Đúng | Sai | Precision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| calib_step | 01 | 1 | 1 | 1 | 0 | 1/1 |
| size_drift | 01 | 1 | 1 | 1 | 0 | 1/1 |
| moving_only | 03 | 1 | 1 | 1 | 0 | 1/1 |
| yaw_flip (phát từ size_drift) | 03 | 1 | 1 | 1 | 0 | 1/1 |
| implied_speed | 03 | 2 | 2 | 2 | 0 | 2/2 |
| size_plausible | 04 | 1 | 1 | 1 | 0 | 1/1 |
| no_support | 04 | 1 | 1 | 1 | 0 | 1/1 |

Đã đối chiếu **8/8 cờ đúng, 0 cờ sai** trên Practice (7 sự kiện; hai cờ tốc độ là một lần đổi chéo ID). Precision trong tập cờ đã kiểm: **8/8**. Recall: **N/A**, không có mẫu lỗi thật độc lập đủ bao phủ. Một cặp ảnh đối chứng Seq02 không đủ để tính recall hoặc chốt Release. Residual là khoảng cách tâm với detection 2D gần nhất trong cửa sổ 120 px, không xác thực danh tính, không phải IoU hoặc số đo độ trễ. LiDAR support bên dưới dùng đúng phép đếm của checker: điểm trong box và cao hơn đáy box 0,20 m. Không có residual nghĩa là không có phép ghép hợp lệ (ngoài vùng quan sát hoặc ngoài cửa sổ, v.v.), không phải residual 0.

## Bằng chứng định lượng cho 8 cờ

| Mã | Seq / camera / track / frame | Dữ liệu đối chiếu | Diễn giải từ số liệu |
| --- | --- | --- | --- |
| Q01 | 01 / cam03 / — / 8–19 | Ma trận xoay camera đổi 0,90° ở 7→8, giữ nguyên đến 19. Trung vị residual toàn vật thể theo frame: 2,97→20,27 px tại 7→8; trung vị trên 12 frame sau bước nhảy là 19,25 px, tương đương 1,10° theo checker (ngưỡng 0,5°). | Hai nhóm xe đều lệch sau bước nhảy; nghi calibration. 0,90° là thay đổi ma trận; 1,10° quy đổi từ residual, không phải cùng phép đo. |
| Q02 | 01 / track 3 / 10–19 | Car; (x,y,z) f9 (18,784; −5,890; −0,993) → f10 (18,713; −5,849; −0,969) m; tâm XY dịch 0,082 m. L 4,352→5,440 m (+25%, vượt ngưỡng thực 2×5%); W/H giữ 1,924/1,538 m, yaw −180°. Support 358–393→352–383. Residual trung vị cam01 2,89→5,30 px; cam05 2,01→4,08 px (f0–9 → f10–19). | Bằng chứng mạnh về đổi chiều dài trên cùng ID; chưa chốt đầu/đuôi box nào thừa hoặc thiếu. |
| Q03 | 03 / cam05 / — / 0–9 | 10/10 frame có chênh moving−static >6 px, khoảng 6,28–13,79 px, trung vị 9,67 px. Trung vị của các trung vị per-frame: xe đỗ 2,06 px, xe chạy 12,62 px; phép trừ hai trung vị này không phải trung vị gap. f10–19 trung vị gap 2,42 px, không frame nào >6. Ma trận camera không đổi. | Nghi đồng bộ, chưa chứng minh độ trễ. f6 sát ngưỡng; một ghép xa có thể làm lệch kết luận. f0 track 10 residual 58,33 px dù còn trong cửa sổ ghép. |
| Q04 | 03 / track 2 / 6–9 | Car; yaw −180° → 0° ở 5→6 và 0° → −180° ở 9→10 (cả hai 180°, ngưỡng 120°). L/W/H giữ 4,291/1,875/1,493 m. Tâm XY 5→6 dịch 0,111 m; 9→10 dịch 0,074 m. Support 363–388 điểm và residual trung vị cam01/cam03 4,10/3,49 px trong f6–9. | Đảo hướng trước/sau, không phải chỉ wrap +180°/−180°. Cuboid quay 180° vẫn có cùng hình học bao kín; điểm và residual thấp không chứng minh hướng đúng. |
| Q05a | 03 / track 4 / 11–12 | (23,030; 5,380; −1,028) → (31,476; 5,324; −1,064) m. XY 8,446 m/0,10 s = 84,46 m/s (>50); ghép sang ID 6 ở f12 chỉ 0,099 m. L/W/H đổi đúng từ bộ kích thước của ID 4 sang bộ của ID 6; yaw 0°. Support 348→375; residual cả ba camera 0,65–4,89 px. | Nghi hoán đổi ID, cùng sự kiện với Q05b; không phải hai ca độc lập. |
| Q05b | 03 / track 6 / 11–12 | (31,536; 5,334; −1,046) → (23,092; 5,303; −1,084) m. XY 8,444 m/0,10 s = 84,44 m/s; ghép sang ID 4 ở f12 chỉ 0,061 m. Bộ kích thước đổi ngược lại (4,478/1,854/1,492 ↔ 4,416/1,935/1,458 m); yaw 0°. Support 354→365; residual 0,70–4,10 px. | Cần theo hai xe qua cùng khoảng thời gian. Residual thấp vẫn có thể xảy ra khi box đúng vị trí nhưng ID sai. |
| Q06 | 04 / track 5 / 0–19 | Nhãn Car; L/W/H 9,500/1,769/1,504 m suốt 20 frame, L vượt giới hạn Car 6,0 m (+58,3% trên trần); yaw −180°. Tâm f0/f19 (27,810; −6,964; −1,069) / (27,770; −6,975; −1,035) m. Support 357–386 điểm; residual trung vị cam01/cam05 9,34/7,77 px. | Có cụm điểm nhưng chưa biết box bị kéo dài hay nhãn Car sai. Rule áp dải Car, không dùng số này để tự đổi class. |
| Q07 | 04 / track 90 / 4–11 | Nhãn Car; tâm (22; −9; −1,05) m và L/W/H 4,50/1,80/1,50 m, yaw 0°, bất biến. 0 điểm sau lọc ở cả 8 frame (ngưỡng 10, tối thiểu 3 frame). Có 32–40 điểm thô, đều bị loại bởi mặt cắt z>−1,60 m. Không ghép được 2D ở cả ba camera theo checker. | Nghi box ma; chưa loại trừ vật thật bị che hoặc vùng LiDAR thiếu dữ liệu. |

### Đối chứng camera

Giá trị trong bảng là **trung vị của các trung vị từng frame**, dùng cùng phép ghép và nhóm tốc độ của checker (xe chạy >1,0 m/s). Không dùng thống kê gộp cả sequence để suy ra trực tiếp khoảng kích hoạt.

| Seq/camera/frame | Xe đỗ (px) | Xe chạy (px) | Gap theo frame, trung vị (px) |
| --- | ---: | ---: | ---: |
| 01/cam03/0–7 | 1,62 | 3,09 | 0,96 |
| 01/cam03/8–19 | 18,78 | 20,41 | 2,06 |
| 02/cam01/0–19 | 1,70 | 2,29 | 0,68 |
| 02/cam03/0–19 | 1,92 | 2,68 | 0,60 |
| 02/cam05/0–19 | 2,38 | 2,50 | 0,24 |
| 03/cam05/0–9 | 2,06 | 12,62 | 9,67 |
| 03/cam05/10–19 | 2,29 | 4,69 | 2,42 |

Seq02: 0 cờ. Mức lớn nhất của trung vị residual toàn vật thể theo frame là 4,13 px (trần 0,5° ≈8,73 px tại fx=1000); gap lớn nhất 4,48 px (<6). Có lý do giữ ngưỡng cho lần rà này; đã đối chứng f10 trên cam03 và cam05 qua CVAT API; mẫu đơn chưa đủ để kết luận sạch. Chênh 7,51 px của bản phân tích gộp cũ khác phép tính 9,67 px đúng theo đoạn/cách tính của checker.

## Kết quả đã rà trên CVAT

Task mới kiểm lại từ máy chủ: [Seq04](https://app.cvat.ai/tasks/2834141/jobs/4822238) đủ 20 frame, 11 track, 208 cuboid hiện; [Seq02](https://app.cvat.ai/tasks/2834143/jobs/4822240) đủ 20 frame, 10 track, 200 cuboid hiện. Nạp cuboid gốc của Practice khi tạo task, không sửa box.

- **Q01 đúng:** trên cam03 phóng lớn, có bước lệch trái của nhiều viền chiếu so với khối ảnh mô phỏng từ f7 sang f8. Hướng lệch thấy rõ ở khối cam bên trái và khối tím bên phải. Dữ liệu xe đỗ/xe chạy đều tăng residual, cùng bước 0,90° trong extrinsic; phù hợp calibration, không chỉ vật thể chạy. Các số 19,25 px và khoảng f8–19 là từ checker, không phải đo bằng mắt.
- **Q02 đúng:** CVAT hiển thị cùng `track_id=3`, chiều dài 4,35 m ở f7 và 5,44 m ở f19, W/H giữ 1,92/1,54 m. Khung Top/Side ở f19 thừa ở hai đầu cụm LiDAR. Mốc bắt đầu f10 từ nhãn nguồn, không mở f10 trong lượt này.

- **Q04 đúng:** trong cùng góc nhìn LiDAR, mũi hướng màu đỏ của track 2 chuyển từ đầu dưới-trái ở f5 sang đầu trên-phải ở f6, trong khi vẫn là cùng cụm điểm. Xác nhận cờ đảo yaw; chưa xác định đầu xe thật để sửa và không mở thêm f10. F10 quay lại theo số liệu nguồn, chưa kiểm trực quan.
- **Q05a, Q05b đúng:** f11→12, khi tô màu theo instance, cụm LiDAR phía dưới-trái đổi màu ID 4→6 và cụm trên-phải đổi 6→4. Hai cụm không đổi chỗ. Ảnh cam05 là mô phỏng và không dùng làm bằng chứng danh tính trong ca này.
- **Q03 đúng ở mức dấu hiệu:** dựng lại các hình chiếu của hai track trên đúng ảnh cam05 f5–6 đã mở trước. ID 3 (đỗ) bám khối vàng-lục; ID 7 (chạy) lệch phải so với khối xanh lam ở cả hai ảnh. Dữ liệu gap theo từng frame của đoạn f0–9 là 6,28–13,79 px (trung vị 9,67). Xác nhận dấu hiệu `moving_only`; **Hold nguyên nhân** vì chưa kiểm timestamp và chưa phân biệt SNS/PRC. Không mở ảnh mới ở Seq03.
- **Q06 đúng:** Seq04 f7: CVAT ghi Car, track_id 5, L/W/H 9,50/1,77/1,50 m. Top/Side cho thấy cụm nổi chiếm vùng giữa trong khi hai đầu box kéo dài ra vùng thưa. Dữ liệu xác nhận chiều dài này giữ suốt f0–19.
- **Q07 đúng:** Seq04 f7: object 11 mang track_id 90. Side/Front không có cụm điểm nổi trong box, Top chỉ thấy họa tiết điểm đáy; không nhận ra xe tương ứng trong ảnh mô phỏng. F7 có 37 điểm thô nhưng 0 sau lọc; checker lặp 0 từ f4–11. Xác nhận cờ thiếu hỗ trợ, phù hợp box ma; chưa xác định lỗi do người hay model.
- **Seq02 đối chứng:** f10 cam03/cam05 lấy trực tiếp ảnh qua CVAT API rồi so hình chiếu nhãn gốc. Các khối nổi bật tương đối khớp; cam03 có nhiều khối chồng. Không thấy lỗi mới ở vùng nhìn rõ của đúng hai ảnh; chưa xem cam01, không suy rộng sang toàn sequence.
- Ngân sách bảo thủ: **24/30 lượt** (Seq01: 9, Seq02: 2, Seq03: 10, Seq04: 3). Lượt này mở đúng 3 panel Seq04/f7 và 2 ảnh Seq02/f10. Xem lại ảnh cũ Seq03 không tính thêm; giữ **6 lượt** cho Holdout. Không vượt 10 lượt mỗi sequence hoặc 3 lượt mỗi track.
- Kiểm tra lần bấm nhầm Outside: mở lại job từ CVAT, chỉ xem lại f0 và f5 đã mở. Ở f5, 10 items, track_id 2 hiện cuboid trong phối cảnh/Top/Side/Front và L/W/H 4,29/1,87/1,49 m khớp nguồn làm tròn. Không có dấu hiệu Outside bị lưu ở đúng track/frame đã bấm nhầm. Không nhấn Save hay sửa annotation. Đây là kiểm tra đúng điểm bị tác động, không phải diff toàn bộ job.

## Việc còn thiếu trước khi Release

Không còn cờ Practice chưa chốt. Seq03 cam05 vẫn Hold về nguyên nhân: đối chiếu timestamp/association để phân biệt nguồn cảm biến và xử lý. Seq02 chỉ có hai ảnh đối chứng tại f10 (cam01 chưa xem); các camera chưa đủ độ phủ vẫn Hold trong QC6. Không mở thêm ảnh Practice vì 6 lượt còn lại dành cho Holdout; chưa chạy Holdout, chưa sửa annotation và chưa push Git.

## Kết quả mở rộng nhánh B/C

- Engine chính thức: 8 rule, gồm 6 rule gốc và 2 rule mới.
- Acceleration Jump: ngưỡng 30 m/s², phát hiện 4 cờ tại Seq03, Track 4 và 6.
- Cả 4 cờ liên quan đến sự kiện ID Swap đã xác minh.
- Ground Clearance: ngưỡng 0,3 m, không phát sinh cờ trên Practice.
- Kiểm thử giả lập hai rule: 4/4 PASS.
- Engine nâng cao giữ nguyên 8/8 cờ gốc.
- Tổng cờ sau mở rộng: 12.
- Precision bộ gốc: 8/8.
- Bốn cờ mới chưa xác minh riêng, không tính vào Precision.
- Recall: N/A, chưa có mẫu số độc lập.
- Ngân sách: 24/30 lượt, giữ 6 lượt cho Holdout.

## Doi chieu Acceleration truoc lock

Bon co acceleration_jump cua Track 4 va 6
tai Seq03 deu chua ranh frame 11-12.

Gia toc bieu kien: 837,86-849,75 m/s².
Bang chung CVAT cu xac nhan hoan doi ID.
Day la bat thuong tracking, khong phai gia toc
vat ly that cua xe.

Giu 8/8 Precision cua bo goc.
Bon co bo sung duoc doi chieu gian tiep,
khong tinh thanh bon loi doc lap.
Khong phat sinh luot mo anh moi.

## Ngoai le nhat ky

12/24 luot la panel hien thi toan canh,
khong co Track ID cu the, ghi scene-fXX.
Giu nguyen lich su de khong sai lech ngan sach.
Can Coach xac nhan cach ghi ngoai le nay.

## Holdout Seq05: đối chiếu CVAT (không chạy lại engine)

Nguồn: [CVAT Seq05, job 4822314](https://app.cvat.ai/tasks/2834225/jobs/4822314), kết quả có sẵn trong `flags_holdout.csv`, cùng `labels.json`, `calib_log.json`, `detections_2d.json`. Chỉ tính lại các phép đối chiếu cục bộ; không chạy lại pipeline hay sửa nhãn.

| Luật | Đúng / đã kiểm | Cách gom sự kiện |
|---|---:|---|
| Calibration step | 1/1 | 1 bước lệch cam01 |
| Implied speed | 2/2 | 2 cờ cùng 1 lần đổi ID 3↔8 |
| Acceleration jump | 4/4, xác minh gián tiếp | 4 cửa sổ cùng đi qua f14→15; 0 lỗi độc lập cộng thêm |

- **Calibration cam01:** CVAT f11→f12 thấy viền chiếu lệch trái ở các khối giữa ảnh. Residual tâm trung vị từ 2,82 lên 12,37 px (9 cặp mỗi frame); f12–19 có trung vị các residual theo frame 13,01 px, tương đương **0,75°** theo công thức của cờ. Bước xoay đo trực tiếp từ ma trận extrinsic là **0,70°**, không phải 0,75°. Đoạn f13–19 xác định bằng dữ liệu số, không kết luận đã soi từng frame. Không có kết luận time-sync.
- **ID Swap 3↔8:** màu hai instance đổi chéo giữa hai cụm có LiDAR qua f14→15. Cùng ID: 9,459 m (Track 3) và 9,089 m (Track 8) trong 0,1 s; nối chéo: 0,038 m (3→8, cụm gần đứng yên) và 0,654 m (8→3, cụm đang di chuyển). Kích thước L/W/H cũng chuyển nguyên bộ giữa hai ID, không phải hai xe tăng tốc và nhảy vị trí. Track 3/8 có yaw nguồn như nhau, không dùng yaw để phân biệt.
- **Acceleration:** Track 3 ở f13–15 / f14–16: 946,59 / 913,16 m/s². Track 8: 943,35 / 907,54 m/s². Đây là biến thiên vận tốc biểu kiến do nối sai ID, không phải gia tốc thật. F13 và f16 chỉ đối chiếu nhãn nguồn, không mở ảnh.
- **Precision theo cờ Holdout:** 7/7 (100%) nếu tính cả 4 cờ liên đới; 3/3 cho các cờ trực tiếp; **2 sự kiện xác nhận**, không phải 7 lỗi. **Recall N/A**: không có bộ lỗi độc lập hoặc rà hết mẫu để đếm lỗi bỏ sót. Không suy ra chất lượng toàn sequence từ các cờ được kiểm.
- **Quỹ:** 4 ảnh cam01 ở f11, f12, f14, f15 dùng làm bằng chứng, cộng 2 panel tự mở ở f11 (cam03/cam05) tính bảo thủ. Seq05 **6/6 lượt**, toàn bài **30/30**, tối đa 2 lượt nhắm vào mỗi Track 3/8 (hai frame dùng chung), dưới 10/sequence. Không dùng thêm ảnh Practice.
- **Còn thiếu:** cam03/cam05 và kết luận time-sync chưa đủ bằng chứng; chưa xác định điểm kết thúc sai ID trong cả track bằng trực quan. Không sửa box, engine, ngưỡng, tag; không commit hoặc push.

## Xác nhận reviewer

Cột reviewer ghi thành viên xác minh kết quả cuối cùng:
- P1: Sequence 03 và 05.
- P2: Sequence 02.
- P3: Sequence 01.
- P4: Sequence 04.

Giữ nguyên 30 lượt mở ảnh, bằng chứng và kết quả kiểm định ban đầu.
