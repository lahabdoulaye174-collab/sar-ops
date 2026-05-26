# trouver_g201_g202.ps1
# Cherche les MATNR SAP pour g201 (bac NG201 Q1) et g202 (bac NG202 Q1)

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
public class SapConfigG2 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfigG2(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfigG2($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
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

    # =========================================================================
    # PARTIE 1 : Recherche MAKT par mots-cles bac
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  PARTIE 1 : Recherche MAKT (descriptions materiaux)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $motsCles = @('NG201','NG202','G201','G202','G-201','G-202','G 201','G 202',
                  'NAPHTE','NAPHTHA','201','202')

    $trouves = @{}
    foreach ($mot in $motsCles) {
        foreach ($lang in @('F','E')) {
            $rows = @(Read-SapTable -dest $dest `
                -table 'MAKT' `
                -fields @('MATNR','MAKTX') `
                -where @("SPRAS = '$lang'", "AND MAKTX LIKE '%$mot%'") `
                -maxrows 20)
            foreach ($r in $rows) {
                $key = $r.MATNR
                if (-not $trouves.ContainsKey($key)) {
                    $trouves[$key] = [PSCustomObject]@{ MATNR=$r.MATNR.TrimStart('0'); MAKTX=$r.MAKTX; MotCle=$mot }
                    Write-Host ("  Mot='" + $mot + "' MATNR=" + $r.MATNR.TrimStart('0').PadRight(10) + " DESC=" + $r.MAKTX) -ForegroundColor White
                }
            }
        }
    }
    if ($trouves.Count -eq 0) {
        Write-Host '  Aucun resultat MAKT pour ces mots-cles.' -ForegroundColor Yellow
    }

    # =========================================================================
    # PARTIE 2 : QALS scan - produits proches de MATNR 1203 (naphta connu)
    # Chercher les MATNR 1201 a 1210
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  PARTIE 2 : QALS - MATNR voisins de 1203 (1201-1210)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $matnrsTest = @(
        '000000000000001201','000000000000001204',
        '000000000000001206','000000000000001207','000000000000001208',
        '000000000000001209','000000000000001210'
    )

    foreach ($m in $matnrsTest) {
        $lots = @(Read-SapTable -dest $dest `
            -table 'QALS' `
            -fields @('PRUEFLOS','MATNR','KTEXTMAT','ENSTEHDAT') `
            -where @("MATNR = '$m'") `
            -maxrows 2)
        if ($lots.Count -gt 0) {
            $l = $lots[0]
            Write-Host ("  MATNR=" + $l.MATNR.TrimStart('0').PadRight(8) + " DESC=" + $l.KTEXTMAT.PadRight(30) + " (ex: lot " + $l.PRUEFLOS + " " + $l.ENSTEHDAT + ")") -ForegroundColor White
        }
    }

    # =========================================================================
    # PARTIE 3 : QALS - tous les MATNR distincts site RAFF avec "NAPHTA" dans KTEXTMAT
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  PARTIE 3 : QALS - lots dont KTEXTMAT contient NAPH' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $lotsNaph = @(Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('MATNR','KTEXTMAT') `
        -where @("WERK = 'RAFF'", "AND KTEXTMAT LIKE '%NAPH%'") `
        -maxrows 200)

    $matnrsNaph = $lotsNaph | Sort-Object MATNR -Unique
    Write-Host "  $($matnrsNaph.Count) MATNR(s) distincts avec NAPH dans la description :" -ForegroundColor Green
    foreach ($r in $matnrsNaph) {
        Write-Host ("  MATNR=" + $r.MATNR.TrimStart('0').PadRight(10) + " DESC=" + $r.KTEXTMAT) -ForegroundColor White
    }

    # =========================================================================
    # PARTIE 4 : Pour chaque MATNR naphta-like trouve, verifier QASE sur 20210331
    # =========================================================================
    if ($matnrsNaph.Count -gt 0) {
        Write-Host ''
        Write-Host '=======================================================' -ForegroundColor Cyan
        Write-Host '  PARTIE 4 : QASE le 20210331 pour chaque MATNR NAPH' -ForegroundColor Cyan
        Write-Host '=======================================================' -ForegroundColor Cyan

        $annee    = 2021
        $borneInf = '20190101'
        $dateTest = '20210331'

        foreach ($r in $matnrsNaph) {
            $matnr = $r.MATNR
            if ($matnr -eq '000000000000001203') { continue } # naphta connu, skip

            $lots = @(Read-SapTable -dest $dest `
                -table 'QALS' `
                -fields @('PRUEFLOS','ENSTEHDAT') `
                -where @("MATNR = '$matnr'", "AND ENSTEHDAT >= '$borneInf'", "AND ENSTEHDAT <= '$dateTest'") `
                -maxrows 20)

            $lotActif = $null
            foreach ($lot in ($lots | Sort-Object PRUEFLOS -Descending)) {
                $test = @(Read-SapTable -dest $dest `
                    -table 'QASE' `
                    -fields @('PROBENR') `
                    -where @("PRUEFLOS = '$($lot.PRUEFLOS)'", "AND ERSTELLDAT = '$dateTest'") `
                    -maxrows 1)
                if ($test.Count -gt 0) { $lotActif = $lot.PRUEFLOS; break }
            }

            $status = if ($lotActif) { "LOT ACTIF = $lotActif" } else { "pas de QASE le $dateTest" }
            Write-Host ("  MATNR=" + $matnr.TrimStart('0').PadRight(8) + " " + $r.KTEXTMAT.PadRight(25) + " -> " + $status) -ForegroundColor White
        }
    }

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
