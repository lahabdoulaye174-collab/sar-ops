# extraire_analyses_labo.ps1
# Extrait les analyses du laboratoire depuis SAP pour une date donnee
# et produit un JSON compatible avec l API Django bulk-by-date.
#
# Usage :
#   .\extraire_analyses_labo.ps1 -DateLabo "20210331"
#   .\extraire_analyses_labo.ps1 -DateLabo "20210331" -Push
#
# Output : analyses_labo_20210331.json

param(
    [Parameter(Mandatory=$true)]
    [string]$DateLabo,                              # Format YYYYMMDD
    [switch]$Push,                                  # Si present, envoie a l API Django
    [string]$ApiBase = 'http://10.113.255.74:8002'   # URL de base du backend Django (IP directe - sar-ops.sar.sn:8002 lie au hostname IIS)
)

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Produits confirmes (g201 et g202 a ajouter quand MATNR connu)
$PRODUITS = @(
    @{ app='essenceLeger';  matnr='000000000000001200' },
    @{ app='essenceTotale'; matnr='000000000000001202' },
    @{ app='naphta';        matnr='000000000000001203' },
    @{ app='kerosene';      matnr='000000000000001304' },
    @{ app='goAtm';         matnr='000000000000005014' },
    @{ app='goSv';          matnr='000000000000005015' },
    @{ app='goTotal';       matnr='000000000000005016' },
    @{ app='goDeTete';      matnr='000000000000001306' },
    @{ app='goLourd';       matnr='000000000000001305' },
    @{ app='residuSv';      matnr='000000000000005005' },
    @{ app='residuAtm';     matnr='000000000000001401' },
    @{ app='reformat';      matnr='000000000000001205' }
)

# Caracteres accentues (PS 5.1 ne supporte pas `u{XXXX})
$_e = [char]0x00E9   # e accent aigu (e)
$_a = [char]0x00E0   # a accent grave (a)
$_deg = [char]0x00B0 # signe degre (degre)

# Labels des mesures (doivent correspondre EXACTEMENT aux MEASURE_LABELS Django)
$SLUG_TO_LABEL = @{
    'densite_15' = "Densit${_e} ${_a} 15${_deg}"
    'tv'         = 'TV'
    'viscosite'  = "Viscosit${_e}"
    'flash'      = 'Flash'
    'pi'         = 'PI'
    'pct_5'      = '5%'
    'pct_10'     = '10%'
    'pct_20'     = '20%'
    'pct_50'     = '50%'
    'pct_90'     = '90%'
    'pct_95'     = '95%'
    'pf'         = 'PF'
    'pct_dist'   = '%dist'
    'residu'     = "R${_e}sidu"
    'congel'     = 'Congel'
    'p_trouble'  = "P${_deg} trouble"
    'couleur'    = 'Couleur'
    'cetane'     = "C${_e}tane"
}

# Ordre fixe des mesures dans les lignes (18 mesures)
$SLUGS_ORDRE = @(
    'densite_15','tv','viscosite','flash','pi',
    'pct_5','pct_10','pct_20','pct_50','pct_90','pct_95',
    'pf','pct_dist','residu','congel','p_trouble','couleur','cetane'
)

# ─────────────────────────────────────────────────────────────────────────────
# Regles de mapping KURZTEXT SAP → slug mesure app
# Retourne le slug ou $null si non reconnu
# ─────────────────────────────────────────────────────────────────────────────
function Get-MeasureSlug {
    param([string]$kurztext)
    $k = $kurztext.ToLower()

    # Densite a 15 degres
    if ($k -match 'masse.*volum.*15|densit.*15') { return 'densite_15' }

    # TV = Tension / Pression de Vapeur
    if ($k -match 'pression.*vapeur|vapeur.*reid|tension.*vapeur') { return 'tv' }

    # Viscosite
    if ($k -match 'visco') { return 'viscosite' }

    # Flash = Point d eclair (exclure JFTOT, QL, TOP/MID/BOT)
    if ($k -match 'clair|flash') {
        if ($k -notmatch 'jftot|ql.*max|top|middle|bottom') { return 'flash' }
    }

    # PI = Point Initial de distillation
    if ($k -match 'point.*initial|initial.*boiling') { return 'pi' }

    # Pourcentages de distillation (contexte distillation ou recouvrement)
    if ($k -match 'distillat|rec.*a|\s5\s*%|05\s*%') {
        if ($k -match '[\s(]05\s*%|analyse\s*05|5\s*%.*\s' -and $k -notmatch '50\s*%|95\s*%') {
            return 'pct_5'
        }
    }
    if ($k -match '[\s(]10\s*%|10\s*vol.*rec|analyse.*10\s*%' -and $k -notmatch '100|110') {
        return 'pct_10'
    }
    if ($k -match '[\s(]20\s*%|analyse.*20\s*%') { return 'pct_20' }
    if ($k -match '[\s(]50\s*%|analyse.*50\s*%' -and $k -notmatch 'visco|masse') {
        return 'pct_50'
    }
    if ($k -match '[\s(]90\s*%|90\s*vol.*rec|analyse.*90\s*%') { return 'pct_90' }
    if ($k -match '[\s(]95\s*%|analyse.*95\s*%') { return 'pct_95' }

    # PF = Point Final de distillation
    if ($k -match 'point.*final|end.*point|point.{1,4}final') { return 'pf' }

    # Residu de distillation (pas Conradson, pas Asphalten)
    if ($k -match 'r.sidu' -and $k -notmatch 'conradson|asphal') {
        if ($k -match 'distillat|analyse') { return 'residu' }
    }

    # %dist = pourcentage distille / pertes
    if ($k -match 'recouvr|perte|loss.?perte') { return 'pct_dist' }

    # Congel = congelation / point d ecoulement / freeze point / pour point
    if ($k -match 'congel|freezing|cristal|disparition') { return 'congel' }
    if ($k -match 'ecoulement') { return 'congel' }

    # P trouble = Point de trouble = Cloud point
    if ($k -match 'trouble') { return 'p_trouble' }

    # Couleur
    if ($k -match 'couleur|saybolt|color') { return 'couleur' }

    # Cetane
    if ($k -match 'c.tane') { return 'cetane' }

    return $null
}

# ─────────────────────────────────────────────────────────────────────────────
# Determine le creneau (h7/h15/h23) pour chaque PROBENR de la journee.
# Methode : vote sur les MERKNRs ayant exactement 3 PROBENR distincts.
# Fallback : tri des PROBENR distincts, premier=h7, milieu=h15, dernier=h23.
# ─────────────────────────────────────────────────────────────────────────────
function Get-CreneauMapping {
    param([array]$qaseRows)

    # Grouper par MERKNR → liste de PROBENR distincts
    $parMerknr = @{}
    foreach ($r in $qaseRows) {
        $mk = $r.MERKNR.TrimStart('0')
        $pb = $r.PROBENR.TrimStart('0')
        if (-not $parMerknr.ContainsKey($mk)) { $parMerknr[$mk] = @() }
        if ($parMerknr[$mk] -notcontains $pb) { $parMerknr[$mk] += $pb }
    }

    # Voter sur les triplets (MERKNRs avec exactement 3 PROBENR)
    $votes = @{}
    foreach ($entry in $parMerknr.GetEnumerator()) {
        if ($entry.Value.Count -eq 3) {
            $key = ($entry.Value | Sort-Object { [int]$_ }) -join '|'
            if (-not $votes.ContainsKey($key)) { $votes[$key] = 0 }
            $votes[$key]++
        }
    }

    $mapping = @{}

    if ($votes.Count -gt 0) {
        # Triplet gagnant
        $top = $votes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1
        $pbs = $top.Key.Split('|')
        $mapping[$pbs[0]] = 'h7'
        $mapping[$pbs[1]] = 'h15'
        $mapping[$pbs[2]] = 'h23'
        # PROBENRs hors triplet (duplicatas) → meme creneau que leur voisin pair
        $tousProbenr = @($qaseRows | Select-Object -ExpandProperty PROBENR |
                         ForEach-Object { $_.TrimStart('0') } | Sort-Object { [int]$_ } -Unique)
        for ($i = 0; $i -lt $tousProbenr.Count; $i++) {
            $pb = $tousProbenr[$i]
            if (-not $mapping.ContainsKey($pb)) {
                # Attribuer le meme creneau que le PROBENR suivant ou precedent dans le triplet
                $prevTriplet = $pbs | Where-Object { [int]$_ -lt [int]$pb } | Sort-Object { [int]$_ } -Descending | Select-Object -First 1
                if ($prevTriplet) { $mapping[$pb] = $mapping[$prevTriplet] }
                else { $mapping[$pb] = 'h7' }
            }
        }
    } else {
        # Fallback : 1 ou 2 PROBENR par jour (produits analyses 1 ou 2 fois/jour)
        $tousProbenr = @($qaseRows | Select-Object -ExpandProperty PROBENR |
                         ForEach-Object { $_.TrimStart('0') } | Sort-Object { [int]$_ } -Unique)
        $creNeaux = @('h7', 'h15', 'h23')
        for ($i = 0; $i -lt $tousProbenr.Count; $i++) {
            $cr = if ($i -lt 3) { $creNeaux[$i] } else { 'h23' }
            $mapping[$tousProbenr[$i]] = $cr
        }
    }

    return $mapping
}

# ─────────────────────────────────────────────────────────────────────────────
# Lecture generique d une table SAP via RFC_READ_TABLE
# ─────────────────────────────────────────────────────────────────────────────
function Read-SapTable {
    param([object]$dest, [string]$table, [string[]]$fields, [string[]]$where, [int]$maxrows = 500)
    $func = $dest.Repository.CreateFunction('RFC_READ_TABLE')
    $func.SetValue('QUERY_TABLE', $table)
    $func.SetValue('DELIMITER', '|')
    $func.SetValue('ROWCOUNT', $maxrows)
    $ft = $func.GetTable('FIELDS')
    foreach ($f in $fields) { $ft.Append(); $ft.SetValue('FIELDNAME', $f) }
    $ot = $func.GetTable('OPTIONS')
    foreach ($c in $where) { $ot.Append(); $ot.SetValue('TEXT', $c) }
    $func.Invoke($dest)
    $dataTable = $func.GetTable('DATA')
    $fieldsDef  = $func.GetTable('FIELDS')
    $fieldDefs = @()
    for ($i = 0; $i -lt $fieldsDef.Count; $i++) {
        $fieldDefs += [PSCustomObject]@{
            Name   = $fieldsDef[$i].GetValue('FIELDNAME')
            Offset = [int]$fieldsDef[$i].GetValue('OFFSET')
            Length = [int]$fieldsDef[$i].GetValue('LENGTH')
        }
    }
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

# ─────────────────────────────────────────────────────────────────────────────
# Trouve le lot QALS actif pour un MATNR a une date donnee,
# c est-a-dire le lot le plus recent avec ENSTEHDAT <= date ET
# qui contient des resultats QASE pour cette date (ERSTELLDAT = date).
# ─────────────────────────────────────────────────────────────────────────────
function Get-LotActif {
    param([object]$dest, [string]$matnr, [string]$date)

    # RFC_READ_TABLE retourne les N premieres lignes dans l ordre de la cle primaire
    # (PRUEFLOS croissant = les plus anciens en premier).
    # On borne la recherche aux 2 dernieres annees pour obtenir les lots recents.
    $anneeTarget = [int]$date.Substring(0, 4)
    $borneInf    = ($anneeTarget - 2).ToString() + '0101'

    $lots = @(Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'ENSTEHDAT') `
        -where @("MATNR = '$matnr'", "AND ENSTEHDAT >= '$borneInf'", "AND ENSTEHDAT <= '$date'") `
        -maxrows 100)

    # Trier par PRUEFLOS decroissant = lots les plus recents en premier
    $lots = $lots | Sort-Object PRUEFLOS -Descending

    foreach ($lot in $lots) {
        $numLot = $lot.PRUEFLOS
        # Verifier si QASE a des resultats ce jour
        $test = @(Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR') `
            -where @("PRUEFLOS = '$numLot'", "AND ERSTELLDAT = '$date'") `
            -maxrows 1)
        if ($test.Count -gt 0) {
            return $numLot
        }
    }
    return $null
}

# ─────────────────────────────────────────────────────────────────────────────
# Convertit une valeur SAP (notation scientifique) en chaine numerique propre
# Exemple : "8.568000000E+02" → "856.8"
# ─────────────────────────────────────────────────────────────────────────────
function Format-SapValue {
    param([string]$val)
    if ([string]::IsNullOrWhiteSpace($val)) { return '' }
    try {
        $d = [double]$val
        # Retirer les zeros inutiles : 856.800000 → 856.8
        return ($d.ToString('G10')).Replace(',', '.')
    } catch {
        return ''
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────

# Convertir la date input YYYYMMDD → YYYY-MM-DD pour l API Django
if ($DateLabo -notmatch '^\d{8}$') {
    Write-Host "ERREUR : date invalide '$DateLabo'. Format attendu : YYYYMMDD" -ForegroundColor Red
    exit 1
}
$DateApi  = $DateLabo.Substring(0,4) + '-' + $DateLabo.Substring(4,2) + '-' + $DateLabo.Substring(6,2)
$JsonFile = "analyses_labo_$DateLabo.json"

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig7 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig7(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig7($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  Extraction analyses labo - $DateApi" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host ''

    # Initialiser les 18 lignes (mesures) avec valeurs vides pour tous les produits
    $rows = @{}
    foreach ($slug in $SLUGS_ORDRE) {
        $row = @{ property = $SLUG_TO_LABEL[$slug] }
        foreach ($p in $PRODUITS) { $row[$p.app] = @{ h7=''; h15=''; h23='' } }
        $rows[$slug] = $row
    }

    # -------------------------------------------------------------------------
    # Boucle sur chaque produit
    # -------------------------------------------------------------------------
    foreach ($produit in $PRODUITS) {
        $app   = $produit.app
        $matnr = $produit.matnr
        Write-Host "  >> $app ($($matnr.TrimStart('0')))..." -ForegroundColor Yellow

        # 1. Trouver le lot actif pour cette date
        $lotActif = Get-LotActif -dest $dest -matnr $matnr -date $DateLabo
        if (-not $lotActif) {
            Write-Host "     Aucun lot avec donnees le $DateLabo" -ForegroundColor DarkGray
            continue
        }
        Write-Host "     Lot : $lotActif" -ForegroundColor Gray

        # 2. Lire les resultats QASE pour ce lot et cette date
        $qaseRows = @(Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR', 'MESSWERT') `
            -where @("PRUEFLOS = '$lotActif'", "AND ERSTELLDAT = '$DateLabo'") `
            -maxrows 500)

        if ($qaseRows.Count -eq 0) {
            Write-Host "     0 resultats QASE" -ForegroundColor DarkGray
            continue
        }
        Write-Host "     $($qaseRows.Count) resultats QASE" -ForegroundColor Gray

        # 3. Lire les labels QAMV (MERKNR → KURZTEXT) pour ce lot
        $qamvRows = @(Read-SapTable -dest $dest `
            -table 'QAMV' `
            -fields @('MERKNR', 'KURZTEXT') `
            -where @("PRUEFLOS = '$lotActif'") `
            -maxrows 200)
        $merknrLabel = @{}
        foreach ($q in $qamvRows) { $merknrLabel[$q.MERKNR.TrimStart('0')] = $q.KURZTEXT }

        # 4. Determiner le mapping PROBENR → creneau
        $creMapping = Get-CreneauMapping -qaseRows $qaseRows

        # 5. Construire les valeurs par (slug, creneau)
        $valeurs = @{}
        foreach ($r in $qaseRows) {
            $mk = $r.MERKNR.TrimStart('0')
            $pb = $r.PROBENR.TrimStart('0')
            $creneau = $creMapping[$pb]
            if (-not $creneau) { continue }

            $kurztext = if ($merknrLabel.ContainsKey($mk)) { $merknrLabel[$mk] } else { '' }
            $slug = Get-MeasureSlug -kurztext $kurztext
            if (-not $slug) { continue }

            $val = Format-SapValue -val $r.MESSWERT
            if (-not $val) { continue }

            $key = $slug + '|' + $creneau
            # Garder la derniere valeur (si plusieurs PROBENR pour le meme creneau)
            $valeurs[$key] = $val
        }

        # 6. Injecter dans les lignes du resultat final
        $nbValeurs = 0
        foreach ($key in $valeurs.Keys) {
            $parts   = $key.Split('|')
            $slug    = $parts[0]
            $creneau = $parts[1]
            if ($rows.ContainsKey($slug)) {
                $rows[$slug][$app][$creneau] = $valeurs[$key]
                $nbValeurs++
            }
        }
        Write-Host ("     {0} valeur(s) injectee(s)" -f $nbValeurs) -ForegroundColor Green
    }

    # -------------------------------------------------------------------------
    # Construire le JSON final au format Django
    # -------------------------------------------------------------------------
    $rowsList = @()
    foreach ($slug in $SLUGS_ORDRE) {
        $row = $rows[$slug]
        # Convertir les sous-objets produits en PSCustomObject pour JSON propre
        $rowObj = [ordered]@{ property = $row.property }
        foreach ($p in $PRODUITS) {
            $rowObj[$p.app] = [PSCustomObject]$row[$p.app]
        }
        $rowsList += [PSCustomObject]$rowObj
    }

    $payload = [PSCustomObject]@{
        date = $DateApi
        rows = $rowsList
    }

    $json = $payload | ConvertTo-Json -Depth 5
    $json | Out-File -FilePath $JsonFile -Encoding UTF8

    Write-Host ''
    Write-Host "  JSON sauvegarde : $JsonFile" -ForegroundColor Green

    # -------------------------------------------------------------------------
    # Affichage recapitulatif
    # -------------------------------------------------------------------------
    Write-Host ''
    Write-Host '  Recap des valeurs extraites :' -ForegroundColor Cyan
    foreach ($slug in $SLUGS_ORDRE) {
        $row   = $rows[$slug]
        $label = $SLUG_TO_LABEL[$slug]
        $nbVal = 0
        foreach ($p in $PRODUITS) {
            $h = $row[$p.app]
            if ($h.h7 -or $h.h15 -or $h.h23) { $nbVal++ }
        }
        if ($nbVal -gt 0) {
            Write-Host ("    {0,-15} : {1} produit(s) avec donnees" -f $label, $nbVal) -ForegroundColor White
        }
    }

    # -------------------------------------------------------------------------
    # Push vers l API Django (si -Push)
    # -------------------------------------------------------------------------
    if ($Push) {
        Write-Host ''
        Write-Host '  Envoi vers API Django...' -ForegroundColor Yellow
        $url = $ApiBase.TrimEnd('/') + '/api/analyses-laboratoire/bulk-by-date/'
        try {
            $response = Invoke-RestMethod -Uri $url -Method POST `
                -Body $json `
                -ContentType 'application/json; charset=utf-8'
            Write-Host '  API : succes !' -ForegroundColor Green
        } catch {
            Write-Host ("  API erreur : " + $_) -ForegroundColor Red
            Write-Host '  Le JSON local reste disponible : ' + $JsonFile -ForegroundColor Yellow
        }
    } else {
        Write-Host ''
        Write-Host '  Pour pousser vers Django, relancer avec : -Push' -ForegroundColor DarkGray
        Write-Host ("  Ou importer manuellement : Invoke-RestMethod -Uri `$url -Method POST -Body (Get-Content $JsonFile -Raw) -ContentType 'application/json'") -ForegroundColor DarkGray
    }

    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  TERMINE - $DateApi" -ForegroundColor Green
    Write-Host '=======================================================' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
