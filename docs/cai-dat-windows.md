# Cài đặt môi trường SSIS (Windows)

Toàn bộ hệ thống (SQL Server, SSIS, Power BI Desktop) chỉ chạy trên **Windows x64**.
SQL Server phải **cài trên máy**, không dùng bản Docker: các thủ tục nạp dữ liệu đọc file CSV bằng
`OPENROWSET(BULK ...)` theo đường dẫn Windows.

## 1. SQL Server 2022 Developer
1. Vào microsoft.com/sql-server/sql-server-downloads, mục **Developer**, bấm **Download now**.
2. Chạy file tải về, chọn **Basic**, bấm **Accept**, rồi **Install**.
3. Màn hình cuối, bấm **Install SSMS** nếu chưa có SSMS.
Mặc định: instance `localhost`, đăng nhập Windows Authentication.

## 2. SSMS 22
Mở SSMS, kết nối: Server name `localhost`, Authentication **Windows Authentication**,
tick **Trust server certificate**, bấm **Connect**.

## 3. Visual Studio 2022 và SSIS
Dùng bản 2022. Visual Studio 2026 dùng chung extension nhưng có người báo lỗi khi triển khai.
1. Cài Visual Studio 2022 Community (workload nào cũng được).
2. Mở VS, menu **Extensions > Manage Extensions > Online**, tìm
   **SQL Server Integration Services Projects 2022+**, bấm **Download**.
3. Đóng hết VS, cửa sổ VSIX Installer hiện ra, bấm **Modify**.
4. Kiểm tra: **File > New > Project**, gõ "Integration Services" phải thấy template.

Project kết nối database bằng **Microsoft OLE DB Driver for SQL Server** (`MSOLEDBSQL`), thường đã có sẵn
khi cài SQL Server hoặc SSMS. Nếu **Test Connection** báo thiếu provider, tải và cài driver này từ trang Microsoft.

## 4. Python
Dùng để tạo dữ liệu batch mô phỏng (`scripts/make_batches.py`, `scripts/make_test_batch.py`),
đăng ký package (`ssis/tools/register_packages.py`) và chạy phần AI (`ai/`).
Các script ETL chỉ dùng thư viện chuẩn; phần AI cần `pip install -r ai\requirements.txt`.
1. Cài Python 3.10 trở lên từ python.org, tick **Add python.exe to PATH**.
2. Kiểm tra (PowerShell): `python --version`.

## 5. ODBC Driver 18 (cho phần AI)
Tải "Microsoft ODBC Driver 18 for SQL Server" (msodbcsql.msi) từ trang Microsoft và cài.
Kiểm tra (PowerShell): `Get-OdbcDriver -Name "ODBC Driver 18*"`

## 6. Power BI Desktop
Cài từ Microsoft Store (tìm "Power BI Desktop") hoặc trang powerbi.microsoft.com/desktop.
Dùng để mở `powerbi/OlistDW.pbip` (bản từ 2024 trở lên).

## 7. Giới hạn bộ nhớ SQL Server (khuyến nghị cho máy ~8 GB)
Chạy cùng lúc SQL Server, Visual Studio và Power BI sẽ chậm. Trong SSMS, New Query, chạy:

    EXEC sp_configure 'show advanced options', 1; RECONFIGURE;
    EXEC sp_configure 'max server memory (MB)', 2048; RECONFIGURE;
