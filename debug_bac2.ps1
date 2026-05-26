# debug_bac2.ps1
# Cherche le champ BAC (NAPHTA FQ1/FQ2/FQ3) dans QASE et tables liees

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'
$SAP_HOST='10.113.255.43'; $SAP_SYSNR='00'; $SAP_CLIENT='600'; $SAP_USER='Qual_1'; $SAP_PASSWD='Sar@2025'

Add-Type -Path $DLL1; Add-Type -Path $DLL2
$code = @'
#pragma warning disable 67
using System; using SAP.Middleware.Connector;
public class SapConfigBac2 : IDestinationConfiguration {
    private string host,sysnr,client,user,passwd;
    public SapConfigBac2(string h,string s,string c,string u,string p){host=h;sysnr=s;client=c;user=u;passwd=p;}
    public RfcConfigParameters GetParameters(string name){var p=new RfcConfigParameters();p.Add(RfcConfigParameters.Name,name);p.Add(RfcConfigParameters.AppServerHost,host);p.Add(RfcConfigParameters.SystemNumber,sysnr);p.Add(RfcConfigParameters.Client,client);p.Add(RfcConfigParameters.User,user);p.Add(RfcConfigParameters.Password,passwd);p.Add(RfcConfigParameters.Language,"FR");return p;}
    public bool ChangeEventsSupported(){return false;}
    public event RfcDestinationManager.ConfigurationChangeHandler ConfigurationChanged;
}
#pragma warning restore 67
'@
Add-Type -TypeDefinition $code -ReferencedAssemblies $DLL1,$DLL2
$config = New-Object SapConfigBac2($SAP_HOST,$SAP_SYSNR,$SAP_CLIENT,$SAP_USER,$SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping(); Write-Host '  SAP OK' -ForegroundColor Green

    $lot = '890000000937'

    # =========================================================
    # Lire QASE brut (sans filtre FIELDS) et chercher "FQ" dans WA
    # =========================================================
    Write-Host ''
    Write-Host '  QASE raw - cherche "FQ" dans les 30 premieres lignes' -ForegroundColor Cyan
    $fn = $dest.Repository.CreateFunction('RFC_READ_TABLE')
    $fn.SetValue('QUERY_TABLE', 'QASE')
    $fn.SetValue('DELIMITER', '|')
    $fn.SetValue('ROWCOUNT', 30)
    $ot = $fn.GetTable('OPTIONS')
    $ot.Append(); $ot.SetValue('TEXT', "PRUEFLOS = '$lot'")
    $ot.Append(); $ot.SetValue('TEXT', "AND ERSTELLDAT = '20210331'")
    $fn.Invoke($dest)
    $dt = $fn.GetTable('DATA')
    $fd = $fn.GetTable('FIELDS')

    # Afficher le nom des champs + offset + longueur
    $cols = @()
    for ($i = 0; $i -lt $fd.Count; $i++) {
        $cols += [PSCustomObject]@{ N=$fd[$i].GetValue('FIELDNAME'); O=[int]$fd[$i].GetValue('OFFSET'); L=[int]$fd[$i].GetValue('LENGTH') }
    }

    # Chercher "FQ" ou "NG" dans chaque WA
    for ($i = 0; $i -lt $dt.Count; $i++) {
        $wa = $dt[$i].GetValue('WA')
        if ($wa -match 'FQ|NG2') {
            Write-Host ("  Ligne $i contient FQ/NG2 : WA longueur=$($wa.Length)") -ForegroundColor Yellow
            # Afficher les champs non vides
            foreach ($c in $cols) {
                if ($c.O -lt $wa.Length) {
                    $len = [Math]::Min($c.L, $wa.Length - $c.O)
                    $v = $wa.Substring($c.O, $len).Trim()
                    if ($v -ne '') { Write-Host ("    $($c.N.PadRight(20)) [$v]") -ForegroundColor White }
                }
            }
            break
        }
    }

    # =========================================================
    # Essayer QPAM (physical sample master)
    # =========================================================
    Write-Host ''
    Write-Host '  QPAM - echantillons physiques lot naphta' -ForegroundColor Cyan
    try {
        $fn2 = $dest.Repository.CreateFunction('RFC_READ_TABLE')
        $fn2.SetValue('QUERY_TABLE', 'QPAM')
        $fn2.SetValue('DELIMITER', '|')
        $fn2.SetValue('ROWCOUNT', 5)
        $ot2 = $fn2.GetTable('OPTIONS')
        $ot2.Append(); $ot2.SetValue('TEXT', "PRUEFLOS = '$lot'")
        $fn2.Invoke($dest)
        $dt2 = $fn2.GetTable('DATA'); $fd2 = $fn2.GetTable('FIELDS')
        Write-Host "    Nb champs QPAM: $($fd2.Count), lignes: $($dt2.Count)" -ForegroundColor Yellow
        if ($dt2.Count -gt 0) {
            $cols2 = @(); for ($i=0;$i -lt $fd2.Count;$i++){$cols2+=[PSCustomObject]@{N=$fd2[$i].GetValue('FIELDNAME');O=[int]$fd2[$i].GetValue('OFFSET');L=[int]$fd2[$i].GetValue('LENGTH')}}
            $wa2 = $dt2[0].GetValue('WA')
            foreach ($c in $cols2) {
                if ($c.O -lt $wa2.Length) {
                    $len=[Math]::Min($c.L,$wa2.Length-$c.O); $v=$wa2.Substring($c.O,$len).Trim()
                    if ($v -ne '') { Write-Host ("    $($c.N.PadRight(20)) [$v]") -ForegroundColor White }
                }
            }
        }
    } catch { Write-Host "    QPAM non disponible: $_" -ForegroundColor DarkGray }

    # =========================================================
    # Essayer QPAP (physical sample)
    # =========================================================
    foreach ($tbl in @('QPAP','Q05L','QPRB','QPAMPB')) {
        Write-Host ''
        Write-Host "  Test table $tbl" -ForegroundColor Cyan
        try {
            $fnx = $dest.Repository.CreateFunction('RFC_READ_TABLE')
            $fnx.SetValue('QUERY_TABLE', $tbl); $fnx.SetValue('ROWCOUNT', 1)
            $otx = $fnx.GetTable('OPTIONS'); $otx.Append(); $otx.SetValue('TEXT', "PRUEFLOS = '$lot'")
            $fnx.Invoke($dest)
            $dtx = $fnx.GetTable('DATA'); $fdx = $fnx.GetTable('FIELDS')
            Write-Host "    $tbl : $($fdx.Count) champs, $($dtx.Count) lignes" -ForegroundColor Yellow
        } catch { Write-Host "    $tbl : non disponible" -ForegroundColor DarkGray }
    }

} catch {
    Write-Host "  ERREUR: $_" -ForegroundColor Red
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
