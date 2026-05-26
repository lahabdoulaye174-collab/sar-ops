# valider_articles_labo.ps1
# Valide le mapping produits app <-> MATNR SAP
# Cherche aussi goDeTete, g201, g202 sur une plage elargie

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Plage elargie pour trouver les articles rares
$DATE_DEBUT = '20210101'
$DATE_FIN   = '20211231'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig2 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig2(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig2($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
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
    $fieldsTable = $func.GetTable('FIELDS')
    foreach ($field in $fields) {
        $fieldsTable.Append()
        $fieldsTable.SetValue('FIELDNAME', $field)
    }
    $optionsTable = $func.GetTable('OPTIONS')
    foreach ($condition in $where) {
        $optionsTable.Append()
        $optionsTable.SetValue('TEXT', $condition)
    }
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

function Get-Caracteristiques {
    param([object]$dest, [string]$matnr)
    $matnrSap = $matnr.PadLeft(18, '0')
    $lots = Read-SapTable -dest $dest -table 'QALS' `
        -fields @('PRUEFLOS', 'MATNR') `
        -where @("MATNR = '$matnrSap'", "AND ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'") `
        -maxrows 5
    if ($lots.Count -eq 0) { return @() }
    $numLot = if ($lots -is [array]) { $lots[0].PRUEFLOS } else { $lots.PRUEFLOS }
    $caract = Read-SapTable -dest $dest -table 'QAMV' `
        -fields @('MERKNR', 'KURZTEXT') `
        -where @("PRUEFLOS = '$numLot'") `
        -maxrows 100
    return $caract
}

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host '  Connexion SAP OK !' -ForegroundColor Green
    Write-Host ''

    # ══════════════════════════════════════════
    # ETAPE 1 : Tous les articles sur l'annee
    # pour trouver goDeTete, g201, g202
    # ══════════════════════════════════════════
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  TOUS LES ARTICLES QALS ($DATE_DEBUT - $DATE_FIN)" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $tousArticles = Read-SapTable -dest $dest -table 'QALS' `
        -fields @('MATNR', 'KTEXTMAT') `
        -where @("ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'") `
        -maxrows 1000

    $articlesUniques = $tousArticles | Sort-Object MATNR -Unique
    Write-Host "  $($articlesUniques.Count) article(s) distincts sur l'annee :" -ForegroundColor Green
    foreach ($a in $articlesUniques) {
        Write-Host ("    {0,-20} | {1}" -f $a.MATNR.TrimStart('0'), $a.KTEXTMAT) -ForegroundColor White
    }
    Write-Host ''

    # ══════════════════════════════════════════
    # ETAPE 2 : Valider les ambigus
    # essenceTotale : 1201 vs 1202
    # residuAtm     : 1400 vs 1401
    # ══════════════════════════════════════════
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  VALIDATION ARTICLES AMBIGUS' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $ambigus = @(
        @{ matnr='1201'; label='ESSENCE ORDINAIRE';  produit='essenceTotale ?' },
        @{ matnr='1202'; label='SUPERCARBURANT';     produit='essenceTotale ?' },
        @{ matnr='1400'; label='FUEL OIL 180';       produit='residuAtm ?' },
        @{ matnr='1401'; label='FUEL OIL 380 BTS';   produit='residuAtm ?' },
        @{ matnr='5005'; label='FUEL SOUS VIDE';     produit='residuSv ?' }
    )

    foreach ($a in $ambigus) {
        Write-Host ''
        Write-Host "  --- MATNR $($a.matnr) | $($a.label) | Candidat : $($a.produit) ---" -ForegroundColor Yellow
        $caract = Get-Caracteristiques -dest $dest -matnr $a.matnr
        if ($caract.Count -eq 0) {
            Write-Host '    Aucun lot trouve sur la periode' -ForegroundColor Red
        } else {
            foreach ($c in $caract) {
                Write-Host ("    MERKNR={0,-6} | {1}" -f $c.MERKNR.TrimStart('0'), $c.KURZTEXT) -ForegroundColor White
            }
        }
    }

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
