-- Transform_Clean, nguồn geolocation: chuẩn hoá và bỏ dòng trùng ngay trong SQL.
-- Trước đây Data Flow chuẩn hoá bằng Derived Column rồi bỏ trùng bằng Sort (Remove duplicates): Sort phải giữ
-- và sắp xếp hơn 1 triệu dòng trong bộ nhớ nên chạy vài phút. SELECT DISTINCT của SQL Server nhanh hơn nhiều.
-- Quy tắc giữ nguyên như các bảng khác của Transform_Clean:
--   mã bưu chính: 1-5 chữ số, thêm 0 bên trái cho đủ 5; sai thì NULL
--   thành phố: chữ thường, bỏ dấu tiếng Bồ Đào Nha, tab/xuống dòng thành dấu cách, gộp nhiều dấu cách; rỗng thì NULL
--   bang: chữ hoa; toạ độ: đổi sang số (sai thì NULL), làm tròn 7 chữ số
-- COLLATE Latin1_General_100_BIN2: so đúng từng ký tự như Sort của SSIS (collation mặc định không phân biệt hoa thường).
-- Bỏ trùng SAU khi chuẩn hoá, vì hai dòng chỉ khác dấu hoặc hoa/thường sẽ trùng sau khi làm sạch (1.000.163 -> 720.460 dòng).
WITH t AS (
    SELECT TRIM(geolocation_zip_code_prefix COLLATE Latin1_General_100_BIN2) AS zip_raw,
           NULLIF(TRIM(geolocation_lat), N'') AS lat_raw,
           NULLIF(TRIM(geolocation_lng), N'') AS lng_raw,
           REPLACE(REPLACE(REPLACE(
               TRANSLATE(LOWER(TRIM(geolocation_city COLLATE Latin1_General_100_BIN2)),
                         N'áàâãäéèêëíìîïóòôõöúùûüç', N'aaaaaeeeeiiiiooooouuuuc'),
               NCHAR(9), N' '), NCHAR(10), N' '), NCHAR(13), N' ') AS city_step1,
           UPPER(TRIM(geolocation_state COLLATE Latin1_General_100_BIN2)) AS state_raw
    FROM staging.geolocation
), c AS (
    SELECT CAST(CASE WHEN LEN(zip_raw) BETWEEN 1 AND 5 AND zip_raw NOT LIKE N'%[^0-9]%'
                     THEN RIGHT(N'00000' + zip_raw, 5) END AS nvarchar(5))                AS zip_prefix,
           CAST(ROUND(TRY_CONVERT(decimal(38, 24), lat_raw), 7) AS decimal(18, 7))        AS lat,
           CAST(ROUND(TRY_CONVERT(decimal(38, 24), lng_raw), 7) AS decimal(18, 7))        AS lng,
           CAST(NULLIF(TRIM(REPLACE(REPLACE(REPLACE(city_step1, N' ', NCHAR(1) + NCHAR(2)),
                                            NCHAR(2) + NCHAR(1), N''), NCHAR(1) + NCHAR(2), N' ')), N'')
                AS nvarchar(255))                                                        AS city,
           CAST(NULLIF(state_raw, N'') AS nvarchar(255))                                 AS state
    FROM t
)
SELECT DISTINCT zip_prefix, lat, lng, city, state
FROM c
