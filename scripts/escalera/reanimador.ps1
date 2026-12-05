# Reanimador de cadenas (03-12-2026): WSL se cae con Wsl/Service/E_UNEXPECTED en las cadenas largas (02-12, 18:19;
# 03-12, ~14:15 y ~15:37). Cada 5 min mira los logs; si ninguno cambia en 25 min y la cadena no ha terminado,
# comprueba WSL: si no responde, wsl --shutdown; en ambos casos relanza la cadena (idempotente) con setsid nohup.
# Uso: powershell -File reanimador.ps1 -Cadena apertura10b -Logs apertura10_mundos.log,ap10_pausa_diag.log -Fin ap10_s30_hecho,ap10_diag_no
param([string]$Cadena, [string[]]$Logs, [string[]]$Fin, [int]$MaxMin = 25)
# Con -File, «a,b» llega como UNA cadena, no como lista (fallo del 03-12: el reanimador no vio la caída de las 18:49).
$Logs = $Logs | ForEach-Object { $_ -split ',' } | Where-Object { $_ }
$Fin = $Fin | ForEach-Object { $_ -split ',' } | Where-Object { $_ }
$R = 'D:\Development\panspermia\runs\fase1d'
$bit = Join-Path $R 'reanimador.log'
function Write-Bit($t) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $t" | Out-File -Append -Encoding utf8 $bit }
Write-Bit "inicio: cadena $Cadena; logs $($Logs -join ' | '); fin $($Fin -join ' | ')"
while ($true) {
  if ($Fin | Where-Object { Test-Path (Join-Path $R $_) }) { Write-Bit "fin de $Cadena"; break }
  $t = $Logs | ForEach-Object { $p = Join-Path $R $_; if (Test-Path $p) { (Get-Item $p).LastWriteTime } } | Sort-Object -Descending | Select-Object -First 1
  if ($t -and ((Get-Date) - $t).TotalMinutes -gt $MaxMin) {
    $vivo = $false
    # --exec, sin bash intermedio: con «bash -lc "pgrep -f ..."» pgrep encontraba a su propio bash padre y la
    # cadena parecía viva siempre (fallo del 03-12 y del 04-12: tras un relanzamiento fallido no volvía a actuar).
    try { $o = wsl -d Ubuntu-24.04 --exec pgrep -f "experiment run|escalera/$Cadena.sh"; $vivo = ($LASTEXITCODE -eq 0) -and $o } catch {}
    if (-not $vivo) {
      Write-Bit "log parado desde $t; WSL o cadena caídos: reinicio"
      wsl --shutdown; Start-Sleep -Seconds 10
      # Lanzador en script con --exec: «wsl -- bash -lc "<orden>"» pasaba por el intérprete por defecto y la cadena
      # relanzada no arrancaba (03-12 23:59 y 04-12 13:53).
      $o = wsl -d Ubuntu-24.04 --exec bash /mnt/d/Development/panspermia/scripts/escalera/lanzar.sh $Cadena
      Write-Bit "relanzamiento de ${Cadena}: $o"
      Start-Sleep -Seconds 600
    }
  }
  Start-Sleep -Seconds 300
}
