# debug_bac_naphta.ps1
# Lit le champ MASCHINE (BAC) dans QASE pour le lot naphta 1203

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfigBac : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfigBac(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfigBac($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

function Read-SapTable {
    param([object]$dest, [string]$table, [string[]]$fields, [string[]]$where, [int]$maxrows = 200)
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

    # Lot naphta actif le 20210331
    $lot = '890000000937'

    Write-Host ''
    Write-Host "  Lot naphta $lot - QASE avec MASCHINE (BAC) le 20210331" -ForegroundColor Cyan

    $rows = @(Read-SapTable -dest $dest `
        -table 'QASE' `
        -fields @('PROBENR','ERSTELLDAT','MERKNR','MASCHINE','PRUEFBEMKT','VORGLFNR') `
        -where @("PRUEFLOS = '$lot'", "AND ERSTELLDAT = '20210331'") `
        -maxrows 30)

    Write-Host "  $($rows.Count) resultats" -ForegroundColor Yellow

    # Afficher MASCHINE distinct par PROBENR
    $parProbenr = @{}
    foreach ($r in $rows) {
        $pb = $r.PROBENR.TrimStart('0')
        if (-not $parProbenr.ContainsKey($pb)) {
            $parProbenr[$pb] = @{ MASCHINE=$r.MASCHINE; PRUEFBEMKT=$r.PRUEFBEMKT; VORGLFNR=$r.VORGLFNR; count=0 }
        }
        $parProbenr[$pb].count++
    }

    foreach ($pb in ($parProbenr.Keys | Sort-Object { [int]$_ })) {
        $v = $parProbenr[$pb]
        Write-Host ("  PROBENR=$($pb.PadRight(6)) MASCHINE=[$($v.MASCHINE)]  BEMKT=[$($v.PRUEFBEMKT)]  VORGLFNR=[$($v.VORGLFNR)]  ($($v.count) mesures)") -ForegroundColor White
    }

    # Aussi verifier sur quelques autres dates pour voir si le BAC change
    Write-Host ''
    Write-Host "  Valeurs MASCHINE distinctes sur toute la plage 2021 (lot $lot)" -ForegroundColor Cyan
    $allRows = @(Read-SapTable -dest $dest `
        -table 'QASE' `
        -fields @('PROBENR','ERSTELLDAT','MASCHINE') `
        -where @("PRUEFLOS = '$lot'", "AND ERSTELLDAT >= '20210101'", "AND ERSTELLDAT <= '20211231'") `
        -maxrows 500)

    $machinesVues = @{}
    foreach ($r in $allRows) {
        $m = $r.MASCHINE
        if (-not $machinesVues.ContainsKey($m)) { $machinesVues[$m] = 0 }
        $machinesVues[$m]++
    }
    foreach ($m in ($machinesVues.Keys | Sort-Object)) {
        Write-Host ("  MASCHINE=[$m]  ($($machinesVues[$m]) lignes)") -ForegroundColor White
    }

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
