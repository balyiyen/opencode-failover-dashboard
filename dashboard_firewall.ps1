# OpenCode Dashboard icin erisim kurallari (TCP 8089): yerel ag + Tailscale.
# Yonetici haklariyla calistirir; gerekirse UAC onayi cikar.
$lanRule = "OpenCode Dashboard 8089"
$tsRule = "OpenCode Dashboard 8089 (Tailscale)"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $isAdmin) {
    Start-Process powershell -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`"" -Verb RunAs
    exit
}

# Yerel ag (Private) kurali
if (Get-NetFirewallRule -DisplayName $lanRule -ErrorAction SilentlyContinue) {
    Write-Host "Kural zaten var: $lanRule"
} else {
    New-NetFirewallRule -DisplayName $lanRule -Direction Inbound -LocalPort 8089 -Protocol TCP -Action Allow -Profile Private | Out-Null
    Write-Host "Guvenlik duvari kurali eklendi: $lanRule (TCP 8089, Private)"
}

# Tailscale (100.64.0.0/10) kurali: Tailscale arayuzu bazen Public profilde gorunebilir.
$existingTs = Get-NetFirewallRule -DisplayName $tsRule -ErrorAction SilentlyContinue
if ($existingTs) {
    Set-NetFirewallRule -DisplayName $tsRule -Direction Inbound -Action Allow -Profile Any -Enabled True | Out-Null
    Set-NetFirewallAddressFilter -AssociatedNetFirewallRule $existingTs -RemoteAddress "100.64.0.0/10" | Out-Null
    Write-Host "Kural guncellendi: $tsRule"
} else {
    New-NetFirewallRule -DisplayName $tsRule -Direction Inbound -LocalPort 8089 -Protocol TCP -Action Allow -Profile Any -RemoteAddress "100.64.0.0/10" | Out-Null
    Write-Host "Guvenlik duvari kurali eklendi: $tsRule (TCP 8089, 100.64.0.0/10)"
}

Get-NetFirewallRule -DisplayName ($lanRule, $tsRule) -ErrorAction SilentlyContinue | Select-Object DisplayName, Enabled, Direction, Action, Profile | Format-Table -AutoSize

$lanIp = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.IPAddress -ne '127.0.0.1' -and $_.PrefixOrigin -ne 'WellKnown' -and $_.IPAddress -notlike '100.*'
} | Select-Object -First 1).IPAddress
$tsIp = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
    $_.IPAddress -like '100.*' -and $_.PrefixOrigin -ne 'WellKnown'
} | Select-Object -First 1).IPAddress

Write-Host ""
if ($lanIp) {
    Write-Host "Ayni agdan acilacak adres: http://$lanIp`:8089"
}
if ($tsIp) {
    Write-Host "Tailscale (uzaktan): http://$tsIp`:8089"
} else {
    Write-Host "Tailscale IP bulunamadi. Uzaktan erisim icin Tailscale kurup acin: https://tailscale.com/download"
}

Write-Host ""
Read-Host "Kapatmak icin Enter'a basin"
