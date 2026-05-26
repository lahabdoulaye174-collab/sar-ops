# ============================================================
# OpsDigital - Planification de la recuperation IP21 + SAP Labo
# A executer une seule fois en tant qu'administrateur.
# Cree 6 taches IP21 (3h, 7h, 11h, 15h, 19h, 23h)
#   + 3 taches SAP Labo (08h, 16h, 00h30)
# qui persistent apres redemarrage du serveur.
# ============================================================

$PythonExe  = 'C:\deploy\OpsDigital\OpsDigital-backend\venv\Scripts\python.exe'
$ManagePy   = 'C:\deploy\OpsDigital\OpsDigital-backend\manage.py'
$WorkingDir = 'C:\deploy\OpsDigital\OpsDigital-backend'
$ScriptLabo = 'C:\deploy\OpsDigital\extraire_analyses_labo.py'
$LogDir     = 'C:\deploy\OpsDigital\logs'
$TaskFolder = 'OpsDigital'

# Cree le dossier de logs s'il n'existe pas
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
    Write-Host "Dossier de logs cree : $LogDir" -ForegroundColor Green
}

# Verifie que python et manage.py existent
if (-not (Test-Path $PythonExe)) {
    Write-Host "ERREUR : Python introuvable a $PythonExe" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $ManagePy)) {
    Write-Host "ERREUR : manage.py introuvable a $ManagePy" -ForegroundColor Red
    exit 1
}

# Creneaux horaires : [heure, nom_tache]
$Slots = @(
    @{ Hour = 3;  Name = 'IP21_Sync_03h' },
    @{ Hour = 7;  Name = 'IP21_Sync_07h' },
    @{ Hour = 11; Name = 'IP21_Sync_11h' },
    @{ Hour = 15; Name = 'IP21_Sync_15h' },
    @{ Hour = 19; Name = 'IP21_Sync_19h' },
    @{ Hour = 23; Name = 'IP21_Sync_23h' }
)

foreach ($slot in $Slots) {
    $hour     = $slot.Hour
    $taskName = $slot.Name
    $timeStr  = '{0:D2}:00' -f $hour
    $logFile  = $LogDir + '\ip21_sync_' + ('{0:D2}' -f $hour) + 'h.log'

    # On passe par cmd.exe pour que la redirection >> soit interpretee correctement
    $cmdArgs = '/c ""' + $PythonExe + '" "' + $ManagePy + '" fetch_ip21 >> "' + $logFile + '" 2>&1"'

    $action = New-ScheduledTaskAction `
        -Execute 'cmd.exe' `
        -Argument $cmdArgs `
        -WorkingDirectory $WorkingDir

    # Declencheur : tous les jours a l'heure exacte
    $trigger = New-ScheduledTaskTrigger -Daily -At $timeStr

    # Parametres : demarrer meme si on n'est pas connecte
    $settings = New-ScheduledTaskSettingsSet `
        -ExecutionTimeLimit (New-TimeSpan -Hours 1) `
        -StartWhenAvailable `
        -RunOnlyIfNetworkAvailable:$false `
        -MultipleInstances IgnoreNew

    # Compte : SYSTEM (pas besoin de session utilisateur ouverte)
    $principal = New-ScheduledTaskPrincipal `
        -UserId 'SYSTEM' `
        -LogonType ServiceAccount `
        -RunLevel Highest

    # Supprime la tache existante si elle existe deja
    $existing = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $taskName -Confirm:$false
        Write-Host "Tache existante supprimee : $taskName" -ForegroundColor Yellow
    }

    # Enregistre la nouvelle tache
    Register-ScheduledTask `
        -TaskName    $taskName `
        -TaskPath    "\$TaskFolder\" `
        -Action      $action `
        -Trigger     $trigger `
        -Settings    $settings `
        -Principal   $principal `
        -Description "OpsDigital - Synchronisation IP21 creneau $timeStr" | Out-Null

    Write-Host "Tache creee : $taskName  (chaque jour a $timeStr)" -ForegroundColor Green
}

# ── Tache SAP Labo (toutes les 15 min, push si nouvelles donnees) ─────────────
$logFileLabo = $LogDir + '\sap_labo.log'
$laboTaskName = 'SAP_Labo_15min'

$cmdArgs = '/c ""' + $PythonExe + '" "' + $ScriptLabo + '" --push >> "' + $logFileLabo + '" 2>&1"'

$laboAction = New-ScheduledTaskAction `
    -Execute 'cmd.exe' `
    -Argument $cmdArgs `
    -WorkingDirectory $WorkingDir

# Demarre a minuit, repete toutes les 15 min indefiniment
$laboTrigger = New-ScheduledTaskTrigger -Once -At '00:00' `
    -RepetitionInterval (New-TimeSpan -Minutes 15) `
    -RepetitionDuration (New-TimeSpan -Days 9999)

$laboSettings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable:$false `
    -MultipleInstances IgnoreNew

$laboPrincipal = New-ScheduledTaskPrincipal `
    -UserId 'SYSTEM' `
    -LogonType ServiceAccount `
    -RunLevel Highest

$existing = Get-ScheduledTask -TaskName $laboTaskName -TaskPath "\$TaskFolder\" -ErrorAction SilentlyContinue
if ($existing) {
    Unregister-ScheduledTask -TaskName $laboTaskName -TaskPath "\$TaskFolder\" -Confirm:$false
    Write-Host "Tache existante supprimee : $laboTaskName" -ForegroundColor Yellow
}
# Supprime aussi les anciennes taches horaires si elles existent
foreach ($old in @('SAP_Labo_08h','SAP_Labo_16h','SAP_Labo_00h30','SAP_Labo_23h30')) {
    $e = Get-ScheduledTask -TaskName $old -TaskPath "\$TaskFolder\" -ErrorAction SilentlyContinue
    if ($e) { Unregister-ScheduledTask -TaskName $old -TaskPath "\$TaskFolder\" -Confirm:$false }
}

Register-ScheduledTask `
    -TaskName    $laboTaskName `
    -TaskPath    "\$TaskFolder\" `
    -Action      $laboAction `
    -Trigger     $laboTrigger `
    -Settings    $laboSettings `
    -Principal   $laboPrincipal `
    -Description "OpsDigital - SAP Labo toutes les 15min, push si nouvelles donnees" | Out-Null

Write-Host "Tache creee : $laboTaskName  (toutes les 15 min)" -ForegroundColor Green

Write-Host ''
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host ' 7 taches planifiees avec succes (6 IP21 + 1 SAP Labo 15min).' -ForegroundColor Cyan
Write-Host " Logs dans : $LogDir" -ForegroundColor Cyan
Write-Host ' Visibles dans le Planificateur de taches' -ForegroundColor Cyan
Write-Host ' sous le dossier : \OpsDigital\' -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host ''
Write-Host 'Pour verifier les taches :' -ForegroundColor White
Write-Host '  Get-ScheduledTask -TaskPath \OpsDigital\' -ForegroundColor Gray
Write-Host ''
Write-Host 'Pour tester immediatement :' -ForegroundColor White
Write-Host '  Start-ScheduledTask -TaskName IP21_Sync_03h -TaskPath \OpsDigital\' -ForegroundColor Gray
Write-Host '  Start-ScheduledTask -TaskName SAP_Labo_08h  -TaskPath \OpsDigital\' -ForegroundColor Gray
