# explorer_creneau_labo.ps1
# Identifie le mapping PROBENR -> creneau (h7 / h15 / h23)
# en lisant la table QASB (details des echantillons physiques SAP QM)
#
# Repond a la question : pour un lot donne, quel PROBENR correspond a 7h, 15h, 23h ?
# Aussi : verifie QASE pour voir combien de PROBENR distincts par mesure

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

$LOT_TEST   = '890000000913'
$MATNR_TEST = '000000000000001301'
$DATE_TEST  = '20210331'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig4 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig4(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig4($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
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
    # ETAPE 1 : QASB - details echantillons pour le lot test
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 1 : QASB - Echantillons du lot $LOT_TEST" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $qasb = @()
    try {
        $qasb = Read-SapTable -dest $dest `
            -table 'QASB' `
            -fields @('PROBENR', 'PRUEFLOS', 'ENTNAHMEDAT', 'ENTNAHMEZEIT', 'PROBENBEZ', 'PROBENSTATUS') `
            -where @("PRUEFLOS = '$LOT_TEST'") `
            -maxrows 50
    } catch {
        Write-Host "  QASB (champs standard) inaccessible : $_" -ForegroundColor Yellow
    }

    if ($qasb.Count -gt 0) {
        Write-Host "  $($qasb.Count) echantillon(s) trouve(s) :" -ForegroundColor Green
        Write-Host ''
        foreach ($s in ($qasb | Sort-Object PROBENR)) {
            $heure = $s.ENTNAHMEZEIT
            if ($heure.Length -ge 6) {
                $heure = $heure.Substring(0,2) + ':' + $heure.Substring(2,2) + ':' + $heure.Substring(4,2)
            }
            $ligne = '  PROBENR=' + $s.PROBENR.TrimStart('0').PadRight(8) + `
                     ' DATE=' + $s.ENTNAHMEDAT.PadRight(10) + `
                     ' HEURE=' + $heure.PadRight(10) + `
                     ' DESIG=' + $s.PROBENBEZ
            Write-Host $ligne -ForegroundColor White
        }
    } else {
        Write-Host '  QASB vide ou inaccessible. Tentative champs alternatifs...' -ForegroundColor Yellow
        try {
            $qasbAlt = Read-SapTable -dest $dest `
                -table 'QASB' `
                -fields @('PROBENR', 'PRUEFLOS', 'ENTNAHMEDAT', 'PRUEFDAT', 'BEZEICHNUNG') `
                -where @("PRUEFLOS = '$LOT_TEST'") `
                -maxrows 50
            if ($qasbAlt.Count -gt 0) {
                Write-Host "  $($qasbAlt.Count) echantillon(s) (champs alt) :" -ForegroundColor Green
                $qasbAlt | Format-Table -AutoSize
                $qasb = $qasbAlt
            } else {
                Write-Host '  QASB completement vide pour ce lot.' -ForegroundColor Red
            }
        } catch {
            Write-Host "  QASB (champs alt) aussi inaccessible : $_" -ForegroundColor Red
        }
    }

    # =========================================================================
    # ETAPE 2 : QASE - combien de PROBENR distincts par MERKNR ?
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 2 : QASE - Structure PROBENR/MERKNR pour lot $LOT_TEST" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $qase = Read-SapTable -dest $dest `
        -table 'QASE' `
        -fields @('PROBENR', 'MERKNR', 'MESSWERT', 'VORGLFNR') `
        -where @("PRUEFLOS = '$LOT_TEST'") `
        -maxrows 500

    Write-Host "  $($qase.Count) resultats QASE pour ce lot" -ForegroundColor Green
    Write-Host ''

    $parMerknr = @{}
    foreach ($r in $qase) {
        $mk = $r.MERKNR.TrimStart('0')
        if (-not $parMerknr.ContainsKey($mk)) { $parMerknr[$mk] = @() }
        $parMerknr[$mk] += $r.PROBENR.TrimStart('0')
    }

    Write-Host '  MERKNR   | PROBENR presents (nb echantillons par mesure)' -ForegroundColor Cyan
    Write-Host ('  ' + ('-' * 60)) -ForegroundColor DarkGray
    foreach ($mk in ($parMerknr.Keys | Sort-Object { [int]$_ })) {
        $pbs = ($parMerknr[$mk] | Sort-Object -Unique) -join ', '
        $ligne = '  MERKNR=' + $mk.PadRight(6) + ' | ' + $pbs
        Write-Host $ligne -ForegroundColor White
    }

    $tousProbenr = ($qase | Select-Object -ExpandProperty PROBENR |
                   ForEach-Object { $_.TrimStart('0') } | Sort-Object -Unique)
    Write-Host ''
    Write-Host ("  PROBENR distincts : " + ($tousProbenr -join ', ')) -ForegroundColor Yellow
    Write-Host ("  Nombre total de PROBENR distincts : " + $tousProbenr.Count) -ForegroundColor Yellow

    # =========================================================================
    # ETAPE 3 : Plusieurs LOTS pour la meme date ?
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 3 : Tous les lots GASOIL du $DATE_TEST" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $lotsJour = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'MATNR', 'ENSTEHDAT', 'INSMK', 'BEARBSTATU', 'LOSMENGE') `
        -where @("MATNR = '$MATNR_TEST'", "AND ENSTEHDAT = '$DATE_TEST'") `
        -maxrows 20

    Write-Host "  $($lotsJour.Count) lot(s) GASOIL le $DATE_TEST :" -ForegroundColor Green
    foreach ($lot in $lotsJour) {
        $ligne = '    LOT=' + $lot.PRUEFLOS + ' | Qte=' + $lot.LOSMENGE + ' | Status=' + $lot.BEARBSTATU + ' | Type=' + $lot.INSMK
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # ETAPE 4 : Frequence des lots GASOIL - mars 2021
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 4 : Frequence des lots GASOIL (mars 2021)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $dateDebMars = '20210301'
    $dateFinMars = '20210331'

    $lotsMars = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('PRUEFLOS', 'ENSTEHDAT', 'INSMK') `
        -where @("MATNR = '$MATNR_TEST'", "AND ENSTEHDAT >= '$dateDebMars'", "AND ENSTEHDAT <= '$dateFinMars'") `
        -maxrows 100

    Write-Host "  $($lotsMars.Count) lot(s) GASOIL en mars 2021 :" -ForegroundColor Green
    $parJour = $lotsMars | Group-Object ENSTEHDAT | Sort-Object Name
    foreach ($g in $parJour) {
        $lotsIds = ($g.Group | ForEach-Object { $_.PRUEFLOS }) -join ', '
        $ligne = '    ' + $g.Name + ' : ' + $g.Count + ' lot(s) - ' + $lotsIds
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # ETAPE 5 : Si plusieurs lots le meme jour, comparer leurs PROBENR
    # =========================================================================
    if ($lotsJour.Count -gt 1) {
        Write-Host ''
        Write-Host '=======================================================' -ForegroundColor Cyan
        Write-Host "  ETAPE 5 : QASE compare entre les $($lotsJour.Count) lots du $DATE_TEST" -ForegroundColor Cyan
        Write-Host '=======================================================' -ForegroundColor Cyan

        foreach ($lot in $lotsJour) {
            $numLot = $lot.PRUEFLOS
            $qaseLot = Read-SapTable -dest $dest `
                -table 'QASE' `
                -fields @('PROBENR', 'MERKNR', 'MESSWERT') `
                -where @("PRUEFLOS = '$numLot'") `
                -maxrows 100

            $pbs = ($qaseLot | Select-Object -ExpandProperty PROBENR |
                   ForEach-Object { $_.TrimStart('0') } | Sort-Object -Unique) -join ', '
            $ligne = '  Lot ' + $numLot + ' : ' + $qaseLot.Count + ' resultats | PROBENR : ' + $pbs
            Write-Host $ligne -ForegroundColor White
        }
    } else {
        Write-Host ''
        Write-Host '  Un seul lot par jour -> les creNeaux h7/h15/h23 sont dans les PROBENR.' -ForegroundColor Yellow
    }

    # =========================================================================
    # ETAPE 6 : QASB brut - tester accessibilite
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 6 : QASB brut (lot $LOT_TEST)" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    try {
        $qasbBrut = Read-SapTable -dest $dest `
            -table 'QASB' `
            -fields @('PROBENR', 'PRUEFLOS') `
            -where @("PRUEFLOS = '$LOT_TEST'") `
            -maxrows 10
        Write-Host "  QASB accessible : $($qasbBrut.Count) ligne(s)" -ForegroundColor Green
        if ($qasbBrut.Count -gt 0) { $qasbBrut | Format-Table -AutoSize }
    } catch {
        Write-Host "  QASB inaccessible : $_" -ForegroundColor Red
    }

    # =========================================================================
    # EXPORT JSON
    # =========================================================================
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  EXPORT : creneau_mapping_analyse.json' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $structureMerknr = @()
    foreach ($mk in $parMerknr.Keys) {
        $structureMerknr += [PSCustomObject]@{
            merknr   = $mk
            probenrs = ($parMerknr[$mk] | Sort-Object -Unique)
        }
    }

    $export = @{
        lot_test          = $LOT_TEST
        matnr_test        = 'GASOIL 1301'
        date_test         = $DATE_TEST
        qasb_echantillons = $qasb
        qase_structure    = $structureMerknr
        probenr_distincts = $tousProbenr
        nb_probenr        = $tousProbenr.Count
        lots_du_jour      = $lotsJour
        nb_lots_du_jour   = $lotsJour.Count
        lots_mars_2021    = $lotsMars
    }

    $json = $export | ConvertTo-Json -Depth 5
    $json | Out-File -FilePath 'creneau_mapping_analyse.json' -Encoding UTF8
    Write-Host '  Fichier cree : creneau_mapping_analyse.json' -ForegroundColor Green
    Write-Host ''
    Write-Host '  TERMINE ! Lancez ensuite : .\explorer_matnr_labo.ps1' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
