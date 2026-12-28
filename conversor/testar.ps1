param([string]$Dir,[string]$Out,[string]$Plan)
# Abre o jogo da copia, segue o plano "segundos:acao" (foto NOME, tecla HEXVK [ms], mouse DX DY, clique [FOTO]) e fecha so o processo que abriu.
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System;using System.Runtime.InteropServices;
public class W{[DllImport("user32.dll")]public static extern IntPtr GetForegroundWindow();[DllImport("user32.dll")]public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
[DllImport("user32.dll")]public static extern bool SetForegroundWindow(IntPtr h);[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();[DllImport("user32.dll")]public static extern int GetSystemMetrics(int i);
[DllImport("user32.dll")]public static extern void keybd_event(byte v,byte s,uint f,UIntPtr e);[DllImport("user32.dll")]public static extern uint MapVirtualKey(uint c,uint t);
[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern int GetWindowText(IntPtr h,System.Text.StringBuilder s,int n);
[DllImport("user32.dll",CharSet=CharSet.Unicode)]public static extern IntPtr FindWindowEx(IntPtr a,IntPtr b,string c,string t);
[DllImport("user32.dll")]public static extern IntPtr SendMessage(IntPtr h,uint m,IntPtr w,IntPtr l);[DllImport("user32.dll",CharSet=CharSet.Unicode,EntryPoint="SendMessageW")]public static extern IntPtr SendText(IntPtr h,uint m,IntPtr w,System.Text.StringBuilder l);
[DllImport("user32.dll")]public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);[DllImport("user32.dll")]public static extern int GetDlgCtrlID(IntPtr h);
[DllImport("user32.dll")]public static extern void mouse_event(uint f,int x,int y,uint d,UIntPtr e);public struct PT{public int X,Y;}[DllImport("user32.dll")]public static extern bool GetCursorPos(out PT p);
public static string Dialogo(uint pid,string quer){IntPtr d=IntPtr.Zero;while((d=FindWindowEx(IntPtr.Zero,d,"#32770","Device Selection"))!=IntPtr.Zero){uint q;GetWindowThreadProcessId(d,out q);if(q!=pid)continue;string r="";IntPtr c=IntPtr.Zero;
while((c=FindWindowEx(d,c,"ComboBox",null))!=IntPtr.Zero){int n=(int)SendMessage(c,0x146,IntPtr.Zero,IntPtr.Zero);for(int i=0;i<n;i++){var t=new System.Text.StringBuilder(300);SendText(c,0x148,(IntPtr)i,t);r+="["+i+"] "+t+"; ";
if(t.ToString().Replace(" ","").ToUpper().StartsWith(quer)){SendMessage(c,0x14E,(IntPtr)i,IntPtr.Zero);SendMessage(d,0x111,(IntPtr)((1<<16)|GetDlgCtrlID(c)),c);}}
r+=" atual="+SendMessage(c,0x147,IntPtr.Zero,IntPtr.Zero)+"\n";}
PostMessage(FindWindowEx(d,IntPtr.Zero,"Button","OK"),0xF5,IntPtr.Zero,IntPtr.Zero);return r;}return "";}}
'@
[void][W]::SetProcessDPIAware()
$p=Start-Process "$Dir\gta-sa.exe" -WorkingDirectory $Dir -PassThru; $t0=Get-Date
for($i=0;$i -lt 12;$i++){Start-Sleep -Milliseconds 500;$r=[W]::Dialogo($p.Id,'1920X1080X32');if($r){$r;break}}
function Fg { $x=0; [void][W]::GetWindowThreadProcessId([W]::GetForegroundWindow(),[ref]$x); $x -eq $p.Id }
foreach($s in $Plan.Split(';')){ $a=$s.Trim().Split(' '); $w=[double]$a[0]-((Get-Date)-$t0).TotalSeconds; if($w -gt 0){Start-Sleep -Milliseconds ($w*1000)}
 $p.Refresh(); if($p.HasExited){"saiu aos $([int]((Get-Date)-$t0).TotalSeconds)s codigo $('{0:X}' -f $p.ExitCode)";break}
 if($a[1] -eq 'foto'){ if(Fg){ $b=New-Object Drawing.Bitmap ([W]::GetSystemMetrics(0)),([W]::GetSystemMetrics(1)); $g=[Drawing.Graphics]::FromImage($b); try{$g.CopyFromScreen(0,0,0,0,$b.Size);$b.Save("$Out\$($a[2]).png");"foto $($a[2]) $($b.Size)"}catch{"foto falhou: $_"};$g.Dispose();$b.Dispose() } else {$x=New-Object Text.StringBuilder 200;[void][W]::GetWindowText($p.MainWindowHandle,$x,200);"sem foco; janela do jogo: '$x' resp=$($p.Responding) mem=$([int]($p.WorkingSet64/1MB))MB"; if($p.MainWindowHandle -ne 0){[void][W]::SetForegroundWindow($p.MainWindowHandle)}} }
 elseif($a[1] -eq 'clique'){ if(Fg){ [W]::mouse_event(2,0,0,0,[UIntPtr]::Zero); Start-Sleep -Milliseconds 250; if($a[2]){ $b=New-Object Drawing.Bitmap ([W]::GetSystemMetrics(0)),([W]::GetSystemMetrics(1)); $g=[Drawing.Graphics]::FromImage($b); $g.CopyFromScreen(0,0,0,0,$b.Size);$b.Save("$Out\$($a[2]).png");$g.Dispose();$b.Dispose() }; [W]::mouse_event(4,0,0,0,[UIntPtr]::Zero) } }
 elseif($a[1] -eq 'mouse'){ if(Fg){ for($i=0;$i -lt 40;$i++){[W]::mouse_event(1,[int]$a[2]/40,[int]$a[3]/40,0,[UIntPtr]::Zero);Start-Sleep -Milliseconds 15}; $c=New-Object W+PT; [void][W]::GetCursorPos([ref]$c); "mouse $($a[2]) $($a[3]) cursor=$($c.X),$($c.Y)" } else {"mouse sem foco"} }
 elseif(Fg){ $v=[Convert]::ToByte($a[2],16); $sc=[byte][W]::MapVirtualKey($v,0); $e=0; if($v -ge 0x25 -and $v -le 0x28){$e=1}; $ms=120; if($a[3]){$ms=[int]$a[3]}; [W]::keybd_event($v,$sc,$e,[UIntPtr]::Zero); Start-Sleep -Milliseconds $ms; [W]::keybd_event($v,$sc,($e -bor 2),[UIntPtr]::Zero) } else {"tecla $($a[2]) nao enviada (sem foco)"} }
if(-not $p.HasExited){ "memoria $([int]($p.WorkingSet64/1MB))MB"; Stop-Process -Id $p.Id -Force }
