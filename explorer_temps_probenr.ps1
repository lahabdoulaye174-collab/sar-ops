# explorer_temps_probenr.ps1
# Objective : identifier heure de chaque PROBENR via ERSTELLZEIT dans QASE
# + verifier si lot QALS 890000001006 contient aussi des resultats dans QASE
# + explorer QASB via des noms alternatifs (QPPB, QPSS, QPSM)

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Lot general (QASE) et lot produit (QALS) pour GASOIL le 31/03/2021
$LOT_GENERAL  = '890000000913'
$LOT_PRODUIT  = '890000001006'
$DATE_TEST    = '20210331'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig5 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig5(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig5($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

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

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host '  Connexion SAP OK !' -ForegroundColor Green

    # =========================================================================
    # ETAPE 1 : QASE avec ERSTELLZEIT — heure de chaque PROBENR
    # pour le lot GENERAL, date 20210331
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 1 : QASE + ERSTELLZEIT (lot general, 20210331)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $qaseTemps = @()
    try {
        $qaseTemps = Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR', 'MESSWERT', 'ERSTELLDAT', 'ERSTELLZEIT') `
            -where @("PRUEFLOS = '$LOT_GENERAL'", "AND ERSTELLDAT = '$DATE_TEST'") `
            -maxrows 500
        Write-Host "  $($qaseTemps.Count) resultats avec ERSTELLZEIT" -ForegroundColor Green
    } catch {
        Write-Host "  ERSTELLZEIT inaccessible : $_" -ForegroundColor Yellow
        # Essayer sans ERSTELLZEIT
        $qaseTemps = Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR', 'MESSWERT', 'ERSTELLDAT') `
            -where @("PRUEFLOS = '$LOT_GENERAL'", "AND ERSTELLDAT = '$DATE_TEST'") `
            -maxrows 500
        Write-Host "  $($qaseTemps.Count) resultats (sans ERSTELLZEIT)" -ForegroundColor Yellow
    }

    # Afficher PROBENR distincts avec leur ERSTELLZEIT
    $probenrTemps = @{}
    foreach ($r in $qaseTemps) {
        $pb = $r.PROBENR.TrimStart('0')
        if (-not $probenrTemps.ContainsKey($pb)) {
            $zt = ''
            if ($r.PSObject.Properties.Name -contains 'ERSTELLZEIT') { $zt = $r.ERSTELLZEIT }
            $probenrTemps[$pb] = $zt
        }
    }

    Write-Host ''
    Write-Host '  PROBENR distincts le 20210331 avec leur heure :' -ForegroundColor Cyan
    foreach ($pb in ($probenrTemps.Keys | Sort-Object { [int]$_ })) {
        $heure = $probenrTemps[$pb]
        if ($heure.Length -ge 6) {
            $heure = $heure.Substring(0,2) + ':' + $heure.Substring(2,2) + ':' + $heure.Substring(4,2)
        }
        $ligne = '    PROBENR=' + $pb.PadRight(6) + ' | ERSTELLZEIT=' + $heure
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # ETAPE 2 : QASE pour le LOT PRODUIT (890000001006) — a-t-il des resultats ?
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 2 : QASE pour le lot PRODUIT $LOT_PRODUIT" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $qaseProduit = Read-SapTable -dest $dest `
        -table 'QASE' `
        -fields @('PROBENR', 'MERKNR', 'MESSWERT', 'ERSTELLDAT') `
        -where @("PRUEFLOS = '$LOT_PRODUIT'") `
        -maxrows 50

    Write-Host "  $($qaseProduit.Count) resultat(s) dans le lot produit" -ForegroundColor Green
    if ($qaseProduit.Count -gt 0) {
        foreach ($r in ($qaseProduit | Select-Object -First 10)) {
            $ligne = '    PROBENR=' + $r.PROBENR.TrimStart('0').PadRight(6) + ' MERKNR=' + $r.MERKNR.TrimStart('0').PadRight(6) + ' VAL=' + $r.MESSWERT
            Write-Host $ligne -ForegroundColor White
        }
    }

    # =========================================================================
    # ETAPE 3 : Tester des noms alternatifs pour QASB
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 3 : Tables alternatives a QASB' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $tablesTest = @('QPPB', 'QPSS', 'QPSM', 'QASB1', 'QASB2', 'QASR', 'QAMB', 'QAMU')
    foreach ($tbl in $tablesTest) {
        try {
            $rows = Read-SapTable -dest $dest `
                -table $tbl `
                -fields @('PRUEFLOS') `
                -where @("PRUEFLOS = '$LOT_GENERAL'") `
                -maxrows 1
            Write-Host ("  $tbl : ACCESSIBLE - " + $rows.Count + " ligne(s)") -ForegroundColor Green
        } catch {
            $msg = $_.ToString()
            if ($msg -like '*TABLE_NOT_AVAILABLE*') {
                Write-Host ("  $tbl : non disponible") -ForegroundColor DarkGray
            } elseif ($msg -like '*NOT_AUTHORIZED*') {
                Write-Host ("  $tbl : existe mais non autorise") -ForegroundColor Yellow
            } else {
                Write-Host ("  $tbl : erreur - " + $msg.Substring(0, [Math]::Min(60, $msg.Length))) -ForegroundColor Red
            }
        }
    }

    # =========================================================================
    # ETAPE 4 : Pour MERKNR avec exactement 3 PROBENR/jour
    # identifier les PROBENR h7, h15, h23 par leur ordre
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 4 : MERKNRs avec exactement 3 PROBENR le 20210331' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $parMerknr = @{}
    foreach ($r in $qaseTemps) {
        $mk = $r.MERKNR.TrimStart('0')
        $pb = $r.PROBENR.TrimStart('0')
        if (-not $parMerknr.ContainsKey($mk)) { $parMerknr[$mk] = @() }
        if ($parMerknr[$mk] -notcontains $pb) { $parMerknr[$mk] += $pb }
    }

    $merknr3 = $parMerknr.GetEnumerator() | Where-Object { $_.Value.Count -eq 3 }
    Write-Host "  $($merknr3 | Measure-Object | Select-Object -ExpandProperty Count) MERKNR(s) avec exactement 3 echantillons :" -ForegroundColor Green

    # Collecter tous les triplets de PROBENR pour voter sur le mapping
    $votes = @{}
    foreach ($entry in $merknr3) {
        $triplet = $entry.Value | Sort-Object { [int]$_ }
        $key = $triplet -join '|'
        if (-not $votes.ContainsKey($key)) { $votes[$key] = 0 }
        $votes[$key]++
    }

    Write-Host '  Triplets PROBENR les plus frequents (= candidats h7|h15|h23) :' -ForegroundColor Yellow
    foreach ($v in ($votes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 5)) {
        $pbs = $v.Key.Split('|')
        $ligne = '    ' + $v.Value + ' vote(s) : PROBENR ' + $pbs[0] + '=h7, ' + $pbs[1] + '=h15, ' + $pbs[2] + '=h23'
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # ETAPE 5 : Verifier les PROBENR de TOUS les lots pour une semaine
    # Pour confirmer que le triplet est coherent d'un jour a l'autre
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 5 : Coherence du triplet sur 3 jours consecutifs' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $dates3jours = @('20210329', '20210330', '20210331')
    foreach ($d in $dates3jours) {
        $qaseJour = Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR') `
            -where @("PRUEFLOS = '$LOT_GENERAL'", "AND ERSTELLDAT = '$d'") `
            -maxrows 200

        # MERKNRs avec exactement 3 PROBENR
        $parMkJour = @{}
        foreach ($r in $qaseJour) {
            $mk = $r.MERKNR.TrimStart('0')
            $pb = $r.PROBENR.TrimStart('0')
            if (-not $parMkJour.ContainsKey($mk)) { $parMkJour[$mk] = @() }
            if ($parMkJour[$mk] -notcontains $pb) { $parMkJour[$mk] += $pb }
        }

        $triplets = @{}
        foreach ($entry in ($parMkJour.GetEnumerator() | Where-Object { $_.Value.Count -eq 3 })) {
            $key = ($entry.Value | Sort-Object { [int]$_ }) -join '|'
            if (-not $triplets.ContainsKey($key)) { $triplets[$key] = 0 }
            $triplets[$key]++
        }

        $topTriplet = $triplets.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1
        if ($topTriplet) {
            $pbs = $topTriplet.Key.Split('|')
            $ligne = '  ' + $d + ' : PROBENR h7=' + $pbs[0] + ' h15=' + $pbs[1] + ' h23=' + $pbs[2] + ' (' + $topTriplet.Value + ' votes)'
        } else {
            $ligne = '  ' + $d + ' : aucun triplet trouve'
        }
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # EXPORT JSON
    # =========================================================================
    $export = @{
        date_test       = $DATE_TEST
        lot_general     = $LOT_GENERAL
        lot_produit     = $LOT_PRODUIT
        probenr_heures  = $probenrTemps
        merknr_3probenr = @($merknr3 | ForEach-Object { [PSCustomObject]@{ merknr=$_.Key; probenrs=$_.Value } })
        votes_triplets  = @($votes.GetEnumerator() | ForEach-Object { [PSCustomObject]@{ triplet=$_.Key; votes=$_.Value } })
    }
    $export | ConvertTo-Json -Depth 4 | Out-File -FilePath 'temps_probenr_analyse.json' -Encoding UTF8
    Write-Host ''
    Write-Host '  Export : temps_probenr_analyse.json' -ForegroundColor Green
    Write-Host '  TERMINE !' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
