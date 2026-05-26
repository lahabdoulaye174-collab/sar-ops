# debug_get_lot.ps1
# Diagnostique pourquoi Get-LotActif retourne null pour goTotal

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

$MATNR_TEST = '000000000000005016'   # goTotal
$DATE_TEST  = '20210331'
$ANNEE      = [int]$DATE_TEST.Substring(0,4)
$BORNE_INF  = ($ANNEE - 2).ToString() + '0101'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfigDbg : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfigDbg(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfigDbg($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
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
    # ETAPE 1 : QALS avec borne inf + sup (comme Get-LotActif)
    # =========================================================================
    Write-Host ''
    Write-Host "  ETAPE 1 : QALS MATNR=$($MATNR_TEST.TrimStart('0')) entre $BORNE_INF et $DATE_TEST" -ForegroundColor Cyan
    $whereE1 = @("MATNR = '$MATNR_TEST'", "AND ENSTEHDAT >= '$BORNE_INF'", "AND ENSTEHDAT <= '$DATE_TEST'")
    Write-Host ("  WHERE : " + ($whereE1 -join ' ')) -ForegroundColor Gray

    $lots = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'ENSTEHDAT') `
        -where $whereE1 `
        -maxrows 100

    Write-Host "  => $($lots.Count) lot(s) trouves" -ForegroundColor Yellow
    if ($lots.Count -gt 0) {
        $lots | Sort-Object PRUEFLOS -Descending | ForEach-Object {
            Write-Host ("    PRUEFLOS=" + $_.PRUEFLOS + " ENSTEHDAT=" + $_.ENSTEHDAT) -ForegroundColor White
        }
    }

    # =========================================================================
    # ETAPE 2 : QALS sans borne inf (pour voir combien de lots au total)
    # =========================================================================
    Write-Host ''
    Write-Host "  ETAPE 2 : QALS MATNR=$($MATNR_TEST.TrimStart('0')) <= $DATE_TEST (sans borne inf, maxrows=200)" -ForegroundColor Cyan

    $lots2 = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'ENSTEHDAT') `
        -where @("MATNR = '$MATNR_TEST'", "AND ENSTEHDAT <= '$DATE_TEST'") `
        -maxrows 200

    Write-Host "  => $($lots2.Count) lot(s) trouves" -ForegroundColor Yellow
    if ($lots2.Count -gt 0) {
        $lots2 | Sort-Object ENSTEHDAT | ForEach-Object {
            Write-Host ("    PRUEFLOS=" + $_.PRUEFLOS + " ENSTEHDAT=" + $_.ENSTEHDAT) -ForegroundColor White
        }
    }

    # =========================================================================
    # ETAPE 3 : QALS sans filtre date (combien de lots total pour ce MATNR ?)
    # =========================================================================
    Write-Host ''
    Write-Host "  ETAPE 3 : QALS MATNR=$($MATNR_TEST.TrimStart('0')) sans filtre date (maxrows=200)" -ForegroundColor Cyan

    $lots3 = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'ENSTEHDAT') `
        -where @("MATNR = '$MATNR_TEST'") `
        -maxrows 200

    Write-Host "  => $($lots3.Count) lot(s) trouves" -ForegroundColor Yellow
    if ($lots3.Count -gt 0) {
        $lots3 | Sort-Object ENSTEHDAT -Descending | Select-Object -First 10 | ForEach-Object {
            Write-Host ("    PRUEFLOS=" + $_.PRUEFLOS + " ENSTEHDAT=" + $_.ENSTEHDAT) -ForegroundColor White
        }
        if ($lots3.Count -gt 10) { Write-Host "    ... et $($lots3.Count - 10) autres" -ForegroundColor DarkGray }
    }

    # =========================================================================
    # ETAPE 4 : Verifier directement le lot connu 890000000913
    # =========================================================================
    $LOT_CONNU = '890000000913'
    Write-Host ''
    Write-Host "  ETAPE 4 : QASE pour lot connu $LOT_CONNU le $DATE_TEST" -ForegroundColor Cyan

    $qaseTest = Read-SapTable -dest $dest `
        -table 'QASE' `
        -fields @('PROBENR', 'ERSTELLDAT') `
        -where @("PRUEFLOS = '$LOT_CONNU'", "AND ERSTELLDAT = '$DATE_TEST'") `
        -maxrows 5

    Write-Host "  => $($qaseTest.Count) resultat(s)" -ForegroundColor Yellow
    $qaseTest | ForEach-Object { Write-Host ("    PROBENR=" + $_.PROBENR + " ERSTELLDAT=" + $_.ERSTELLDAT) -ForegroundColor White }

    # =========================================================================
    # ETAPE 5 : Est-ce que le lot 890000000913 est dans QALS avec MATNR 5016 ?
    # =========================================================================
    Write-Host ''
    Write-Host "  ETAPE 5 : QALS pour lot $LOT_CONNU (quel MATNR ?)" -ForegroundColor Cyan

    $qalsLot = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'MATNR', 'ENSTEHDAT', 'KTEXTMAT') `
        -where @("PRUEFLOS = '$LOT_CONNU'") `
        -maxrows 5

    Write-Host "  => $($qalsLot.Count) entree(s) QALS" -ForegroundColor Yellow
    $qalsLot | ForEach-Object {
        Write-Host ("    LOT=" + $_.PRUEFLOS + " MATNR=" + $_.MATNR.TrimStart('0') + " DATE=" + $_.ENSTEHDAT + " DESC=" + $_.KTEXTMAT) -ForegroundColor White
    }

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
