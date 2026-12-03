# ============================================================
#  desktop_kratice.ps1 - ustvari desktop ikone za lokalna app-a
#    srednja_sola  (FastAPI, port 8500)   poganja start.cmd
#    tekmovanja    (FastAPI, port 8000)   poganja zagon.cmd
#  Pohodi iz kateregakoli imenika; avtomatsko najde oba repo-ja,
#  ali pa podas poti kot parameter:
#      powershell -ExecutionPolicy Bypass -File .\desktop_kratice.ps1
#      powershell -ExecutionPolicy Bypass -File .\desktop_kratice.ps1 `-srednja "C:\Pot\srednja_sola" `-tekmovanja "C:\Pot\tekmovanja"
#  Naredi na namizju:
#    - srednja_sola.lnk  (dvoklik -> zazene app + odpre brskalnik)
#    - tekmovanja.lnk
#  POZOR: datoteka je namenoma ASCII-only (PS 5.1 cp1252 past).
# ============================================================
param(
    [string]$srednja = "",
    [string]$tekmovanja = ""
)

$ErrorActionPreference = "Stop"

# --- poisci repo v znanih lokacijah / argumentih ---
function Find-Repo {
    param([string]$Name, [string]$Given)
    if ($Given -and (Test-Path $Given)) { return (Resolve-Path $Given).Path }
    $userHome = [Environment]::GetFolderPath("UserProfile")
    $cands = @(
        (Join-Path $userHome "GitHub\$Name"),
        (Join-Path $userHome "Documents\GitHub\$Name"),
        (Join-Path $userHome "forgejo\opensource\$Name"),
        (Join-Path $userHome "forgejo\$Name"),
        (Join-Path $userHome "Desktop\$Name"),
        "C:\GitHub\$Name",
        "C:\Matej\GitHub\$Name",
        "D:\$Name"
    )
    $found = $null
    foreach ($c in $cands) { if (Test-Path $c) { $found = $c; break } }
    if (-not $found) {
        $top = Get-ChildItem -Path $userHome -Directory -Recurse -Depth 2 -ErrorAction SilentlyContinue |
               Where-Object { $_.Name -eq $Name } | Select-Object -First 1
        if ($top) { $found = $top.FullName }
    }
    return $found
}

$dirS = Find-Repo "srednja_sola" $srednja
$dirT = Find-Repo "tekmovanja"   $tekmovanja

Write-Host "srednja_sola : $dirS"
Write-Host "tekmovanja   : $dirT"

if (-not $dirS -and -not $dirT) {
    Write-Host "NOBEN repo ni najden. Podaj poti z -srednja in -tekmovanja." -ForegroundColor Red
    exit 1
}

$Desktop = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell

function New-Launcher {
    param([string]$Name, [string]$Repo, [string]$CmdFile, [string]$Url, [string]$LnkPath, [string]$WrapperPath)
    if (-not (Test-Path (Join-Path $Repo $CmdFile))) {
        Write-Host "OPOZORILO: manjka $CmdFile v $Repo - preskocim" -ForegroundColor Yellow
        return
    }
    # wrapper .cmd na namizju: pocakaj malo (app se dviga), potem odpri brskalnik.
    $lines = @(
        "@echo off",
        "start `"$($Name) server`" /D `"$Repo`" cmd /k `"$Repo\$CmdFile`"",
        "ping 127.0.0.1 -n 6 > nul",
        "start `"`" `"$Url`"",
        "exit"
    )
    Set-Content -Path $WrapperPath -Value $lines -Encoding Ascii

    $lnk = $ws.CreateShortcut($LnkPath)
    $lnk.TargetPath = $WrapperPath
    $lnk.WorkingDirectory = $Repo
    $lnk.Description = "$Name lokalni app"
    $lnk.IconLocation = "shell32.dll,13"
    $lnk.Save()

    Write-Host "Ustvarjena ikona: $LnkPath"
}

if ($dirS) { New-Launcher "srednja_sola" $dirS "start.cmd" "http://127.0.0.1:8500" (Join-Path $Desktop "srednja_sola.lnk") (Join-Path $Desktop "srednja_sola_run.cmd") }
if ($dirT) { New-Launcher "tekmovanja"   $dirT "zagon.cmd"  "http://127.0.0.1:8000" (Join-Path $Desktop "tekmovanja.lnk")  (Join-Path $Desktop "tekmovanja_run.cmd") }

Write-Host ""
Write-Host "KONEC. Dve ikoni sta na namizju. Dvoklik zazene app in odpre"
Write-Host "brskalnik. Ce premescis repo, izbrisi ikone (in run.cmd na"
Write-Host "namizju) ter skripto zaeni znova."