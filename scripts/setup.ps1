# Chuẩn bị mọi thứ trước khi chạy SSIS. Cách dễ nhất: nhấp đúp setup.cmd ở thư mục gốc repo.
#   setup.cmd                                   tự tìm máy chủ SQL
#   setup.cmd -Server "localhost\SQLEXPRESS"    chỉ định máy chủ
# Chạy lại nhiều lần được: kho dwh và lịch sử nạp giữ nguyên, chỉ bảng trung gian bị tạo lại.
param([string]$Server)
. (Join-Path $PSScriptRoot 'common.ps1')

function Find-Python {
    $ErrorActionPreference = 'Continue'   # python giả của Microsoft Store ghi ra stderr
    foreach ($name in 'py -3', 'python') {
        $parts = @($name -split ' ')
        if (-not (Get-Command $parts[0] -ErrorAction SilentlyContinue)) { continue }
        $extra = @($parts | Select-Object -Skip 1)
        $version = & $parts[0] @extra -c 'import sys; print(sys.version_info[0] * 100 + sys.version_info[1])' 2>$null
        if ($LASTEXITCODE -eq 0 -and [int]"$version" -ge 310) {
            return [pscustomobject]@{ Exe = $parts[0]; Extra = $extra }
        }
    }
}

function Invoke-Python([string[]]$Arguments) {
    $extra = @($python.Extra)
    & $python.Exe @extra @Arguments | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Lệnh python $($Arguments -join ' ') bị lỗi (xem thông báo ở trên)." }
}

# Các instance SQL Server cài trên máy, theo tên dùng để kết nối.
function Get-SqlServerNames {
    $key = 'HKLM:\SOFTWARE\Microsoft\Microsoft SQL Server\Instance Names\SQL'
    if (-not (Test-Path $key)) { return }
    foreach ($name in (Get-Item $key).Property) {
        if ($name -eq 'MSSQLSERVER') { 'localhost' } else { "localhost\$name" }
    }
}

try {
    Write-Step '1/6 Kiểm tra phần mềm'
    if ($repo -match '[&<>]') { throw "Đường dẫn repo có ký tự & < >: $repo. Chuyển sang thư mục khác, ví dụ D:\bi-genai." }
    if ($repo -match 'OneDrive') { Write-Warn 'Repo nằm trong OneDrive, dễ lỗi đọc file. Nên chuyển sang ví dụ D:\bi-genai.' }
    if (Get-Process devenv -ErrorAction SilentlyContinue) { throw 'Visual Studio đang mở. Lưu và đóng lại rồi chạy setup.cmd lần nữa.' }
    if (Get-Process PBIDesktop -ErrorAction SilentlyContinue) { throw 'Power BI Desktop đang mở. Lưu và đóng lại rồi chạy setup.cmd lần nữa.' }

    $python = Find-Python
    if (-not $python) { throw 'Chưa có Python 3.10 trở lên. Cài theo docs\cai-dat-windows.md mục 5, nhớ tick "Add python.exe to PATH".' }
    Write-Ok 'Python'

    if (-not $Server) {
        $names = @(Get-SqlServerNames)
        if ($names.Count -eq 0) { throw 'Chưa cài SQL Server trên máy này. Xem docs\cai-dat-windows.md mục 2.' }
        $Server = $names[0]
        if ($names.Count -gt 1) {
            Write-Host '  Máy có nhiều SQL Server:'
            for ($i = 0; $i -lt $names.Count; $i++) { Write-Host "    $($i + 1). $($names[$i])" }
            $choice = 0
            while ($choice -lt 1 -or $choice -gt $names.Count) {
                [void][int]::TryParse((Read-Host '  Gõ số thứ tự muốn dùng rồi Enter'), [ref]$choice)
            }
            $Server = $names[$choice - 1]
        }
    }
    $instance = if ($Server -match '\\(.+)$') { $Matches[1] } else { 'MSSQLSERVER' }
    $service = if ($instance -eq 'MSSQLSERVER') { 'MSSQLSERVER' } else { 'MSSQL$' + $instance }
    $svc = Get-Service -Name $service -ErrorAction SilentlyContinue
    if (-not $svc) { throw "Không thấy dịch vụ $service. SQL Server phải cài trên chính máy này; kiểm tra lại tên máy chủ '$Server'." }
    if ($svc.Status -ne 'Running') {
        try { Start-Service -Name $service }
        catch { throw "SQL Server ($service) đang tắt. Mở services.msc, nhấp phải dịch vụ này, chọn Start, rồi chạy lại." }
    }
    $conn = Connect-Sql $Server 'master'
    $version = (Invoke-Sql $conn "SELECT CAST(SERVERPROPERTY('ProductMajorVersion') AS int) AS v, IS_SRVROLEMEMBER('sysadmin') AS a")
    $row = @($version)[0]
    if ($row.v -lt 16) { throw "SQL Server trên $Server quá cũ. Cần bản 2022 hoặc 2025." }
    if ($row.a -ne 1) { throw "Tài khoản Windows này không phải quản trị (sysadmin) của $Server. Đăng nhập bằng tài khoản đã cài SQL Server." }
    Write-Ok "SQL Server: $Server"

    # Ba thứ dưới chỉ dùng ở bước sau, nên thiếu thì nhắc chứ không dừng.
    $vsRoots = @(Get-ChildItem "$env:ProgramFiles\Microsoft Visual Studio\2022" -Directory -ErrorAction SilentlyContinue)
    if ($vsRoots.Count -eq 0) { Write-Warn 'Không thấy Visual Studio 2022 (docs\cai-dat-windows.md mục 4).' }
    elseif (-not ($vsRoots | Where-Object { Test-Path (Join-Path $_.FullName 'Common7\IDE\CommonExtensions\Microsoft\SSIS') })) {
        Write-Warn 'Không thấy extension SSIS trong Visual Studio 2022 (docs\cai-dat-windows.md mục 4). Đã cài rồi thì bỏ qua.'
    } else { Write-Ok 'Visual Studio 2022 và SSIS' }
    if ((Test-Path "$env:ProgramFiles\Microsoft Power BI Desktop\bin\PBIDesktop.exe") -or
        (Get-Command PBIDesktopStore.exe -ErrorAction SilentlyContinue)) { Write-Ok 'Power BI Desktop' }
    else { Write-Warn 'Không thấy Power BI Desktop (docs\cai-dat-windows.md mục 7). Đã cài rồi thì bỏ qua.' }

    Write-Step '2/6 Giải nén và tạo dữ liệu 4 batch (vài phút)'
    $raw = Join-Path $repo 'data\raw'
    $batches = Join-Path $repo 'data\batches'
    if (@(Get-ChildItem $raw -Filter *.csv -ErrorAction SilentlyContinue).Count -lt 9) {
        Expand-Archive -Path (Join-Path $repo 'data\olist-brazilian-ecommerce.zip') -DestinationPath $raw -Force
    }
    $env:PYTHONUTF8 = '1'
    Push-Location $repo
    try {
        Invoke-Python 'scripts\make_batches.py'
        Invoke-Python 'scripts\make_test_batch.py'
    } finally { Pop-Location }
    Write-Ok 'Đã có FULL_001, INC_001, INC_002, INC_003'

    Write-Step '3/6 Cho SQL Server quyền đọc dữ liệu'
    $account = "NT SERVICE\$service"
    & icacls.exe $batches /grant "${account}:(OI)(CI)RX" /T /C /Q | Out-Host
    if ($LASTEXITCODE -ne 0) { Write-Warn "Không cấp được quyền cho $account; thử đọc file ngay dưới đây." }
    $probe = (Join-Path $batches 'FULL_001\olist_orders_dataset.csv').Replace("'", "''")
    try { [void](Invoke-Sql $conn "SELECT DATALENGTH(BulkColumn) AS n FROM OPENROWSET(BULK N'$probe', SINGLE_BLOB) f") }
    catch { throw "SQL Server không đọc được $probe. Chuyển repo sang ví dụ D:\bi-genai rồi chạy lại. Chi tiết: $($_.Exception.Message)" }
    Write-Ok 'SQL Server đọc được file CSV'

    Write-Step '4/6 Tạo database OlistDW'
    $files = '00_database', '01_audit', '02_staging', '04_ingest_helpers', '05_transform_tables',
             '06_dwh_tables', '07_etl_procs', '08_ingest_ssis', '09_ai_insight'
    foreach ($f in $files) {
        try { Invoke-SqlFile $conn (Join-Path $repo "sql_server\$f.sql") }
        catch { throw "File sql_server\$f.sql bị lỗi: $($_.Exception.Message)" }
        Write-Ok "$f.sql"
    }
    $conn.Dispose()

    Write-Step '5/6 Điền tham số cho SSIS, Power BI và AI'
    Invoke-Python 'ssis\tools\register_packages.py', '--server', $Server
    $expr = Join-Path $repo 'powerbi\OlistDW.SemanticModel\definition\expressions.tmdl'
    $text = [IO.File]::ReadAllText($expr)
    $new = [regex]::Replace($text, '(?m)^(expression SqlServer = ")[^"]*(")', { param($m) $m.Groups[1].Value + $Server + $m.Groups[2].Value })
    if ($new -notmatch [regex]::Escape("expression SqlServer = `"$Server`"")) { throw "Không sửa được SqlServer trong $expr" }
    if ($new -ne $text) { [IO.File]::WriteAllText($expr, $new, $utf8) }
    Write-Ok 'Power BI: SqlServer'
    [Environment]::SetEnvironmentVariable('OLIST_SQL_SERVER', $Server, 'User')
    Write-Ok 'AI: biến môi trường OLIST_SQL_SERVER (mở lại PowerShell để nhận)'

    Write-Step '6/6 XONG. Làm tiếp bằng tay:'
    Write-Host @'
  1. Mở ssis\OlistETL\OlistETL.sln bằng Visual Studio 2022.
  2. Mở Project.params, kiểm tra BatchId = FULL_001.
  3. Nhấp phải Master.dtsx, chọn Execute Package, chờ tick xanh hết, rồi bấm Shift+F5.
  4. Đổi BatchId thành INC_001, Ctrl+S, chạy lại bước 3. Sau đó làm tương tự với INC_002.
  5. Nhấp đúp check.cmd để kiểm tra kết quả.
  6. Mở powerbi\OlistDW.pbip, bấm Refresh.
'@
    exit 0
}
catch {
    Write-Host ''
    Write-Bad $_.Exception.Message
    Write-Host '  Sửa xong thì chạy lại setup.cmd.'
    exit 1
}
