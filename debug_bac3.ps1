# debug_bac3.ps1
# Les numeros 10-digits du screenshot UI sont-ils des PRUEFLOS dans QALS ?
# Et cherche BAC via QASE avec PRUEFLOS de ces sous-lots

$DLL1 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco.dll'
$DLL2 = 'C:\Windows\Microsoft.NET\assembly\GAC_64\sapnco_utils\v4.0_3.1.0.42__50436dca5c7f7d23\sapnco_utils.dll'
$SAP_HOST='10.113.255.43'; $SAP_SYSNR='00'; $SAP_CLIENT='600'; $SAP_USER='Qual_1'; $SAP_PASSWD='Sar@2025'

Add-Type -Path $DLL1; Add-Type -Path $DLL2
$code = @'
#pragma warning disable 67
using System; using SAP.Middleware.Connector;
public class SapConfigBac3 : IDestinationConfiguration {
    private string host,sysnr,client,user,passwd;
    public SapConfigBac3(string h,string s,string c,string u,string p){host=h;sysnr=s;client=c;user=u;passwd=p;}
    public RfcConfigParameters GetParameters(string name){var p=new RfcConfigParameters();p.Add(RfcConfigParameters.Name,name);p.Add(RfcConfigParameters.AppServerHost,host);p.Add(RfcConfigParameters.SystemNumber,sysnr);p.Add(RfcConfigParameters.Client,client);p.Add(RfcConfigParameters.User,user);p.Add(RfcConfigParameters.Password,passwd);p.Add(RfcConfigParameters.Language,"FR");return p;}
    public bool ChangeEventsSupported(){return false;}
    public event RfcDestinationManager.ConfigurationChangeHandler ConfigurationChanged;
}
#pragma warning restore 67
'@
Add-Type -TypeDefinition $code -ReferencedAssemblies $DLL1,$DLL2
$config = New-Object SapConfigBac3($SAP_HOST,$SAP_SYSNR,$SAP_CLIENT,$SAP_USER,$SAP_PASSWD)
[SAP.Middleware.Connector.RfcDestinationManager]::RegisterDestinationConfiguration($config)

function RST { param($d,$t,$f,$w,$m=50)
    $fn=$d.Repository.CreateFunction('RFC_READ_TABLE')
    $fn.SetValue('QUERY_TABLE',$t); $fn.SetValue('DELIMITER','|'); $fn.SetValue('ROWCOUNT',$m)
    $ft=$fn.GetTable('FIELDS'); foreach($x in $f){$ft.Append();$ft.SetValue('FIELDNAME',$x)}
    $ot=$fn.GetTable('OPTIONS'); foreach($x in $w){$ot.Append();$ot.SetValue('TEXT',$x)}
    $fn.Invoke($d); $dt=$fn.GetTable('DATA'); $fd=$fn.GetTable('FIELDS')
    $defs=@(); for($i=0;$i -lt $fd.Count;$i++){$defs+=[PSCustomObject]@{N=$fd[$i].GetValue('FIELDNAME');O=[int]$fd[$i].GetValue('OFFSET');L=[int]$fd[$i].GetValue('LENGTH')}}
    $res=@(); for($i=0;$i -lt $dt.Count;$i++){$row=$dt[$i].GetValue('WA');$o=[PSCustomObject]@{};foreach($fd in $defs){$v='';if($fd.O -lt $row.Length){$len=[Math]::Min($fd.L,$row.Length-$fd.O);$v=$row.Substring($fd.O,$len).Trim()};$o|Add-Member -NotePropertyName $fd.N -NotePropertyValue $v};$res+=$o}
    return $res
}

try {
    $dest = [SAP.Middleware.Connector.RfcDestinationManager]::GetDestination('SAP_LABO')
    $dest.Ping(); Write-Host '  SAP OK' -ForegroundColor Green

    # Test si 2000013119 est un PRUEFLOS dans QALS
    Write-Host ''
    Write-Host '  QALS pour les numeros 10-digits du screenshot' -ForegroundColor Cyan
    $testLots = @('000002000013119','000002000013135','000002000013141')
    foreach ($l in $testLots) {
        $r = @(RST -d $dest -t 'QALS' -f @('PRUEFLOS','MATNR','KTEXTMAT','ENSTEHDAT') -w @("PRUEFLOS = '$l'") -m 1)
        if ($r.Count -gt 0) {
            Write-Host ("  LOT=$l MATNR=$($r[0].MATNR.TrimStart('0')) DESC=$($r[0].KTEXTMAT) DATE=$($r[0].ENSTEHDAT)") -ForegroundColor White
        } else {
            Write-Host "  LOT=$l : pas dans QALS" -ForegroundColor DarkGray
        }
    }

    # Chercher dans QALS les lots avec PRUEFLOS >= 000002000000000
    # Ces lots commencent par 2 = sous-lots echantillons physiques
    Write-Host ''
    Write-Host '  QALS lots commencant par 2... (sous-lots echantillons)' -ForegroundColor Cyan
    $sublots = @(RST -d $dest -t 'QALS' -f @('PRUEFLOS','MATNR','KTEXTMAT','ENSTEHDAT','WERK') `
        -w @("PRUEFLOS >= '000002000013100'","AND PRUEFLOS <= '000002000013200'") -m 20)
    Write-Host "  $($sublots.Count) sous-lots" -ForegroundColor Yellow
    foreach ($r in $sublots) {
        Write-Host ("  LOT=$($r.PRUEFLOS.TrimStart('0').PadRight(12)) MATNR=$($r.MATNR.TrimStart('0').PadRight(6)) DESC=$($r.KTEXTMAT)") -ForegroundColor White
    }

    # Chercher dans QASE directement avec ces numeros
    Write-Host ''
    Write-Host '  QASE avec PRUEFLOS = 000002000013119' -ForegroundColor Cyan
    $l0 = '000002000013119'
    $qase = @(RST -d $dest -t 'QASE' -f @('PROBENR','MERKNR','MASCHINE','PRUEFBEMKT') -w @("PRUEFLOS = '$l0'") -m 5)
    Write-Host "  $($qase.Count) lignes" -ForegroundColor Yellow
    foreach ($r in $qase) {
        Write-Host ("  PB=$($r.PROBENR.TrimStart('0')) MK=$($r.MERKNR.TrimStart('0')) MASCHINE=[$($r.MASCHINE)] BEMKT=[$($r.PRUEFBEMKT)]") -ForegroundColor White
    }

    # QALS avec PRUEFLOS LIKE 000002... sur la periode 2021
    Write-Host ''
    Write-Host '  QALS periode 2021 avec PRUEFLOS >= 000002000000000 MATNR=1203' -ForegroundColor Cyan
    $q2 = @(RST -d $dest -t 'QALS' -f @('PRUEFLOS','MATNR','KTEXTMAT','ENSTEHDAT') `
        -w @("MATNR = '000000000000001203'","AND PRUEFLOS >= '000002000000000000'") -m 20)
    Write-Host "  $($q2.Count) lots" -ForegroundColor Yellow
    foreach ($r in $q2) { Write-Host ("  $($r.PRUEFLOS) $($r.KTEXTMAT) $($r.ENSTEHDAT)") -ForegroundColor White }

} catch {
    Write-Host "  ERREUR: $_" -ForegroundColor Red
} finally {
    try { [SAP.Middleware.Connector.RfcDestinationManager]::UnregisterDestinationConfiguration($config) } catch {}
}
