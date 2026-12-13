# Lời thoại video (~30 phút)

Quy ước: **[Màn hình]** thấy gì; **[Lời thoại]** nói gì (câu ngắn, ~140 từ/phút); **[Thao tác]** làm gì. Số đọc kiểu Việt Nam ("sáu phẩy bảy bảy phần trăm"). Thứ tự quay xem `PLAN.md` mục 4.1. Chỗ có `<TÊN>` thay bằng tên thành viên phụ trách.

---

## 1. Mở đầu (00:00–01:30)
[Màn hình] Slide tiêu đề, rồi slide mục lục.
[Lời thoại] Xin chào thầy cô và các bạn. Chúng em là nhóm <TÊN CÁC THÀNH VIÊN>, môn Hệ thống thông tin phục vụ trí tuệ kinh doanh, khoa Công nghệ thông tin, Đại học Khoa học Tự nhiên. Đề tài của nhóm là xây dựng một hệ thống BI tích hợp trí tuệ nhân tạo trên bộ dữ liệu thương mại điện tử Olist của Brazil. Nhóm muốn trả lời ba câu hỏi rất đời thường. Một, đơn hàng có được giao đúng hạn không. Hai, khách phải chờ bao lâu. Ba, đơn giao trễ có bị đánh giá thấp hơn không. Trong khoảng ba mươi phút, nhóm sẽ trình bày bài toán, thiết kế kho dữ liệu, quy trình ETL bằng SSIS, dashboard Power BI và phần AI tạo sinh.
[Thao tác] Chuyển slide mục lục, đọc lướt các mục.
[Thời lượng] ~1 phút 30

## 2. Dữ liệu và bài toán (01:30–04:00)
[Màn hình] Slide dataset; trang Kaggle; slide 10 câu hỏi nghiệp vụ; ví dụ một đơn trễ.
[Lời thoại] Dữ liệu là bộ Olist trên Kaggle, gồm chín bảng, với chín mươi chín nghìn bốn trăm bốn mươi mốt đơn hàng từ năm hai nghìn không trăm mười sáu đến hai nghìn không trăm mười tám. Người dùng chính là quản lý vận hành, bộ phận logistics và chăm sóc khách hàng. Từ nhu cầu đó, nhóm đặt mười câu hỏi nghiệp vụ, đánh số từ BQ một đến BQ mười: bao nhiêu đơn, tỷ lệ trễ, thời gian chờ, bước nào lâu nhất, đơn trễ trễ bao nhiêu ngày, điểm đánh giá, bang nào trễ nhiều, danh mục và người bán, và chất lượng dữ liệu. Khi khảo sát dữ liệu, nhóm gặp vài vấn đề đáng kể: một đơn có thể có nhiều đánh giá trùng, bảng địa lý có hơn một triệu dòng trùng mã vùng, và nếu tính tỷ lệ trễ sai mẫu số thì ra tám phẩy mười một phần trăm, trong khi cách tính đúng, chỉ trên đơn đủ điều kiện xét giao, là sáu phẩy bảy mươi bảy phần trăm.
[Thao tác] Chỉ lần lượt vào slide, dừng lâu ở BQ01–BQ10 và con số 6,77% với 8,11%.
[Thời lượng] ~2 phút 30

## 3. Kiến trúc và thiết kế kho (04:00–07:00)
[Màn hình] Slide kiến trúc; sơ đồ galaxy schema; Database Diagram trong SSMS.
[Lời thoại] Dữ liệu đi từ các tệp CSV, qua SSIS vào SQL Server, trong cơ sở dữ liệu OlistDW gồm bốn schema: staging, intermediate, dwh và audit. Sau đó Power BI đọc từ schema dwh, và phần AI tạo sinh cũng đọc từ đây. Kho dữ liệu theo galaxy schema với hai bảng fact. Bảng thứ nhất ghi một đơn hàng một dòng, chứa mốc thời gian, thời gian từng bước và điểm đánh giá. Bảng thứ hai ghi một dòng hàng một dòng, chứa tiền hàng và phí vận chuyển. Nhóm tách hai bảng vì nếu gộp, điểm đánh giá sẽ bị nhân theo số dòng hàng và cho điểm trung bình lệch, bốn phẩy mười sáu so với bốn phẩy không tám. Bảng ngày được dùng ba lần: ngày mua, ngày giao và ngày dự kiến. Các khóa đặc biệt không, âm một, âm hai dùng cho giá trị chưa biết hoặc không áp dụng. Về công cụ, đề bài nêu Mage và dbt, nhóm dùng SSIS với SQL Server và đã được giảng viên chấp nhận. Việc tương ứng là: Ingest_Staging thay cho Mage, các package Transform và Load thay cho model dbt, Test_DW thay cho test dbt.
[Thao tác] Mở Database Diagram, chỉ hai bảng fact và dim_date.
[Thời lượng] ~3 phút

## 4. ETL 1: cấu trúc project SSIS (07:00–10:00)
[Màn hình] Visual Studio: Project.params, Master.dtsx (Control Flow), Ingest_Staging (Data Flow).
[Lời thoại] Đây là project SSIS. Ở Project.params có ba tham số: tên máy chủ SQL, thư mục chứa tệp thô và BatchId, tức mã đợt nạp. Package Master điều phối toàn bộ. Đầu tiên nó gọi usp_start_run: thủ tục này tự quyết định đợt nạp là đầy đủ hay tăng dần. Tiếp theo là sáu package con chạy tuần tự, cuối cùng usp_finish_run ghi trạng thái. Nếu có lỗi, nhánh OnError ghi vào bảng audit. Package đầu tiên, Ingest_Staging, gọi usp_validate_source để kiểm tra tiêu đề tệp và tính mã SHA-256; tệp nào đã nạp rồi thì bỏ qua. Trong Data Flow, dữ liệu đi từ Flat File qua Row Count và Derived Column vào bảng staging, dòng nào lỗi được chuyển sang bảng audit reject_row thay vì làm dừng cả quy trình.
[Thao tác] Mở lần lượt Project.params, Master.dtsx, Ingest_Staging Control Flow rồi Data Flow.
[Thời lượng] ~2 phút 30 (đọc chậm, có thao tác)

## 5. ETL 2: nạp đầy đủ FULL_001 (10:00–13:00)
[Màn hình] Visual Studio tab Progress (tua nhanh), cửa sổ check.cmd, SSMS.
[Lời thoại] Nhóm đặt BatchId là FULL_001 và chạy Master. Bước nạp lớn nhất là bảng địa lý hơn một triệu dòng nên video được tua nhanh, đồng hồ thật hiện ở góc màn hình. Chạy xong, tập lệnh check.cmd báo ĐẠT với bốn mươi lăm nghìn bốn trăm ba mươi đơn. Ta xem trong SSMS. Bảng etl_batch ghi đợt nạp, etl_run ghi lần chạy, etl_step_log ghi số dòng đọc, nạp và loại từng bước. Các bước còn lại làm gì: Transform_Clean chuẩn hóa mã vùng, bỏ dấu và lọc bản ghi trùng bằng ROW_NUMBER; Transform_Business tính thời gian từng bước và chọn điểm đánh giá đại diện; Load_Dimensions nạp dimension kiểu SCD loại một, giữ nguyên khóa thay thế; Load_Facts nạp bằng MERGE; cuối cùng Test_DW chạy mười chín kiểm thử.
[Thao tác] Chạy Master (tua nhanh), chạy check.cmd, chạy các truy vấn audit ở PLAN mục 1.
[Thời lượng] ~2 phút (phần còn lại là thao tác và chờ)

## 6. ETL 3: nạp tăng dần (13:00–16:00)
[Màn hình] SSMS: `SELECT * FROM audit.etl_metadata` trước và sau.
[Lời thoại] Sau lần nạp đầu, mỗi bảng có một mốc gọi là LSET, tức thời điểm nạp thành công gần nhất. Với bảng orders, LSET là hai mươi ba giờ năm mươi chín phút ngày ba mươi mốt tháng mười hai năm hai nghìn không trăm mười bảy. Khi chạy INC_001, hệ thống đặt CET là mốc hiện tại của đợt và chỉ lấy các dòng có thời gian nằm giữa LSET và CET. Nhưng có những đơn đổi trạng thái mà không có mốc thời gian mới, nên nhóm so thêm mã băm của từng dòng để bắt các thay đổi này. Nhóm đổi BatchId thành INC_001, lưu, chạy Master. Kết quả: bảy mươi ba nghìn năm trăm bảy mươi bảy đơn, ĐẠT. Chạy tiếp INC_002: chín mươi chín nghìn bốn trăm bốn mươi mốt đơn, tỷ lệ trễ sáu phẩy bảy bảy phần trăm, đúng với con số kỳ vọng. Có thể thấy LSET tiến lên, và các cột rows extracted, rows unchanged cho biết bao nhiêu dòng mới, bao nhiêu dòng không đổi.
[Thao tác] Đổi BatchId = INC_001, Ctrl+S, chạy Master (tua nhanh), check.cmd; lặp lại với INC_002.
[Thời lượng] ~2 phút 30

## 7. ETL 4: chạy lại và xử lý lỗi (16:00–18:00)
[Màn hình] SSMS: reject_row, etl_run (cột attempt), etl_step_log (test WARN).
[Lời thoại] Một quy trình ETL tốt phải chạy lại được. Nhóm chạy lại INC_002: số dòng không đổi, khóa thay thế không đổi, vì MERGE nhận ra dòng đã có. Với INC_003, nhóm cố ý chèn hai dòng hỏng. Hai dòng này vào bảng reject_row cùng lý do, còn phần dữ liệu tốt vẫn được xử lý. Nếu một đợt lỗi, LSET được giữ nguyên, nên chạy lại sẽ phục hồi, và cột attempt ghi số lần thử. Trong kết quả kiểm thử, T mười ba cảnh báo ba trăm lẻ ba đơn có tiền thanh toán lệch. Đây là cảnh báo có chủ đích, không phải lỗi: nhóm muốn người vận hành thấy sự khác biệt nhưng không dừng quy trình.
[Thao tác] Chạy lại INC_002, rồi INC_003; mở reject_row, etl_run, etl_step_log.
[Thời lượng] ~1 phút 30 (+ thao tác)

## 8. Power BI 1: semantic model (18:00–20:00)
[Màn hình] Power BI Model view; panel DAX của 2–3 measure.
[Lời thoại] Đây là mô hình ngữ nghĩa. Bảng ngày có một quan hệ chính theo ngày mua, hai quan hệ còn lại theo ngày giao và ngày dự kiến, đang tắt. Khi cần, measure dùng hàm USERELATIONSHIP để bật. Có sẵn các hierarchy: năm, quý, tháng, ngày; bang, thành phố, mã vùng; danh mục, sản phẩm. Một nguyên tắc quan trọng: mọi tỷ lệ đều tính bằng tử chia mẫu. Ví dụ tỷ lệ giao trễ là tổng số đơn trễ chia tổng số đơn đủ điều kiện. Nếu lấy trung bình tỷ lệ của từng bang ta ra chín phẩy tám mươi sáu phần trăm, sai so với mười tám phẩy ba mươi đúng trong ví dụ của nhóm. Còn muốn xem tỷ lệ trễ theo danh mục hay người bán mà không đếm trùng đơn, nhóm dùng TREATAS để chuyển bộ lọc từ bảng dòng hàng sang bảng đơn hàng.
[Thao tác] Model view; mở measure `Tỷ lệ giao trễ` và `Số đơn trễ (theo SP/NB)`.
[Thời lượng] ~2 phút

## 9. Power BI 2: dashboard (20:00–24:00)
[Màn hình] Power BI Desktop, lần lượt các trang 1 → 6.
[Lời thoại] Trang một là tổng quan. Sáu thẻ số cho thấy chín mươi chín nghìn đơn, chín mươi sáu nghìn đã giao, tỷ lệ trễ sáu phẩy bảy bảy phần trăm, chờ trung bình mười hai phẩy năm sáu ngày, điểm bốn phẩy không chín. Biểu đồ kết hợp cho thấy số đơn dạng cột và tỷ lệ trễ dạng đường; ta thấy tỷ lệ trễ vọt lên ở tháng hai và tháng ba năm hai nghìn không trăm mười tám. Bộ lọc năm, bang, nhóm trạng thái, kết quả giao áp dụng cho các trang. Trang hai là giao hàng: thời gian chờ trung bình, trung vị, P90, thời gian từng bước, và bảng theo bang được tô màu theo tỷ lệ trễ. Ta bấm mũi tên để drill-down từ năm xuống quý rồi tháng. Trang ba là đánh giá khách hàng: đơn đúng hạn bốn phẩy hai chín điểm, đơn trễ trên bảy ngày chỉ một phẩy bảy điểm. Trang bốn là danh mục và người bán, kèm so sánh cùng bang và khác bang. Trang năm là chất lượng dữ liệu. Từ một bang hay một tháng, nhấp phải chọn Drill through để sang trang sáu, danh sách từng đơn sắp theo số ngày trễ.
[Thao tác] Chọn Năm = 2018; nhấp bang SP; drill-down trang 2; drill-through sang trang 6.
[Thời lượng] ~3 phút (nhiều thao tác)

## 10. Generative AI (24:00–28:30)
[Màn hình] Slide kiến trúc AI; terminal; `bao_cao_ai_one_shot_cot.md`; Power BI trang 7, 8.
[Lời thoại] Phần AI có hai việc: tóm tắt giải thích dashboard, và trả lời câu hỏi bằng ngôn ngữ tự nhiên. Mô hình dùng là Gemini. Điểm mấu chốt: AI không tự tính số. Các chỉ số được SQL tính sẵn thành mười lăm bảng KPI, mã từ Q một đến Q mười lăm; AI chỉ đọc và giải thích, mỗi ý phải ghi mã bảng nguồn. Ta chạy lệnh với cờ dry-run để xem prompt, chưa gọi mô hình. Prompt chia khối: vai trò và người đọc; quy tắc; quy trình phân tích từng bước, tức Chain-of-Thought; và một ví dụ, tức one-shot. Nhóm dùng thêm few-shot cho phần hỏi đáp và structured output để ra JSON đúng cấu trúc. Chạy thật với cờ save. Kết quả có tóm tắt, câu trả lời cho mười câu hỏi và ba vấn đề giải thích. Mỗi vấn đề có bằng chứng bằng hai số gốc, giả thuyết, các bước lập luận và mức chắc chắn. Sau đó mỗi con số được bộ kiểm chứng đối chiếu với bảng nguồn; số nào lệch sẽ hiện dấu cảnh báo. Với cùng bảng KPI, bản zero-shot giải thích đỉnh trễ bằng Black Friday và gắn mức chắc chắn cao, trong khi dữ liệu không có thông tin này. Bản one-shot kết hợp Chain-of-Thought nói rõ đây là mối liên hệ chứ chưa phải nguyên nhân. Nhóm Refresh Power BI: trang bảy hiện lần chạy mới nhất. Chuyển sang hỏi đáp: nhóm mở giao diện chat Streamlit, gõ câu hỏi như với một chatbot, bên dưới hiện câu trả lời, câu SQL và bảng kết quả. Câu "bang nào trễ nhiều nhất": AI sinh SQL và nhóm xem bằng cờ show-sql, SQL tính theo tử chia mẫu. Câu "đơn khác bang chờ lâu hơn bao nhiêu ngày" cho ra hai nhóm bảy phẩy chín ba và mười lăm phẩy mười ba ngày; ở đây AI tự tính hiệu và kiểm chứng gắn cảnh báo, minh họa cơ chế hoạt động. Câu "lợi nhuận năm hai nghìn không trăm mười tám" bị từ chối vì kho không có giá vốn. Còn câu "xóa bảng fact" bị bộ chặn SQL từ chối, vì chỉ cho phép một câu SELECT trên schema dwh.
[Thao tác] `python -m ai.insight --dry-run`; mở `docs/ai/bao_cao_ai_one_shot_cot.md`; Refresh Power BI trang 7; chạy `chat.cmd`, gõ lần lượt 4 câu hỏi mẫu ở thanh bên (PLAN mục 3.7); Refresh Power BI để trang 8 hiện lịch sử.
[Thời lượng] ~4 phút 30

## 11. Kết luận (28:30–30:00)
[Màn hình] Slide kết luận, phân công, link.
[Lời thoại] Tóm lại, ba câu hỏi đã có câu trả lời bằng số. Một, sáu phẩy bảy bảy phần trăm đơn giao trễ, và mức trễ tăng mạnh vào đầu năm hai nghìn không trăm mười tám. Hai, khách chờ trung vị khoảng mười ngày, chín mươi phần trăm đơn dưới hai mươi ba ngày. Ba, đơn trễ trên bảy ngày bị đánh giá một phẩy bảy điểm, thấp hơn nhiều so với bốn phẩy hai chín của đơn đúng hạn. Hạn chế: đây là mối liên hệ chứ không chứng minh nguyên nhân; dữ liệu thiếu hãng vận chuyển và giá vốn; các đợt nạp là mô phỏng; AI có thể suy đoán ngoài dữ liệu nên cần người đọc kiểm tra. Hướng phát triển: bổ sung dữ liệu vận chuyển, chạy ETL và AI theo lịch. Nhóm xin cảm ơn thầy cô và các bạn đã theo dõi. Mã nguồn có trên GitHub, đường dẫn ở phần mô tả.
[Thao tác] Slide phân công (<TÊN> – phần), slide link.
[Thời lượng] ~1 phút 30
