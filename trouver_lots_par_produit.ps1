# trouver_lots_par_produit.ps1
# Pour chaque produit (MATNR), identifie le lot courant (running lot) dans QASE :
# le lot qui accumule les analyses quotidiennes du labo.
# Critere : lot QASE avec le plus grand nombre de PROBENR distincts sur 2018-2023.
# Produit aussi le mapping MATNR -> lot courant -> creNeaux PROBENR

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Les 12 produits confirmes (g201 et g202 en attente)
$PRODUITS = @(
    @{ app='essenceLeger';  matnr='000000000000001200'; label='ESSENCE LEGERE'       },
    @{ app='essenceTotale'; matnr='000000000000001202'; label='SUPERCARBURANT'        },
    @{ app='naphta';        matnr='000000000000001203'; label='NAPHTA'                },
    @{ app='kerosene';      matnr='000000000000001304'; label='KEROSENE'              },
    @{ app='goAtm';         matnr='000000000000005014'; label='GAS-OIL ATMOSPHERIQUE' },
    @{ app='goSv';          matnr='000000000000005015'; label='GASOIL SOUS VIDE'      },
    @{ app='goTotal';       matnr='000000000000005016'; label='GASOIL TOTAL'          },
    @{ app='goDeTete';      matnr='000000000000001306'; label='GASOIL TETE'           },
    @{ app='goLourd';       matnr='000000000000001305'; label='GASOIL LOURD'          },
    @{ app='residuSv';      matnr='000000000000005005'; label='FUEL SOUS VIDE'        },
    @{ app='residuAtm';     matnr='000000000000001401'; label='FUEL OIL 380 BTS'      },
    @{ app='reformat';      matnr='000000000000001205'; label='REFORMAT'              }
)

# Date de reference pour valider le lot courant
$DATE_REF_DEB = '20210101'
$DATE_REF_FIN = '20211231'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig6 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig6(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig6($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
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

# Determine le creneau a partir du rang du PROBENR dans la journee
# Regles issues de l'analyse : PROBENRs tries => rang 1=h7, 2=h15, 3=h23
# (pour 6 PROBENRs => rangs pairs 2,4,6 = h7,h15,h23)
function Get-Creneau {
    param([int]$rang, [int]$total)
    if ($total -le 3) {
        switch ($rang) { 1 { return 'h7' } 2 { return 'h15' } 3 { return 'h23' } }
    } else {
        # Paires : premier du groupe = h7, deuxieme = h15, troisieme = h23
        $groupe = [Math]::Ceiling($rang / 2)
        switch ($groupe) { 1 { return 'h7' } 2 { return 'h15' } 3 { return 'h23' } }
    }
    return 'h7'
}

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping()
    Write-Host '  Connexion SAP OK !' -ForegroundColor Green
    Write-Host ''

    $mappingFinal = @{}

    foreach ($produit in $PRODUITS) {
        $matnr   = $produit.matnr
        $app     = $produit.app
        $label   = $produit.label
        $matnrCourt = $matnr.TrimStart('0')

        Write-Host '=======================================================' -ForegroundColor Cyan
        Write-Host "  $app ($matnrCourt - $label)" -ForegroundColor Cyan
        Write-Host '=======================================================' -ForegroundColor Cyan

        # --- Etape A : tous les lots QALS pour ce produit (2018-2023) ---
        $lots = Read-SapTable -dest $dest `
            -table 'QALS' `
            -fields @('PRUEFLOS', 'ENSTEHDAT') `
            -where @("MATNR = '$matnr'", "AND ENSTEHDAT >= '$DATE_REF_DEB'", "AND ENSTEHDAT <= '$DATE_REF_FIN'") `
            -maxrows 200

        Write-Host "  $($lots.Count) lot(s) QALS sur 2021" -ForegroundColor Gray

        if ($lots.Count -eq 0) {
            Write-Host '  Aucun lot QALS. Essai sans date...' -ForegroundColor Yellow
            $lots = Read-SapTable -dest $dest `
                -table 'QALS' `
                -fields @('PRUEFLOS', 'ENSTEHDAT') `
                -where @("MATNR = '$matnr'") `
                -maxrows 10
            Write-Host "  $($lots.Count) lot(s) QALS total" -ForegroundColor Yellow
        }

        if ($lots.Count -eq 0) {
            Write-Host '  SKIP : aucun lot trouve.' -ForegroundColor Red
            continue
        }

        # --- Etape B : pour chaque lot, compter les PROBENR distincts dans QASE ---
        # Le lot courant aura le plus grand nombre de PROBENR (accumulation quotidienne)
        $meilleurLot    = $null
        $meilleurCount  = 0

        # Tester les 5 lots avec les numeros les plus petits (= les plus anciens = running lots)
        $lotsTest = $lots | Sort-Object PRUEFLOS | Select-Object -First 5

        foreach ($lot in $lotsTest) {
            $numLot = $lot.PRUEFLOS
            $qaseCount = Read-SapTable -dest $dest `
                -table 'QASE' `
                -fields @('PROBENR') `
                -where @("PRUEFLOS = '$numLot'") `
                -maxrows 500

            $nbProbenr = ($qaseCount | Select-Object -ExpandProperty PROBENR | Sort-Object -Unique).Count
            Write-Host ("  Lot {0} ({1}) : {2} PROBENR distincts" -f $numLot, $lot.ENSTEHDAT, $nbProbenr) -ForegroundColor White

            if ($nbProbenr -gt $meilleurCount) {
                $meilleurCount = $nbProbenr
                $meilleurLot   = $numLot
            }
        }

        Write-Host "  => Lot courant retenu : $meilleurLot ($meilleurCount PROBENR)" -ForegroundColor Green

        # --- Etape C : verifier que ce lot a des donnees sur la date de reference ---
        # Utiliser une date avec des donnees connues (2021-03-31)
        $dateVerif = '20210331'
        $qaseVerif = Read-SapTable -dest $dest `
            -table 'QASE' `
            -fields @('PROBENR', 'MERKNR', 'MESSWERT') `
            -where @("PRUEFLOS = '$meilleurLot'", "AND ERSTELLDAT = '$dateVerif'") `
            -maxrows 200

        $probenrsVerif = ($qaseVerif | Select-Object -ExpandProperty PROBENR |
                         ForEach-Object { $_.TrimStart('0') } | Sort-Object { [int]$_ } -Unique)

        Write-Host ("  Verif {0} : {1} resultats, PROBENR : {2}" -f $dateVerif, $qaseVerif.Count, ($probenrsVerif -join ',')) -ForegroundColor Cyan

        # Determiner le triplet principal (voting)
        $parMerknr = @{}
        foreach ($r in $qaseVerif) {
            $mk = $r.MERKNR.TrimStart('0')
            $pb = $r.PROBENR.TrimStart('0')
            if (-not $parMerknr.ContainsKey($mk)) { $parMerknr[$mk] = @() }
            if ($parMerknr[$mk] -notcontains $pb) { $parMerknr[$mk] += $pb }
        }

        $votes = @{}
        foreach ($entry in ($parMerknr.GetEnumerator() | Where-Object { $_.Value.Count -eq 3 })) {
            $key = ($entry.Value | Sort-Object { [int]$_ }) -join '|'
            if (-not $votes.ContainsKey($key)) { $votes[$key] = 0 }
            $votes[$key]++
        }

        $topTriplet = $votes.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1
        $h7pb = ''; $h15pb = ''; $h23pb = ''
        if ($topTriplet) {
            $pbs = $topTriplet.Key.Split('|')
            $h7pb = $pbs[0]; $h15pb = $pbs[1]; $h23pb = $pbs[2]
            Write-Host ("  Triplet {0} : h7={1} h15={2} h23={3} ({4} votes)" -f $dateVerif, $h7pb, $h15pb, $h23pb, $topTriplet.Value) -ForegroundColor Yellow
        } else {
            Write-Host "  Aucun triplet trouve sur $dateVerif" -ForegroundColor Red
        }

        $mappingFinal[$app] = @{
            matnr        = $matnrCourt
            label        = $label
            lot_courant  = $meilleurLot
            nb_probenr   = $meilleurCount
            verif_date   = $dateVerif
            verif_h7     = $h7pb
            verif_h15    = $h15pb
            verif_h23    = $h23pb
            verif_total  = $qaseVerif.Count
        }

        Write-Host ''
    }

    # =========================================================================
    # RECAP FINAL
    # =========================================================================
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  RECAP : Lots courants identifies' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan
    foreach ($k in ($mappingFinal.Keys | Sort-Object)) {
        $v = $mappingFinal[$k]
        $ligne = '  ' + $k.PadRight(15) + ' | MATNR=' + $v.matnr.PadRight(6) + ' | Lot=' + $v.lot_courant + ' | ' + $v.nb_probenr + ' PROBENR'
        Write-Host $ligne -ForegroundColor White
    }

    # =========================================================================
    # EXPORT JSON
    # =========================================================================
    $mappingFinal | ConvertTo-Json -Depth 4 |
        Out-File -FilePath 'lots_courants_par_produit.json' -Encoding UTF8

    Write-Host ''
    Write-Host '  Export : lots_courants_par_produit.json' -ForegroundColor Green
    Write-Host '  TERMINE ! On peut maintenant coder l extraction finale.' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
