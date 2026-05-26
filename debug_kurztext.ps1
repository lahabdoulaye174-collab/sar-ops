# debug_kurztext.ps1
# Affiche les KURZTEXT QAMV des produits avec 0 valeurs injectees
# et cherche les lots manquants (essenceTotale, goDeTete, residuAtm, reformat)

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

$DATE_TEST = '20210331'

# Produits avec 0 valeurs injectees (lots trouves mais aucun KURZTEXT reconnu)
$PRODUITS_KO = @(
    @{ app='essenceLeger';  matnr='000000000000001200'; lot='890000001015' },
    @{ app='goAtm';         matnr='000000000000005014'; lot='890000000919' },
    @{ app='goSv';          matnr='000000000000005015'; lot='890000000920' },
    @{ app='goLourd';       matnr='000000000000001305'; lot='890000000916' }
)

# Produits sans lot trouve (a investiguer)
$PRODUITS_SANS_LOT = @(
    @{ app='essenceTotale'; matnr='000000000000001202' },
    @{ app='goDeTete';      matnr='000000000000001306' },
    @{ app='residuAtm';     matnr='000000000000001401' },
    @{ app='reformat';      matnr='000000000000001205' }
)

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfigDbg2 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfigDbg2(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfigDbg2($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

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

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host '  Connexion SAP OK !' -ForegroundColor Green

    # =========================================================================
    # PARTIE 1 : KURZTEXT des produits avec 0 valeurs injectees
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  PARTIE 1 : KURZTEXT QAMV (produits avec 0 injections)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    foreach ($p in $PRODUITS_KO) {
        $lot = $p.lot
        Write-Host ''
        Write-Host "  --- $($p.app) | lot $lot ---" -ForegroundColor Yellow

        # QAMV : labels des mesures
        $qamv = @(Read-SapTable -dest $dest `
            -table 'QAMV' `
            -fields @('MERKNR', 'KURZTEXT') `
            -where @("PRUEFLOS = '$lot'") `
            -maxrows 100)

        Write-Host "  $($qamv.Count) MERKNR(s) dans QAMV :" -ForegroundColor Gray
        foreach ($q in $qamv) {
            Write-Host ("    MERKNR=" + $q.MERKNR.TrimStart('0').PadRight(6) + " KURZTEXT=" + $q.KURZTEXT) -ForegroundColor White
        }

        # QASE : echantillons du jour
        $qase = @(Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR', 'MESSWERT') `
            -where @("PRUEFLOS = '$lot'", "AND ERSTELLDAT = '$DATE_TEST'") `
            -maxrows 100)

        Write-Host "  $($qase.Count) resultat(s) QASE le $DATE_TEST :" -ForegroundColor Gray
        $parProbenr = @{}
        foreach ($r in $qase) {
            $pb = $r.PROBENR.TrimStart('0')
            $mk = $r.MERKNR.TrimStart('0')
            $ligne = "    PROBENR=" + $pb.PadRight(6) + " MERKNR=" + $mk.PadRight(6) + " VAL=" + $r.MESSWERT
            Write-Host $ligne -ForegroundColor White
            if (-not $parProbenr.ContainsKey($pb)) { $parProbenr[$pb] = 0 }
            $parProbenr[$pb]++
        }
        Write-Host ("  PROBENR distincts : " + ($parProbenr.Keys -join ', ')) -ForegroundColor Cyan
    }

    # =========================================================================
    # PARTIE 2 : Lots manquants (essenceTotale, goDeTete, residuAtm, reformat)
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  PARTIE 2 : Lots manquants (aucun lot avec donnees)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $annee    = [int]$DATE_TEST.Substring(0, 4)
    $borneInf = ($annee - 2).ToString() + '0101'

    foreach ($p in $PRODUITS_SANS_LOT) {
        $matnr = $p.matnr
        Write-Host ''
        Write-Host "  --- $($p.app) | MATNR $($matnr.TrimStart('0')) ---" -ForegroundColor Yellow

        # Tous les lots dans la plage
        $lots = @(Read-SapTable -dest $dest `
            -table 'QALS' `
            -fields @('PRUEFLOS', 'ENSTEHDAT') `
            -where @("MATNR = '$matnr'", "AND ENSTEHDAT >= '$borneInf'", "AND ENSTEHDAT <= '$DATE_TEST'") `
            -maxrows 50)

        Write-Host "  $($lots.Count) lot(s) QALS entre $borneInf et $DATE_TEST :" -ForegroundColor Gray

        if ($lots.Count -eq 0) {
            # Essai sans filtre date
            $lotsAll = @(Read-SapTable -dest $dest `
                -table 'QALS' `
                -fields @('PRUEFLOS', 'ENSTEHDAT') `
                -where @("MATNR = '$matnr'") `
                -maxrows 10)
            Write-Host "  $($lotsAll.Count) lot(s) QALS sans filtre date :" -ForegroundColor Yellow
            foreach ($lot in $lotsAll) {
                Write-Host ("    PRUEFLOS=" + $lot.PRUEFLOS + " ENSTEHDAT=" + $lot.ENSTEHDAT) -ForegroundColor White
            }
            continue
        }

        # Pour chaque lot, verifier si QASE a des donnees le jour J
        foreach ($lot in ($lots | Sort-Object PRUEFLOS -Descending)) {
            $numLot = $lot.PRUEFLOS
            $qaseCheck = @(Read-SapTable -dest $dest `
                -table 'QASE' `
                -fields @('PROBENR', 'ERSTELLDAT') `
                -where @("PRUEFLOS = '$numLot'", "AND ERSTELLDAT = '$DATE_TEST'") `
                -maxrows 3)

            $status = if ($qaseCheck.Count -gt 0) { "QASE OK ($($qaseCheck.Count) resultats)" } else { "pas de QASE le $DATE_TEST" }
            Write-Host ("    LOT=" + $numLot + " ENSTEHDAT=" + $lot.ENSTEHDAT + " -> " + $status) -ForegroundColor White

            # Si pas de donnees le 31/03, verifier avec d autres dates proches
            if ($qaseCheck.Count -eq 0) {
                $qaseRecent = @(Read-SapTable -dest $dest `
                    -table 'QASE' `
                    -fields @('PROBENR', 'ERSTELLDAT') `
                    -where @("PRUEFLOS = '$numLot'") `
                    -maxrows 5)
                if ($qaseRecent.Count -gt 0) {
                    $dates = ($qaseRecent | Select-Object -ExpandProperty ERSTELLDAT | Sort-Object -Unique) -join ', '
                    Write-Host ("      Dernieres dates QASE : " + $dates) -ForegroundColor DarkYellow
                } else {
                    Write-Host '      Aucune donnee QASE du tout pour ce lot' -ForegroundColor DarkGray
                }
            }
        }
    }

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
