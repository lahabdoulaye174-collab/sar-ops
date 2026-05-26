# ============================================================
# OpsDigital - Planification de la recuperation SAP Labo
# A executer une seule fois en tant qu'administrateur.
#
# Cree UNE tache planifiee qui s'execute toutes les 15 minutes,
# 24h/24, et persiste apres redemarrage du serveur.
#
# Le script Python "extraire_analyses_labo.py" traite par defaut
# les dates [hier, aujourd'hui] : un labo qui saisit en retard
# (ex. Q3 d'hier saisi ce matin) sera repris au prochain tick.
# ============================================================

$PythonExe  = 'C:\deploy\OpsDigital\OpsDigital-backend\venv\Scripts\python.exe'
$ScriptPy   = 'C:\deploy\OpsDigital\extraire_analyses_labo.py'
$WorkingDir = 'C:\deploy\OpsDigital'
$LogDir     = 'C:\deploy\OpsDigital\logs'
$TaskFolder = 'OpsDigital'
$TaskName   = 'SAP_Labo_15min'

# Cree le dossier de logs s'il n'existe pas
if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir | Out-Null
    Write-Host "Dossier de logs cree : $LogDir" -ForegroundColor Green
}

# Verifie que python et le script existent
if (-not (Test-Path $PythonExe)) {
    Write-Host "ERREUR : Python introuvable a $PythonExe" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path $ScriptPy)) {
    Write-Host "ERREUR : Script introuvable a $ScriptPy" -ForegroundColor Red
    exit 1
}

# Nettoyer les anciennes taches 3x/jour si elles existent encore
$LegacyTasks = @('SAP_Labo_08h', 'SAP_Labo_16h', 'SAP_Labo_00h30')
foreach ($legacy in $LegacyTasks) {
    $existing = Get-ScheduledTask -TaskName $legacy -TaskPath "\$TaskFolder\" -ErrorAction SilentlyContinue
    if ($existing) {
        Unregister-ScheduledTask -TaskName $legacy -TaskPath "\$TaskFolder\" -Confirm:$false
        Write-Host "Ancienne tache supprimee : $legacy" -ForegroundColor Yellow
    }
}

$logFile = $LogDir + '\sap_labo.log'
$cmdArgs = '/c ""' + $PythonExe + '" "' + $ScriptPy + '" --push >> "' + $logFile + '" 2>&1"'

$action = New-ScheduledTaskAction `
    -Execute 'cmd.exe' `
    -Argument $cmdArgs `
    -WorkingDirectory $WorkingDir

# Trigger : demarre a 00h00 puis se repete toutes les 15 min, indefiniment
$trigger = New-ScheduledTaskTrigger -Daily -At '00:00'
$trigger.Repetition = (New-ScheduledTaskTrigger -Once -At '00:00' `
    -RepetitionInterval (New-TimeSpan -Minutes 15) `
    -RepetitionDuration (New-TimeSpan -Days 1)).Repetition

$settings = New-ScheduledTaskSettingsSet `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
    -StartWhenAvailable `
    -RunOnlyIfNetworkAvailable:$false `
    -MultipleInstances IgnoreNew `
    -DontStopIfGoingOnBatteries `
    -AllowStartIfOnBatteries

$principal = New-ScheduledTaskPrincipal `
    -UserId 'SYSTEM' `
    -LogonType ServiceAccount `
    -RunLevel Highest

$existing = Get-ScheduledTask -TaskName $TaskName -TaskPath "\$TaskFolder\" -ErrorAction SilentlyContinue
if ($existing) {
    Unregister-ScheduledTask -TaskName $TaskName -TaskPath "\$TaskFolder\" -Confirm:$false
    Write-Host "Tache existante supprimee : $TaskName" -ForegroundColor Yellow
}

Register-ScheduledTask `
    -TaskName    $TaskName `
    -TaskPath    "\$TaskFolder\" `
    -Action      $action `
    -Trigger     $trigger `
    -Settings    $settings `
    -Principal   $principal `
    -Description "OpsDigital - Extraction SAP Labo toutes les 15 minutes (hier + aujourd'hui)" | Out-Null

Write-Host ''
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host (' Tache creee : ' + $TaskName) -ForegroundColor Cyan
Write-Host ' Frequence    : toutes les 15 minutes, 24h/24' -ForegroundColor Cyan
Write-Host (' Logs         : ' + $LogDir + '\sap_labo.log') -ForegroundColor Cyan
Write-Host ' Visible dans : Planificateur de taches' -ForegroundColor Cyan
Write-Host ('                sous le dossier \' + $TaskFolder + '\') -ForegroundColor Cyan
Write-Host '==================================================' -ForegroundColor Cyan
Write-Host ''
Write-Host 'Pour tester immediatement :' -ForegroundColor White
Write-Host ('  Start-ScheduledTask -TaskName ' + $TaskName + ' -TaskPath \' + $TaskFolder + '\') -ForegroundColor Gray
