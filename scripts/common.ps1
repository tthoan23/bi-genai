# Hàm dùng chung cho setup.ps1 và check.ps1. Chạy được trên Windows PowerShell 5.1.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$utf8 = New-Object Text.UTF8Encoding($false)

function Write-Step($text) { Write-Host "`n== $text" -ForegroundColor Cyan }
function Write-Ok($text)   { Write-Host "  [ĐẠT]  $text" -ForegroundColor Green }
function Write-Warn($text) { Write-Host "  [CHÚ Ý] $text" -ForegroundColor Yellow }
function Write-Bad($text)  { Write-Host "  [LỖI]  $text" -ForegroundColor Red }

function Connect-Sql([string]$Server, [string]$Database) {
    $conn = New-Object System.Data.SqlClient.SqlConnection
    $conn.ConnectionString = "Data Source=$Server;Initial Catalog=$Database;Integrated Security=SSPI;TrustServerCertificate=True;Connect Timeout=15"
    $conn.Open()
    return $conn
}

# Chạy một câu SQL. Lệnh trả về các dòng kết quả (DataRow).
function Invoke-Sql($Conn, [string]$Sql) {
    $cmd = $Conn.CreateCommand()
    $cmd.CommandText = $Sql
    $cmd.CommandTimeout = 0
    $table = New-Object System.Data.DataTable
    $reader = $cmd.ExecuteReader()
    try { $table.Load($reader) } finally { $reader.Dispose(); $cmd.Dispose() }
    return $table.Rows
}

# Chạy một file .sql, tách theo dòng GO như SSMS. Đọc file bằng UTF-8 để không hỏng tiếng Việt.
function Invoke-SqlFile($Conn, [string]$Path) {
    $text = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
    foreach ($batch in [regex]::Split($text, '(?im)^[ \t]*GO[ \t]*\r?$')) {
        if (-not $batch.Trim()) { continue }
        $cmd = $Conn.CreateCommand()
        $cmd.CommandText = $batch
        $cmd.CommandTimeout = 0
        try { [void]$cmd.ExecuteNonQuery() } finally { $cmd.Dispose() }
    }
}
