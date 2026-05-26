# explorer_matnr_labo.ps1
# Trouve les MATNR SAP manquants pour les produits app non identifies :
#   naphta, kerosene, go_sv, go_total, go_de_tete, go_lourd, reformat, g201, g202
#
# Strategies :
#   1. Recherche par description dans MAKT (mots-cles produits raffinerie)
#   2. Scan QALS sur 5 ans (2018-2023) pour tous les MATNR distincts
#   3. Pour chaque MATNR trouve, affiche ses caracteristiques QAMV (1 lot)

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'

$SAP_HOST   = '10.113.255.43'
$SAP_SYSNR  = '00'
$SAP_CLIENT = '600'
$SAP_USER   = 'Qual_1'
$SAP_PASSWD = 'Sar@2025'

# Plage elargie : 5 ans pour capturer les articles rares
$DATE_DEBUT = '20180101'
$DATE_FIN   = '20231231'

Add-Type -Path $DLL1
Add-Type -Path $DLL2

$code = @'
#pragma warning disable 67
using System;
using SAP.Middleware.Connector;
public class SapConfig3 : IDestinationConfiguration {
    private string host, sysnr, client, user, passwd;
    public SapConfig3(string h, string s, string c, string u, string p) {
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
$config = New-Object SapConfig3($SAP_HOST, $SAP_SYSNR, $SAP_CLIENT, $SAP_USER, $SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

# ─────────────────────────────────────────────────────────────────────────────
# Fonction helper generique
# ─────────────────────────────────────────────────────────────────────────────
function Read-SapTable {
    param(
        [object]$dest,
        [string]$table,
        [string[]]$fields,
        [string[]]$where,
        [int]$maxrows = 1000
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

    # ══════════════════════════════════════════════════════════════════════════
    # ETAPE 1 : Recherche par mots-cles dans MAKT (descriptions materiaux)
    # ══════════════════════════════════════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 1 : Recherche MAKT (descriptions materiaux SAP)' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    # Mots-cles a chercher (en francais et variantes SAP)
    $motsCles = @(
        @{ mot = 'NAPHTA';      produit = 'naphta'     },
        @{ mot = 'NAPHTHA';     produit = 'naphta'     },
        @{ mot = 'KEROSENE';    produit = 'kerosene'   },
        @{ mot = 'KERO';        produit = 'kerosene'   },
        @{ mot = 'JET';         produit = 'kerosene'   },
        @{ mot = 'GASOIL';      produit = 'goAtm'      },
        @{ mot = 'FUEL SOUS VIDE'; produit = 'goSv ?'  },
        @{ mot = 'DISTILLAT';   produit = 'goSv ?'     },
        @{ mot = 'REFORMER';    produit = 'reformat'   },
        @{ mot = 'REFORMAT';    produit = 'reformat'   },
        @{ mot = 'REFORMATE';   produit = 'reformat'   },
        @{ mot = 'G-201';       produit = 'g201'       },
        @{ mot = 'G 201';       produit = 'g201'       },
        @{ mot = 'G-202';       produit = 'g202'       },
        @{ mot = 'G 202';       produit = 'g202'       },
        @{ mot = 'TETE';        produit = 'goDeTete'   },
        @{ mot = 'LOURD';       produit = 'goLourd'    },
        @{ mot = 'LEGER';       produit = 'essenceLeger'},
        @{ mot = 'SUPER';       produit = 'essenceTotale'},
        @{ mot = 'BUTANE';      produit = 'butane'     },
        @{ mot = 'BRUT';        produit = 'brut'       }
    )

    $resultatsMakt = @{}
    foreach ($mc in $motsCles) {
        $rows = Read-SapTable -dest $dest `
            -table 'MAKT' `
            -fields @('MATNR', 'MAKTX') `
            -where @("SPRAS = 'F'", "AND MAKTX LIKE '%$($mc.mot)%'") `
            -maxrows 50
        # Essai en anglais si rien trouve
        if ($rows.Count -eq 0) {
            $rows = Read-SapTable -dest $dest `
                -table 'MAKT' `
                -fields @('MATNR', 'MAKTX') `
                -where @("SPRAS = 'E'", "AND MAKTX LIKE '%$($mc.mot)%'") `
                -maxrows 50
        }
        if ($rows.Count -gt 0) {
            foreach ($r in $rows) {
                $key = $r.MATNR.TrimStart('0')
                if (-not $resultatsMakt.ContainsKey($key)) {
                    $resultatsMakt[$key] = [PSCustomObject]@{
                        MATNR   = $key
                        MAKTX   = $r.MAKTX
                        Candidat = $mc.produit
                    }
                }
            }
        }
    }

    if ($resultatsMakt.Count -gt 0) {
        Write-Host "  $($resultatsMakt.Count) materiau(x) trouve(s) par mots-cles :" -ForegroundColor Green
        foreach ($r in ($resultatsMakt.Values | Sort-Object MATNR)) {
            Write-Host ("    MATNR={0,-10} | {1,-40} | Candidat : {2}" -f $r.MATNR, $r.MAKTX, $r.Candidat) -ForegroundColor White
        }
    } else {
        Write-Host '  Aucun resultat MAKT (langue F/E).' -ForegroundColor Yellow
    }

    # ══════════════════════════════════════════════════════════════════════════
    # ETAPE 2 : Scan QALS sur 5 ans — tous les MATNR distincts
    # ══════════════════════════════════════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host "  ETAPE 2 : Scan QALS $DATE_DEBUT - $DATE_FIN (tous MATNR)" -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $tousLots = Read-SapTable -dest $dest `
        -table 'QALS' `
        -fields @('MATNR', 'KTEXTMAT', 'WERK') `
        -where @("ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'", "AND WERK = 'RAFF'") `
        -maxrows 2000

    $articlesUniques = $tousLots | Sort-Object MATNR -Unique
    Write-Host "  $($articlesUniques.Count) article(s) distincts QALS (site RAFF) :" -ForegroundColor Green
    Write-Host ''

    # Articles cibles (MATNR courts = produits finis, pas pieces/reactifs)
    $articlesCibles = $articlesUniques | Where-Object {
        $num = 0
        [int]::TryParse($_.MATNR.TrimStart('0'), [ref]$num) -and $num -lt 10000
    }
    Write-Host "  Articles avec MATNR < 10000 (produits finis probables) :" -ForegroundColor Yellow
    foreach ($a in $articlesCibles) {
        Write-Host ("    MATNR={0,-8} | {1}" -f $a.MATNR.TrimStart('0'), $a.KTEXTMAT) -ForegroundColor White
    }

    # ══════════════════════════════════════════════════════════════════════════
    # ETAPE 3 : Pour chaque article cible, lire QAMV (caracteristiques)
    # Pour identifier quels MERKNR sont utilises
    # ══════════════════════════════════════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  ETAPE 3 : Caracteristiques QAMV par article' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $mappingComplet = @{}

    foreach ($article in $articlesCibles) {
        $matnr    = $article.MATNR
        $matnrNum = $matnr.TrimStart('0')
        Write-Host ''
        Write-Host "  --- MATNR $matnrNum | $($article.KTEXTMAT) ---" -ForegroundColor Yellow

        # Trouver un lot recent
        $lots = Read-SapTable -dest $dest `
            -table 'QALS' `
            -fields @('PRUEFLOS', 'ENSTEHDAT') `
            -where @("MATNR = '$matnr'", "AND ENSTEHDAT >= '$DATE_DEBUT'", "AND ENSTEHDAT <= '$DATE_FIN'") `
            -maxrows 3

        if ($lots.Count -eq 0) {
            Write-Host '    Aucun lot trouve sur la periode.' -ForegroundColor Red
            continue
        }

        # Prendre le lot le plus recent
        $lot = ($lots | Sort-Object ENSTEHDAT -Descending)[0]
        $numLot = $lot.PRUEFLOS
        Write-Host "    Lot : $numLot | Date : $($lot.ENSTEHDAT)" -ForegroundColor Gray

        # Lire les caracteristiques
        $caracts = Read-SapTable -dest $dest `
            -table 'QAMV' `
            -fields @('MERKNR', 'KURZTEXT') `
            -where @("PRUEFLOS = '$numLot'") `
            -maxrows 100

        if ($caracts.Count -eq 0) {
            Write-Host '    Aucune caracteristique QAMV trouvee.' -ForegroundColor Red
        } else {
            $mappingComplet[$matnrNum] = @{
                label   = $article.KTEXTMAT
                merknrs = @()
            }
            foreach ($c in $caracts) {
                $merknrNum = $c.MERKNR.TrimStart('0')
                Write-Host ("    MERKNR={0,-6} | {1}" -f $merknrNum, $c.KURZTEXT) -ForegroundColor White
                $mappingComplet[$matnrNum].merknrs += [PSCustomObject]@{
                    merknr = $merknrNum
                    label  = $c.KURZTEXT
                }
            }
        }
    }

    # ══════════════════════════════════════════════════════════════════════════
    # EXPORT JSON — mapping complet MATNR -> produit -> MERKNR -> mesure
    # ══════════════════════════════════════════════════════════════════════════
    Write-Host ''
    Write-Host '=======================================================' -ForegroundColor Cyan
    Write-Host '  EXPORT JSON : mapping_matnr_merknr.json' -ForegroundColor Cyan
    Write-Host '=======================================================' -ForegroundColor Cyan

    $export = @{
        date_scan      = (Get-Date -Format 'yyyy-MM-dd')
        periode        = "$DATE_DEBUT - $DATE_FIN"
        makt_resultats = @($resultatsMakt.Values)
        qals_articles  = @($articlesCibles)
        mapping_merknr = $mappingComplet
    }

    $json = $export | ConvertTo-Json -Depth 6
    $json | Out-File -FilePath 'mapping_matnr_merknr.json' -Encoding UTF8
    Write-Host '  Fichier cree : mapping_matnr_merknr.json' -ForegroundColor Green
    Write-Host ''
    Write-Host '  TERMINE. Lancez ensuite : .\explorer_creneau_labo.ps1' -ForegroundColor Cyan

} catch {
    Write-Host "  ERREUR : $_" -ForegroundColor Red
    Write-Host $_.ScriptStackTrace -ForegroundColor DarkRed
} finally {
    try {
        [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config)
    } catch {}
}
