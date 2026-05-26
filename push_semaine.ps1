# push_semaine.ps1 - Extrait et pousse les donnees de la semaine du 31/03/2021

$dates = @('20210329','20210330','20210331','20210401','20210402','20210403','20210404')

foreach ($date in $dates) {
    Write-Host ''
    Write-Host "======================================" -ForegroundColor Cyan
    Write-Host "  DATE : $date" -ForegroundColor Cyan
    Write-Host "======================================" -ForegroundColor Cyan
    & powershell -ExecutionPolicy Bypass -File 'c:\deploy\OpsDigital\extraire_analyses_labo.ps1' -DateLabo $date -Push
    Write-Host "  --- FIN $date ---" -ForegroundColor Green
}

Write-Host ''
Write-Host '  SEMAINE TERMINEE !' -ForegroundColor Green
