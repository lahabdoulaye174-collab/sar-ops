# ============================================================
# OpsDigital - Changement du fuseau horaire du serveur en UTC
# A executer une seule fois en tant qu'administrateur.
#
# Pourquoi : le serveur etait configure en "Romance Standard
# Time" (UTC+1, Paris). Les taches planifiees IP21 tournaient
# donc 1h trop tot par rapport a l'heure du Senegal (UTC+0),
# causant un decalage de creneaux (les donnees de 15h Dakar
# etaient stockees dans le créneau h11, etc.).
# ============================================================

$FuseauActuel = (Get-TimeZone).Id
$FuseauCible  = 'UTC'

Write-Host ""
Write-Host "Fuseau horaire actuel : $FuseauActuel" -ForegroundColor Yellow

if ($FuseauActuel -eq $FuseauCible) {
    Write-Host "Le serveur est deja en UTC. Aucun changement necessaire." -ForegroundColor Green
    exit 0
}

try {
    Set-TimeZone -Id $FuseauCible
    $Verification = (Get-TimeZone).Id
    if ($Verification -eq $FuseauCible) {
        Write-Host "Fuseau horaire change avec succes : $FuseauCible" -ForegroundColor Green
        Write-Host ""
        Write-Host "Les taches planifiees IP21 (3h, 7h, 11h, 15h, 19h, 23h)" -ForegroundColor Cyan
        Write-Host "s'executeront desormais a l'heure exacte de Dakar (UTC+0)." -ForegroundColor Cyan
        Write-Host ""
        Write-Host "IMPORTANT : aucun redemarrage n'est necessaire." -ForegroundColor White
        Write-Host "Les prochaines taches planifiees utiliseront automatiquement UTC." -ForegroundColor White
    } else {
        Write-Host "ERREUR : le fuseau n'a pas ete applique correctement." -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "ERREUR : $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Assurez-vous d'executer ce script en tant qu'administrateur." -ForegroundColor Yellow
    exit 1
}
