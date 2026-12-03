param(
    [string]$Python = 'python',
    [ValidateSet('serve','instructor','test')][string]$Mode = 'serve',
    [string]$Username,
    [string]$Name
)
# Each launch reopens the same local pilot database.
$previousData = $env:PROMATH_DATA
try {
    $env:PROMATH_DATA = Join-Path $env:LOCALAPPDATA 'PROMATH\winter-pilot-v1'
    & (Join-Path $PSScriptRoot 'start.ps1') -Python $Python -Mode $Mode -Username $Username -Name $Name -BindAddress '127.0.0.1' -Port 18765
} finally {
    $env:PROMATH_DATA = $previousData
}
