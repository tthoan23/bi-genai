# So kết quả trong kho với số đúng của batch vừa chạy. Chỉ đọc, không sửa dữ liệu.
# Cách dễ nhất: nhấp đúp check.cmd ở thư mục gốc repo sau mỗi lần chạy Master.
param([string]$Server)
. (Join-Path $PSScriptRoot 'common.ps1')
$script:failed = 0

function Test-Value([string]$Name, $Actual, [decimal]$Expected) {
    if ($Actual -isnot [DBNull] -and $null -ne $Actual -and [decimal]$Actual -eq $Expected) { Write-Ok "$Name = $Actual" }
    else { Write-Bad "$Name = $Actual, đúng phải là $Expected"; $script:failed++ }
}

try {
    if (-not $Server) {
        $params = [IO.File]::ReadAllText((Join-Path $repo 'ssis\OlistETL\OlistETL\Project.params'))
        $m = [regex]::Match($params, '(?s)SSIS:Name="SqlServerName">.*?SSIS:Name="Value">([^<]*)<')
        $Server = $m.Groups[1].Value
    }
    Write-Step "Kiểm tra OlistDW trên $Server"
    try { $conn = Connect-Sql $Server 'OlistDW' }
    catch { throw "Không kết nối được OlistDW trên $Server. Đã chạy setup.cmd chưa? Chi tiết: $($_.Exception.Message)" }

    $run = @(Invoke-Sql $conn 'SELECT TOP (1) run_id, batch_id, status, error_message FROM audit.etl_run ORDER BY run_id DESC')
    if ($run.Count -eq 0) { throw 'Chưa chạy Master.dtsx lần nào. Mở Visual Studio và chạy với BatchId = FULL_001.' }
    $run = $run[0]
    if ($run.status -ne 'SUCCESS') { throw "Lần chạy cuối ($($run.batch_id)) có trạng thái $($run.status). $($run.error_message)" }
    Write-Ok "Lần chạy cuối: $($run.batch_id) SUCCESS"

    $orders = @{ FULL_001 = 45430; INC_001 = 73577; INC_002 = 99441; INC_003 = 99441 }
    if (-not $orders.ContainsKey($run.batch_id)) { throw "Không có số đối chiếu cho batch $($run.batch_id)." }

    $r = @(Invoke-Sql $conn @'
SELECT (SELECT COUNT(*) FROM dwh.fact_order_experience) AS don,
       (SELECT COUNT(*) FROM dwh.fact_order_item) AS dong_hang,
       (SELECT SUM(price_amount) FROM dwh.fact_order_item) AS tien_hang,
       (SELECT COUNT(*) FROM intermediate.cln_geolocation) AS geo,
       (SELECT CAST(100.0 * SUM(late_count) / NULLIF(SUM(delivery_eligible_count), 0) AS decimal(5,2)) FROM dwh.fact_order_experience) AS tre,
       (SELECT CAST(AVG(1.0 * representative_review_score) AS decimal(4,2)) FROM dwh.fact_order_experience) AS diem
'@)[0]
    Test-Value 'Số đơn' $r.don $orders[$run.batch_id]
    Test-Value 'Số dòng geolocation sau làm sạch' $r.geo 720460
    if ($run.batch_id -in 'INC_002', 'INC_003') {
        Test-Value 'Số dòng hàng' $r.dong_hang 112650
        Test-Value 'Tỷ lệ giao trễ (%)' $r.tre 6.77
        Test-Value 'Điểm đánh giá trung bình' $r.diem 4.09
        Test-Value 'Tiền hàng (BRL)' $r.tien_hang 13591643.70
    }

    $tests = @(Invoke-Sql $conn "SELECT table_name, status, rows_rejected, error_message FROM audit.etl_step_log WHERE step = 'test' AND run_id = $($run.run_id)")
    if ($tests.Count -eq 0) { Write-Bad 'Không thấy kết quả của Test_DW'; $script:failed++ }
    foreach ($t in $tests) {
        if ($t.status -eq 'FAIL') { Write-Bad "$($t.table_name): $($t.error_message)"; $script:failed++ }
        elseif ($t.status -eq 'WARN') { Write-Warn "$($t.table_name): $($t.rows_rejected) $($t.error_message)" }
    }
    $conn.Dispose()

    $next = @{ FULL_001 = 'INC_001'; INC_001 = 'INC_002' }[[string]$run.batch_id]
    if ($script:failed) { throw "Có $($script:failed) mục không đúng (các dòng [LỖI] ở trên)." }
    Write-Host "`nKẾT QUẢ: ĐẠT" -ForegroundColor Green
    if ($next) { Write-Host "Việc tiếp theo: đổi BatchId thành $next trong Project.params rồi chạy lại Master.dtsx." }
    else { Write-Host 'ETL đã đủ. Việc tiếp theo: mở powerbi\OlistDW.pbip và bấm Refresh.' }
    exit 0
}
catch {
    Write-Host ''
    Write-Bad $_.Exception.Message
    exit 1
}
