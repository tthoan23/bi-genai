# Tóm tắt và giải thích do AI tạo (batch INC_002)

Model: gemini-3.5-flash-lite (Google AI Studio (Gemini API)); kiểu prompt: one_shot_cot; số lần gọi: 1; câu hỏi trọng tâm: Tỷ lệ giao trễ tăng mạnh trong tháng 02-03/2018

## Tóm tắt

- Tổng số đơn hàng là 99.441 đơn, với 96.478 đơn đã giao và 96.470 đơn đủ điều kiện xét giao, đạt tỷ lệ trễ tổng thể là 6,77%. _(nguồn: Q01)_
- Thời gian chờ trung bình của khách hàng là 12,56 ngày, trong đó bước vận chuyển chiếm thời gian nhiều nhất với trung bình 9,33 ngày. _(nguồn: Q01, Q06, Q09)_
- Đơn hàng đúng hạn có điểm đánh giá trung bình cao (4,29 điểm), trong khi đơn trễ trên 7 ngày chỉ đạt 1,70 điểm. _(nguồn: Q05)_
- Tỷ lệ trễ biến động mạnh theo thời gian và tăng vọt trong các tháng cao điểm như tháng 11/2017 (12,40%), tháng 02/2018 (14,13%) và tháng 03/2018 (18,96%). _(nguồn: Q10)_

## Trả lời 10 câu hỏi nghiệp vụ

| Mã | Câu hỏi | Trả lời | Nguồn |
|---|---|---|---|
| BQ01 | Có bao nhiêu đơn, bao nhiêu đơn đã giao? | Có tổng cộng 99.441 đơn hàng, trong đó có 96.478 đơn đã giao. | Q01, Q08 |
| BQ02 | Tỷ lệ đơn giao trễ là bao nhiêu? | Tỷ lệ đơn giao trễ là 6,77% tính trên tổng số 96.470 đơn đủ điều kiện xét giao. | Q01 |
| BQ03 | Khách chờ bao lâu từ lúc mua đến lúc nhận hàng? | Khách chờ trung bình 12,56 ngày từ lúc mua đến lúc nhận hàng. | Q01, Q09 |
| BQ04 | Bước nào (duyệt, chuẩn bị hàng, vận chuyển) mất nhiều thời gian nhất? | Bước vận chuyển mất nhiều thời gian nhất với trung bình 9,33 ngày, tiếp theo là chuẩn bị hàng (2,85 ngày) và duyệt đơn (0,43 ngày). | Q06 |
| BQ05 | Đơn trễ thì trễ bao nhiêu ngày? | Số ngày trễ trung bình của toàn bộ đơn trễ là 10,62 ngày, riêng nhóm trễ trên 7 ngày có số ngày trễ trung bình là 19,58 ngày. | Q06, Q11 |
| BQ06 | Bao nhiêu đơn có đánh giá, điểm phân bố thế nào? | Có 98.673 đơn có đánh giá (chiếm 99,23%), với điểm đánh giá trung bình là 4,09 điểm. | Q01 |
| BQ07 | Đơn trễ và đơn đúng hạn được đánh giá khác nhau thế nào? | Đơn đúng hạn đạt điểm trung bình 4,29 điểm (tỷ lệ đánh giá thấp 9,27%), còn đơn trễ trên 7 ngày đạt 1,70 điểm (tỷ lệ đánh giá thấp 79,29%). | Q05 |
| BQ08 | Bang nào có nhiều đơn trễ nhất? | Bang AL có tỷ lệ trễ cao nhất với 21,41%, trong khi bang SP có số lượng đơn trễ nhiều nhất với 1.820 đơn. | Q04 |
| BQ09 | Đơn của một danh mục hoặc người bán được giao ra sao? | Danh mục health_beauty đạt tiền hàng cao nhất với 1.258.681,34 BRL (8.836 đơn, tỷ lệ trễ 7,51%); đơn cùng bang giao nhanh hơn đơn khác bang (7,93 ngày so với 15,13 ngày). | Q02, Q07, Q13 |
| BQ10 | Bao nhiêu đơn không đủ dữ liệu để tính KPI? | Có 1.234 đơn ở trạng thái chưa hoàn tất không đủ dữ liệu giao và độ phủ dữ liệu giao đạt 99,99%. | Q01, Q08, Q15 |

## Giải thích các vấn đề đáng chú ý

### 1. Tỷ lệ giao trễ tăng mạnh trong tháng 02-03/2018

- **Bằng chứng:** Tỷ lệ trễ tăng lên 14,13% vào tháng 02/2018 (tăng 8,43 điểm phần trăm so với 5,70% của tháng 01/2018) và tiếp tục tăng lên 18,96% vào tháng 03/2018 (tăng 4,84 điểm phần trăm).
- **Giải thích:** Giả thuyết: Khối lượng đơn hàng lớn hoặc sự cố vận chuyển cục bộ trong giai đoạn này làm gia tăng đơn trễ; đây là mối liên hệ thời gian, chưa chứng minh được nguyên nhân cốt lõi.
- **Các bước lập luận:** Đọc bảng xu hướng và biến động tỷ lệ trễ Q10 → Kiểm tra số lượng đơn đủ điều kiện lớn trong tháng 02 (6.555 đơn) và tháng 03 (7.003 đơn) để đảm bảo độ tin cậy
- **Mức độ chắc chắn:** cao; nguồn: Q03, Q10

### 2. Đơn giao trễ có mối liên hệ mạnh với điểm đánh giá thấp của khách hàng

- **Bằng chứng:** Đơn đúng hạn đạt điểm trung bình 4,29 điểm với tỷ lệ đánh giá thấp 9,27%, trong khi đơn trễ trên 7 ngày chỉ đạt điểm trung bình 1,70 điểm và tỷ lệ đánh giá thấp lên tới 79,29%.
- **Giải thích:** Giả thuyết: Khách hàng phản ứng tiêu cực khi thời gian giao hàng vượt quá hạn mức đáng kể; đây là mối liên hệ thống kê, điểm đánh giá còn phụ thuộc vào chất lượng sản phẩm.
- **Các bước lập luận:** So sánh điểm trung bình và tỷ lệ đánh giá thấp giữa nhóm đúng hạn và các nhóm trễ trong Q05 → Kiểm tra phân bố điểm chi tiết trong Q12 để củng cố kết quả
- **Mức độ chắc chắn:** cao; nguồn: Q05, Q12

### 3. Sự chênh lệch về thời gian chờ và tỷ lệ trễ giữa đơn cùng bang và khác bang

- **Bằng chứng:** Đơn cùng bang có tỷ lệ trễ 4,52% và thời gian chờ trung bình 7,93 ngày, trong khi đơn khác bang có tỷ lệ trễ 8,02% và thời gian chờ trung bình 15,13 ngày.
- **Giải thích:** Giả thuyết: Khoảng cách địa lý lớn giữa khách hàng và người bán làm tăng thời gian vận chuyển và rủi ro trễ hạn.
- **Các bước lập luận:** So sánh dữ liệu tuyến vận chuyển giữa cùng bang và khác bang trong Q13 → Kiểm tra bước vận chuyển là bước mất nhiều thời gian nhất trong Q06
- **Mức độ chắc chắn:** cao; nguồn: Q06, Q13

## Hạn chế

- Dữ liệu chỉ phản ánh mối liên hệ thống kê giữa thời gian giao hàng và điểm đánh giá, chưa chứng minh được nguyên nhân gốc rễ như lỗi do nhà vận chuyển hay lỗi do người bán chuẩn bị hàng chậm.
- Thiếu thông tin chi tiết về nguyên nhân cụ thể dẫn đến việc đơn hàng bị trễ hạn trong các tháng cao điểm như tháng 02-03/2018.

## Số liệu nguồn

**Q01. KPI tổng quan** (trả lời BQ01, BQ02, BQ03, BQ06, BQ10): Toàn bộ đơn hàng trong kho. ty_le_tre_pct = đơn trễ / đơn đủ điều kiện xét giao. so_ngay_cho_tb = số ngày từ lúc mua đến lúc nhận, trung bình trên đơn đủ điều kiện. do_phu_du_lieu_giao_pct = đơn đủ điều kiện / đơn đã giao. ty_le_co_danh_gia_pct = đơn có đánh giá / tổng số đơn.

| so_don | so_don_da_giao | so_don_du_dieu_kien_xet_giao | so_don_tre | ty_le_tre_pct | diem_danh_gia_tb | ty_le_danh_gia_thap_pct | so_ngay_cho_tb | ty_le_dung_han_pct | do_phu_du_lieu_giao_pct | so_don_co_danh_gia | ty_le_co_danh_gia_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 99441 | 96478 | 96470 | 6534 | 6.77 | 4.09 | 14.69 | 12.56 | 93.23 | 99.99 | 98673 | 99.23 |

**Q02. Giá trị hàng bán** (trả lời BQ09): Tổng tiền hàng và phí vận chuyển (BRL) trên mọi dòng sản phẩm.

| tien_hang_brl | phi_van_chuyen_brl | so_dong_hang |
|---|---|---|
| 13591643.7 | 2251909.54 | 112650 |

**Q03. Xu hướng theo tháng mua** (trả lời BQ01, BQ02, BQ06): Mỗi dòng là một tháng đặt mua (YYYY-MM). Tháng đầu và cuối của bộ dữ liệu có rất ít đơn, không nên dùng để kết luận xu hướng.

| thang | so_don | du_dieu_kien | so_don_tre | ty_le_tre_pct | diem_tb |
|---|---|---|---|---|---|
| 2016-09 | 4 | 1 | 1 | 100.0 | 1.0 |
| 2016-10 | 324 | 265 | 2 | 0.75 | 3.56 |
| 2016-12 | 1 | 1 | 0 | 0.0 | 5.0 |
| 2017-01 | 800 | 750 | 22 | 2.93 | 4.06 |
| 2017-02 | 1780 | 1653 | 49 | 2.96 | 4.02 |
| 2017-03 | 2682 | 2546 | 116 | 4.56 | 4.07 |
| 2017-04 | 2404 | 2303 | 151 | 6.56 | 4.04 |
| 2017-05 | 3700 | 3545 | 106 | 2.99 | 4.14 |
| 2017-06 | 3245 | 3135 | 95 | 3.03 | 4.15 |
| 2017-07 | 4026 | 3872 | 108 | 2.79 | 4.18 |
| 2017-08 | 4331 | 4193 | 122 | 2.91 | 4.24 |
| 2017-09 | 4285 | 4150 | 182 | 4.39 | 4.19 |
| 2017-10 | 4631 | 4478 | 187 | 4.18 | 4.12 |
| 2017-11 | 7544 | 7288 | 904 | 12.4 | 3.91 |
| 2017-12 | 5673 | 5513 | 411 | 7.46 | 4.02 |
| 2018-01 | 7269 | 7069 | 403 | 5.7 | 4.04 |
| 2018-02 | 6728 | 6555 | 926 | 14.13 | 3.83 |
| 2018-03 | 7211 | 7003 | 1328 | 18.96 | 3.75 |
| 2018-04 | 6939 | 6798 | 306 | 4.5 | 4.16 |
| 2018-05 | 6873 | 6749 | 443 | 6.56 | 4.19 |
| 2018-06 | 6167 | 6096 | 71 | 1.16 | 4.28 |
| 2018-07 | 6292 | 6156 | 208 | 3.38 | 4.26 |
| 2018-08 | 6512 | 6351 | 393 | 6.19 | 4.26 |
| 2018-09 | 16 | 0 | 0 |  | 1.8 |
| 2018-10 | 4 | 0 | 0 |  | 2.25 |

**Q04. Theo bang của khách hàng** (trả lời BQ02, BQ03, BQ08): Chỉ các bang có từ 100 đơn đủ điều kiện xét giao trở lên, xếp theo tỷ lệ trễ giảm dần. ty_trong_don_tre_pct = số đơn trễ của bang / tổng số đơn trễ của các bang trong bảng.

| bang | so_don | du_dieu_kien | so_don_tre | ty_le_tre_pct | so_ngay_cho_tb | diem_tb | ty_trong_don_tre_pct |
|---|---|---|---|---|---|---|---|
| AL | 413 | 397 | 85 | 21.41 | 24.54 | 3.76 | 1.3 |
| MA | 747 | 717 | 125 | 17.43 | 21.57 | 3.76 | 1.92 |
| SE | 350 | 335 | 51 | 15.22 | 21.52 | 3.81 | 0.78 |
| PI | 495 | 476 | 66 | 13.87 | 19.46 | 3.92 | 1.01 |
| CE | 1336 | 1279 | 176 | 13.76 | 21.27 | 3.86 | 2.7 |
| BA | 3380 | 3256 | 396 | 12.16 | 19.34 | 3.86 | 6.07 |
| RJ | 12852 | 12350 | 1495 | 12.11 | 15.31 | 3.88 | 22.92 |
| PA | 975 | 946 | 106 | 11.21 | 23.77 | 3.85 | 1.62 |
| ES | 2033 | 1995 | 214 | 10.73 | 15.79 | 4.04 | 3.28 |
| PB | 536 | 517 | 54 | 10.44 | 20.43 | 4.02 | 0.83 |
| TO | 280 | 274 | 27 | 9.85 | 17.66 | 4.1 | 0.41 |
| MS | 715 | 701 | 68 | 9.7 | 15.62 | 4.11 | 1.04 |
| PE | 1652 | 1593 | 153 | 9.6 | 18.45 | 4.01 | 2.35 |
| RN | 485 | 474 | 44 | 9.28 | 19.28 | 4.11 | 0.67 |
| SC | 3637 | 3546 | 291 | 8.21 | 14.95 | 4.07 | 4.46 |
| GO | 2020 | 1957 | 128 | 6.54 | 15.61 | 4.04 | 1.96 |
| RS | 5466 | 5344 | 325 | 6.08 | 15.3 | 4.13 | 4.98 |
| MT | 907 | 886 | 53 | 5.98 | 18.06 | 4.1 | 0.81 |
| DF | 2140 | 2080 | 118 | 5.67 | 12.97 | 4.06 | 1.81 |
| MG | 11635 | 11354 | 519 | 4.57 | 12.01 | 4.14 | 7.96 |
| SP | 41746 | 40494 | 1820 | 4.49 | 8.76 | 4.17 | 27.9 |
| PR | 5045 | 4923 | 199 | 4.04 | 11.99 | 4.18 | 3.05 |
| RO | 253 | 243 | 7 | 2.88 | 19.37 | 4.05 | 0.11 |
| AM | 148 | 145 | 4 | 2.76 | 26.43 | 4.21 | 0.06 |

**Q05. Đánh giá theo kết quả giao hàng** (trả lời BQ05, BQ07): So điểm đánh giá giữa đơn đúng hạn và các nhóm trễ. ty_le_danh_gia_thap_pct = đơn có điểm 1-2 / đơn có đánh giá.

| outcome_code | outcome_label | so_don | so_don_co_danh_gia | diem_tb | ty_le_danh_gia_thap_pct |
|---|---|---|---|---|---|
| ON_TIME | Đúng hạn | 89936 | 89443 | 4.29 | 9.27 |
| LATE_1_3 | Trễ 1–3 ngày | 1870 | 1852 | 3.29 | 32.13 |
| LATE_4_7 | Trễ 4–7 ngày | 1802 | 1748 | 2.1 | 67.68 |
| LATE_GT7 | Trễ trên 7 ngày | 2862 | 2781 | 1.7 | 79.29 |
| NOT_ELIGIBLE | Chưa đủ điều kiện | 2971 | 2849 | 1.75 | 77.99 |

**Q06. Thời gian từng bước giao hàng (ngày, trung bình)** (trả lời BQ04, BQ05): Trên đơn đủ điều kiện xét giao, bỏ các đơn có mốc thời gian sai thứ tự. duyet = mua đến duyệt; chuan_bi = duyệt đến giao cho vận chuyển; van_chuyen = đến tay khách. so_ngay_tre_tb chỉ tính trên đơn trễ.

| duyet_ngay_tb | chuan_bi_ngay_tb | van_chuyen_ngay_tb | so_ngay_tre_tb |
|---|---|---|---|
| 0.43 | 2.85 | 9.33 | 10.62 |

**Q07. Top 10 danh mục theo tiền hàng** (trả lời BQ09): so_don = số đơn có ít nhất một sản phẩm thuộc danh mục; tỷ lệ trễ và điểm tính trên các đơn đó (một đơn có nhiều danh mục được tính cho mỗi danh mục).

| danh_muc | tien_hang_brl | so_don | ty_le_tre_pct | diem_tb |
|---|---|---|---|---|
| health_beauty | 1258681.34 | 8836 | 7.51 | 4.18 |
| watches_gifts | 1205005.68 | 5624 | 7.39 | 4.07 |
| bed_bath_table | 1036988.68 | 9417 | 7.43 | 3.97 |
| sports_leisure | 988048.97 | 7720 | 6.57 | 4.17 |
| computers_accessories | 911954.32 | 6689 | 6.39 | 4.03 |
| furniture_decor | 729762.49 | 6449 | 7.12 | 4.01 |
| cool_stuff | 635290.85 | 3632 | 5.9 | 4.17 |
| housewares | 632248.66 | 5884 | 5.36 | 4.14 |
| auto | 592720.11 | 3897 | 7.3 | 4.09 |
| garden_tools | 485256.46 | 3518 | 6.53 | 4.14 |

**Q08. Phân bố trạng thái đơn** (trả lời BQ01, BQ10): Số đơn theo trạng thái hiện tại.

| trang_thai | nhom | so_don |
|---|---|---|
| Delivered | Delivered | 96478 |
| Shipped | In progress | 1107 |
| Canceled | Not fulfilled | 625 |
| Unavailable | Not fulfilled | 609 |
| Invoiced | In progress | 314 |
| Processing | In progress | 301 |
| Created | In progress | 5 |
| Approved | In progress | 2 |

**Q09. Thời gian khách chờ (ngày): trung bình, trung vị, P90** (trả lời BQ03): Từ lúc mua đến lúc nhận, trên đơn đủ điều kiện xét giao có mốc thời gian đúng thứ tự. p90_ngay: 90% số đơn nhận hàng trong số ngày này.

| so_don | tb_ngay | trung_vi_ngay | p90_ngay |
|---|---|---|---|
| 96470 | 12.56 | 10.22 | 23.1 |

**Q10. Biến động tỷ lệ trễ so với tháng trước** (trả lời BQ02): Chỉ các tháng mua có từ 500 đơn đủ điều kiện. thay_doi_diem_pct = tỷ lệ trễ tháng này trừ tháng trước (điểm phần trăm, đã tính sẵn). Dùng bảng này để nói tháng nào tăng, giảm mạnh.

| thang | du_dieu_kien | so_don_tre | ty_le_tre_pct | ty_le_tre_thang_truoc_pct | thay_doi_diem_pct |
|---|---|---|---|---|---|
| 2017-01 | 750 | 22 | 2.93 |  |  |
| 2017-02 | 1653 | 49 | 2.96 | 2.93 | 0.03 |
| 2017-03 | 2546 | 116 | 4.56 | 2.96 | 1.59 |
| 2017-04 | 2303 | 151 | 6.56 | 4.56 | 2.0 |
| 2017-05 | 3545 | 106 | 2.99 | 6.56 | -3.57 |
| 2017-06 | 3135 | 95 | 3.03 | 2.99 | 0.04 |
| 2017-07 | 3872 | 108 | 2.79 | 3.03 | -0.24 |
| 2017-08 | 4193 | 122 | 2.91 | 2.79 | 0.12 |
| 2017-09 | 4150 | 182 | 4.39 | 2.91 | 1.48 |
| 2017-10 | 4478 | 187 | 4.18 | 4.39 | -0.21 |
| 2017-11 | 7288 | 904 | 12.4 | 4.18 | 8.23 |
| 2017-12 | 5513 | 411 | 7.46 | 12.4 | -4.95 |
| 2018-01 | 7069 | 403 | 5.7 | 7.46 | -1.75 |
| 2018-02 | 6555 | 926 | 14.13 | 5.7 | 8.43 |
| 2018-03 | 7003 | 1328 | 18.96 | 14.13 | 4.84 |
| 2018-04 | 6798 | 306 | 4.5 | 18.96 | -14.46 |
| 2018-05 | 6749 | 443 | 6.56 | 4.5 | 2.06 |
| 2018-06 | 6096 | 71 | 1.16 | 6.56 | -5.4 |
| 2018-07 | 6156 | 208 | 3.38 | 1.16 | 2.21 |
| 2018-08 | 6351 | 393 | 6.19 | 3.38 | 2.81 |

**Q11. Số ngày trễ theo mức trễ** (trả lời BQ05): Chỉ đơn trễ. Dòng 'Tất cả đơn trễ' là toàn bộ; các dòng sau theo nhóm 1-3, 4-7, trên 7 ngày.

| muc_tre | thu_tu | so_don_tre | so_ngay_tre_tb | so_ngay_tre_trung_vi |
|---|---|---|---|---|
| Tất cả đơn trễ | 0 | 6534 | 10.62 | 7.0 |
| Trễ 1–3 ngày | 2 | 1870 | 1.83 | 2.0 |
| Trễ 4–7 ngày | 3 | 1802 | 5.52 | 6.0 |
| Trễ trên 7 ngày | 4 | 2862 | 19.58 | 14.0 |

**Q12. Phân bố điểm đánh giá: đơn đúng hạn và đơn trễ** (trả lời BQ06, BQ07): Trên đơn đủ điều kiện xét giao có đánh giá. ty_trong_trong_nhom_pct = số đơn của mức điểm / tổng số đơn có đánh giá của nhóm đó.

| nhom | diem | so_don | ty_trong_trong_nhom_pct |
|---|---|---|---|
| Đúng hạn | 1 | 5920 | 6.62 |
| Đúng hạn | 2 | 2369 | 2.65 |
| Đúng hạn | 3 | 7222 | 8.07 |
| Đúng hạn | 4 | 18239 | 20.39 |
| Đúng hạn | 5 | 55693 | 62.27 |
| Trễ | 1 | 3431 | 53.77 |
| Trễ | 2 | 552 | 8.65 |
| Trễ | 3 | 694 | 10.88 |
| Trễ | 4 | 649 | 10.17 |
| Trễ | 5 | 1055 | 16.53 |

**Q13. Đơn giao cùng bang và khác bang (khách và người bán)** (trả lời BQ03, BQ08, BQ09): Đơn là 'Khác bang' nếu có ít nhất một người bán ở bang khác bang của khách. Chỉ đơn có dòng hàng và biết bang của cả hai bên.

| tuyen | so_don | du_dieu_kien | ty_le_tre_pct | so_ngay_cho_tb | diem_tb |
|---|---|---|---|---|---|
| Cùng bang | 35234 | 34460 | 4.52 | 7.93 | 4.21 |
| Khác bang | 63432 | 62010 | 8.02 | 15.13 | 4.04 |

**Q14. 10 người bán có tỷ lệ trễ cao nhất (từ 200 đơn đủ điều kiện)** (trả lời BQ09): nguoi_ban là 8 ký tự đầu của seller_id. Tỷ lệ trễ tính trên các đơn có sản phẩm của người bán; đơn nhiều người bán được tính cho mỗi người bán, nên không quy trách nhiệm trễ cho riêng ai.

| nguoi_ban | bang_nguoi_ban | so_don | so_don_tre | ty_le_tre_pct | diem_tb |
|---|---|---|---|---|---|
| 06a2c3af | MA | 392 | 74 | 19.02 | 3.99 |
| 88460e8e | PR | 248 | 42 | 17.07 | 3.41 |
| e5a34388 | SP | 224 | 34 | 15.74 | 3.92 |
| f7ba60f8 | SP | 219 | 30 | 13.76 | 4.21 |
| 81602554 | SP | 385 | 52 | 13.68 | 3.93 |
| 855668e0 | SP | 312 | 38 | 12.67 | 3.77 |
| 7aa4334b | SP | 217 | 25 | 11.68 | 4.1 |
| 7d13fca1 | SP | 565 | 64 | 11.47 | 4.02 |
| c3867b46 | SP | 245 | 25 | 10.96 | 3.91 |
| 897060da | SP | 317 | 32 | 10.53 | 3.63 |

**Q15. Chất lượng dữ liệu: đơn đủ điều kiện và lỗi thứ tự thời gian** (trả lời BQ10): Theo nhóm trạng thái. loi_giao_vc_truoc_duyet = giao cho vận chuyển trước khi duyệt; loi_nhan_truoc_giao_vc = khách nhận trước khi giao cho vận chuyển. Đơn lỗi vẫn giữ, chỉ bước sai thứ tự không được tính thời gian.

| nhom_trang_thai | so_don | da_giao | du_dieu_kien | loi_duyet_truoc_mua | loi_giao_vc_truoc_duyet | loi_nhan_truoc_giao_vc | loi_nhan_truoc_mua | loi_ngay_du_kien | don_co_loi |
|---|---|---|---|---|---|---|---|---|---|
| Delivered | 96478 | 96478 | 96470 | 0 | 1350 | 23 | 0 | 0 | 1373 |
| In progress | 1729 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 9 |
| Not fulfilled | 1234 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
