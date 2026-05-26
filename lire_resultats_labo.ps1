# lire_resultats_labo.ps1
# Lit les resultats d'analyses du laboratoire depuis SAP
# Equivalent de la transaction ZQPR9
# Executer sur le serveur SAP : .\lire_resultats_labo.ps1

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

# ─────────────────────────────────────────────
# CONFIG — modifiez ici
# ─────────────────────────────────────────────
$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Filtres de recherche (comme dans ZQPR9)
$ARTICLE     = '1301'
$DATE_DEBUT  = '20210331'   # format YYYYMMDD
$DATE_FIN    = '20210331'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

# Compiler la classe de configuration SAP
$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig(string h, string s, string c, string u, string p) {
        host=h; sysnr=s; client=c; user=u; passwd=p;
    }
    public RfcConfigParameters GetParameters(string name) {
        var p = new RfcConfigParameters();
        p.Add(RfcConfigParameters.Name,          name);
        p.Add(RfcConfigParameters.AppServerHost, host);
        p.Add(RfcConfigParameters.SystemNumber,  sysnr);
        p.Add(RfcConfigParameters.Client,        client);
        p.Add(RfcConfigParameters.User,          user);
        p.Add(RfcConfigParameters.Password,      passwd);
        p.Add(RfcConfigParameters.Language,      "FR");
        return p;
    }
    public bool ChangeEventsSupported() { return false; }
    public event RfcDestinationManager.ConfigurationChangeHandler ConfigurationChanged;
}
#pragma warning restore 67
'@

Add-Type -TypeDefinition $code -ReferencedAssemblies $DLL1,$DLL2
$config = New-Object SapConfig($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

Write-Host ''
Write-Host '=======================================================' -ForegroundColor Cyan
Write-Host '  Lecture resultats laboratoire SAP' -ForegroundColor Cyan
Write-Host "  Article : $ARTICLE | Date : $DATE_DEBUT" -ForegroundColor Cyan
Write-Host '=======================================================' -ForegroundColor Cyan

# Fonction helper pour lire une table SAP
function Read-SapTable {
    param(
        [object]$dest,
        [string]$table,
        [string[]]$fields,
        [string[]]$where,
        [int]$maxrows = 500
    )

    $func = $dest.Repository.CreateFunction('RFC_READ_TABLE')
    $func.SetValue('QUERY_TABLE', $table)
    $func.SetValue('DELIMITER', '|')
    $func.SetValue('ROWCOUNT', $maxrows)

    # Ajouter les champs a selectionner
    $fieldsTable = $func.GetTable('FIELDS')
    foreach ($field in $fields) {
        $fieldsTable.Append()
        $fieldsTable.SetValue('FIELDNAME', $field)
    }

    # Ajouter les conditions WHERE
    $optionsTable = $func.GetTable('OPTIONS')
    foreach ($condition in $where) {
        $optionsTable.Append()
        $optionsTable.SetValue('TEXT', $condition)
    }

    $func.Invoke($dest)

    # Parser les resultats
    $dataTable  = $func.GetTable('DATA')
    $fieldsDef  = $func.GetTable('FIELDS')

    # Recuperer les longueurs de chaque colonne
    $fieldDefs = @()
    for ($i = 0; $i -lt $fieldsDef.Count; $i++) {
        $fieldDefs += [PSCustomObject]@{
            Name   = $fieldsDef[$i].GetValue('FIELDNAME')
            Offset = [int]$fieldsDef[$i].GetValue('OFFSET')
            Length = [int]$fieldsDef[$i].GetValue('LENGTH')
        }
    }

    # Parser chaque ligne
    $results = @()
    for ($i = 0; $i -lt $dataTable.Count; $i++) {
        $row = $dataTable[$i].GetValue('WA')
        $obj = [PSCustomObject]@{}
        foreach ($fd in $fieldDefs) {
            $val = ''
            if ($fd.Offset -lt $row.Length) {
                $len = [Math]::Min($fd.Length, $row.Length - $fd.Offset)
                $val = $row.Substring($fd.Offset, $len).Trim()
            }
            $obj | Add-Member -NotePropertyName $fd.Name -NotePropertyValue $val
        }
        $results += $obj
    }
    return $results
}

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host '  Connexion SAP OK !' -ForegroundColor Green
    Write-Host ''

    # ══════════════════════════════════════════
    # LISTE DES ARTICLES DISPONIBLES DANS QALS
    # ══════════════════════════════════════════
    Write-Host '  Lecture des articles disponibles dans QALS...' -ForegroundColor Yellow
    $tousArticles = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('MATNR', 'KTEXTMAT') `
        -where @("ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'") `
        -maxrows 500

    $articlesUniques = $tousArticles | Sort-Object MATNR -Unique
    Write-Host "  $($articlesUniques.Count) article(s) trouve(s) sur la periode $DATE_DEBUT - $DATE_FIN :" -ForegroundColor Green
    foreach ($a in $articlesUniques) {
        Write-Host ("    MATNR={0} | {1}" -f $a.MATNR.TrimStart('0'), $a.KTEXTMAT) -ForegroundColor White
    }
    Write-Host ''

    # ══════════════════════════════════════════
    # ETAPE 1 : Lire QALS (lots de controle)
    # Filtrer par article 1200 et date 31.03.2021
    # ══════════════════════════════════════════
    # SAP stocke MATNR sur 18 chars avec zeros a gauche
    $MATNR_SAP = $ARTICLE.PadLeft(18, '0')
    Write-Host "  Lecture QALS (lots de controle pour article $MATNR_SAP)..." -ForegroundColor Yellow

    $lotsControle = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'MATNR', 'WERK', 'ENSTEHDAT', 'INSMK', 'BEARBSTATU') `
        -where @("MATNR = '$MATNR_SAP'", "AND ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'") `
        -maxrows 200

    Write-Host "  $($lotsControle.Count) lot(s) de controle trouve(s)" -ForegroundColor Green

    if ($lotsControle.Count -eq 0) {
        Write-Host ''
        Write-Host '  Aucun lot trouve. Essai sans filtre date...' -ForegroundColor Yellow
        $lotsControle = Read-SapTable -dest $dest `
            -table 'QALS' `
            -fields @('PRUEFLOS', 'MATNR', 'WERK', 'ENSTEHDAT') `
            -where @("MATNR = '$MATNR_SAP'") `
            -maxrows 10
        Write-Host "  $($lotsControle.Count) lot(s) trouve(s) pour article $MATNR_SAP (tous)" -ForegroundColor Cyan
        foreach ($lot in $lotsControle) {
            Write-Host "    Lot: $($lot.PRUEFLOS) | Date: $($lot.ENSTEHDAT)" -ForegroundColor White
        }
    }

    # ══════════════════════════════════════════
    # ETAPE 2 : Pour chaque lot, lire QASE
    # (resultats detailles des echantillons)
    # ══════════════════════════════════════════
    Write-Host ''
    Write-Host '  Lecture QASE (resultats des echantillons)...' -ForegroundColor Yellow

    $tousResultats = @()

    if ($lotsControle.Count -gt 0) {
        # Prendre les 5 premiers lots pour le test
        $lotsTest = $lotsControle | Select-Object -First 5

        foreach ($lot in $lotsTest) {
            $numLot = $lot.PRUEFLOS
            Write-Host "    Lot $numLot..." -ForegroundColor Gray

            $resultats = Read-SapTable -dest $dest `
                -table 'QASE' `
                -fields @('PRUEFLOS', 'VORGLFNR', 'MERKNR', 'MESSWERT', 'PROBENR', 'PRUEFER', 'ERSTELLDAT') `
                -where @("PRUEFLOS = '$numLot'") `
                -maxrows 200

            $tousResultats += $resultats
        }
    } else {
        # Lire QASE directement avec la date
        $tousResultats = Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PRUEFLOS', 'VORGLFNR', 'MERKNR', 'MESSWERT', 'PROBENR', 'ERSTELLDAT') `
            -where @("ERSTELLDAT = '$DATE_DEBUT'") `
            -maxrows 100
    }

    Write-Host "  $($tousResultats.Count) resultat(s) d'analyse trouve(s)" -ForegroundColor Green

    # ══════════════════════════════════════════
    # ETAPE 3 : Lire QAMV (noms des caracteristiques)
    # ══════════════════════════════════════════
    Write-Host ''
    Write-Host '  Lecture QAMV (noms des caracteristiques)...' -ForegroundColor Yellow

    # Utiliser le premier lot de QASE si QALS est vide
    $premierLot = if ($lotsControle.Count -gt 0) { $lotsControle[0].PRUEFLOS } else { $tousResultats[0].PRUEFLOS }
    $caracteristiques = Read-SapTable -dest $dest `
        -table 'QAMV' `
        -fields @('PRUEFLOS', 'VORGLFNR', 'MERKNR', 'KURZTEXT') `
        -where @("PRUEFLOS = '$premierLot'") `
        -maxrows 200

    Write-Host "  $($caracteristiques.Count) caracteristique(s) trouvee(s)" -ForegroundColor Green

    # ══════════════════════════════════════════
    # LISTE COMPLETE DES CARACTERISTIQUES
    # ══════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  CARACTERISTIQUES DISPONIBLES — Article $ARTICLE" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    # Collecter tous les lots pour avoir toutes les caracteristiques
    $tousLots = $lotsControle | Select-Object -ExpandProperty PRUEFLOS
    $toutesCaract = @()
    foreach ($lot in $tousLots) {
        $c = Read-SapTable -dest $dest `
            -table 'QAMV' `
            -fields @('PRUEFLOS', 'VORGLFNR', 'MERKNR', 'KURZTEXT') `
            -where @("PRUEFLOS = '$lot'") `
            -maxrows 200
        $toutesCaract += $c
    }

    # Deduplication par MERKNR pour avoir la liste unique
    $caractsUniques = $toutesCaract | Sort-Object MERKNR -Unique
    Write-Host "  $($caractsUniques.Count) caracteristique(s) distincte(s) :" -ForegroundColor Green
    Write-Host ''
    $i = 1
    foreach ($c in $caractsUniques) {
        Write-Host ("  {0,2}. MERKNR={1,-6} | {2}" -f $i, $c.MERKNR.TrimStart('0'), $c.KURZTEXT) -ForegroundColor White
        $i++
    }

    # ══════════════════════════════════════════
    # AFFICHAGE DES RESULTATS
    # ══════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  RESULTATS D'ANALYSES — Article $ARTICLE" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    # Creer un dictionnaire des caracteristiques pour lookup rapide
    $dictCaract = @{}
    foreach ($c in $toutesCaract) {
        $key = "$($c.PRUEFLOS)|$($c.VORGLFNR)|$($c.MERKNR)"
        $dictCaract[$key] = $c.KURZTEXT
    }

    # Afficher les resultats
    $count = 0
    foreach ($r in $tousResultats | Select-Object -First 20) {
        $key    = "$($r.PRUEFLOS)|$($r.VORGLFNR)|$($r.MERKNR)"
        $nomCaract = if ($dictCaract[$key]) { $dictCaract[$key] } else { "Caracteristique $($r.MERKNR)" }

        Write-Host ("  Lot: {0,-15} | Echant: {1,-8} | {2,-35} | Valeur: {3}" -f `
            $r.PRUEFLOS, $r.PROBENR, $nomCaract, $r.MESSWERT) -ForegroundColor White
        $count++
    }

    Write-Host ''
    Write-Host "  $count resultats affiches (sur $($tousResultats.Count) total)" -ForegroundColor Green

    # ══════════════════════════════════════════
    # EXPORT JSON (pour Django)
    # ══════════════════════════════════════════
    Write-Host ''
    Write-Host '  Export JSON en cours...' -ForegroundColor Yellow

    $export = @{
        article    = $ARTICLE
        date       = $DATE_DEBUT
        total      = $tousResultats.Count
        resultats  = $tousResultats | Select-Object -First 50
        lots       = $lotsControle
    }

    $json = $export | ConvertTo-Json -Depth 5
    $jsonFile = "resultats_labo_$($ARTICLE)_$($DATE_DEBUT).json"
    $json | Out-File -FilePath $jsonFile -Encoding UTF8

    Write-Host "  Fichier JSON cree : $jsonFile" -ForegroundColor Green
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  SUCCES — Donnees SAP recuperees et exportees !" -ForegroundColor Green
    Write-Host "  Ce JSON sera consomme par Django pour l'affichage React" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host ''
    Write-Host '  Verifications :' -ForegroundColor Yellow
    Write-Host '  1. User/password corrects ?' -ForegroundColor Gray
    Write-Host '  2. Mandant = 600 (nouveau systeme DEV) ?' -ForegroundColor Gray
    Write-Host '  3. IP = 10.113.255.43 ?' -ForegroundColor Gray
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
