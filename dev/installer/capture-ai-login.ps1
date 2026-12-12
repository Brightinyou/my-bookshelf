# AI 연결(구독 로그인) 화면을 찍는다 (설명서 그림용, 2026-12-12).
# 조용히 설치 → 앱 열기 → «설정 창 열기» → 번호 입력 → 설치·로그인 화면을 일정 간격으로 찍는다.
param([string]$Setup = "Setup.exe", [string]$Out = "shots", [string]$Choice = "1", [string]$OpenUrl = "")
$ErrorActionPreference = "Continue"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public static class W {
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h, int a, out RECT r, int size);
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  public static void Click(int x, int y) { SetCursorPos(x, y); System.Threading.Thread.Sleep(300); mouse_event(2, 0, 0, 0, UIntPtr.Zero); mouse_event(4, 0, 0, 0, UIntPtr.Zero); }
}
"@
[W]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch { Write-Host "resolution: $_" }
# 브라우저 첫 실행 안내가 로그인 화면을 가리지 않게
foreach ($k in "HKLM:\SOFTWARE\Policies\Microsoft\Edge", "HKCU:\SOFTWARE\Policies\Microsoft\Edge") {
  New-Item -Path $k -Force | Out-Null
  Set-ItemProperty -Path $k -Name HideFirstRunExperience -Value 1 -Type DWord
}
$n = 0
function Title($h) { $s = New-Object Text.StringBuilder 300; [W]::GetWindowText($h, $s, 300) | Out-Null; $s.ToString() }
function Shot([string]$name) {
  $script:n++
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
  $g = [Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size); $g.Dispose()
  $base = "{0}\{1:d2}_{2}" -f $Out, $script:n, $name
  $bmp.Save("$base.full.png", [Drawing.Imaging.ImageFormat]::Png)
  $h = [W]::GetForegroundWindow(); $r = New-Object W+RECT
  if ([W]::DwmGetWindowAttribute($h, 9, [ref]$r, 16) -ne 0) { [W]::GetWindowRect($h, [ref]$r) | Out-Null }
  $x0 = [Math]::Max($r.L, 0); $y0 = [Math]::Max($r.T, 0); $x1 = [Math]::Min($r.R, $b.Width); $y1 = [Math]::Min($r.B, $b.Height)
  Write-Host ("[{0:d2}] {1}  front='{2}' rect={3},{4} {5}x{6}" -f $script:n, $name, (Title $h), $r.L, $r.T, ($r.R - $r.L), ($r.B - $r.T))
  if (($x1 - $x0) -gt 50 -and ($y1 - $y0) -gt 50) {
    $crop = $bmp.Clone((New-Object Drawing.Rectangle $x0, $y0, ($x1 - $x0), ($y1 - $y0)), $bmp.PixelFormat)
    $crop.Save("$base.png", [Drawing.Imaging.ImageFormat]::Png); $crop.Dispose()
  }
  $bmp.Dispose()
}

$dir = Join-Path $env:LOCALAPPDATA "My Bookshelf"
$p = Start-Process $Setup -Wait -PassThru -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/LANG=korean"
Write-Host "setup exit=$($p.ExitCode)"
# 설정 창이 사라지는 까닭을 보려고, 설치된 설정 스크립트에 기록(Transcript)을 켠다.
$ex = "$dir\windows_setup_extras.ps1"
$src = Get-Content $ex -Raw -Encoding UTF8
$src = $src -replace "(?m)^\`$ErrorActionPreference = 'Stop'", "`$ErrorActionPreference = 'Stop'`r`nStart-Transcript -Path `"`$env:TEMP\extras-transcript.txt`" -Force | Out-Null"
[IO.File]::WriteAllText($ex, $src, [Text.UTF8Encoding]::new($true))
Write-Host "transcript hook: $([bool]($src -match 'Start-Transcript'))"
Start-Process "$dir\.venv\Scripts\MyBookshelf.exe" -ArgumentList "`"$dir\core\desktop.py`"" -WorkingDirectory $dir
Start-Sleep 60
Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.ProcessName -match '^MyBookshelf' } | ForEach-Object { [W]::SetForegroundWindow($_.MainWindowHandle) | Out-Null }
Start-Sleep 2; Shot "app"
$h = [W]::GetForegroundWindow(); $r = New-Object W+RECT; [W]::GetWindowRect($h, [ref]$r) | Out-Null
[W]::Click($r.L + 228, $r.T + 388)          # «설정 창 열기»
Start-Sleep 20; Shot "menu"
# 번호 + Enter. 뒤따르는 Enter 는 «옵시디언도 설치할까요?» 의 기본값(N)으로 들어간다.
[System.Windows.Forms.SendKeys]::SendWait("$Choice{ENTER}"); Start-Sleep 1
[System.Windows.Forms.SendKeys]::SendWait("{ENTER}")
for ($i = 1; $i -le 8; $i++) { Start-Sleep 3; Shot ("quick_{0:d2}" -f $i) }
for ($i = 1; $i -le 5; $i++) { Start-Sleep 20; Shot ("after_{0:d2}" -f $i) }
if ($OpenUrl) { Start-Process $OpenUrl; Start-Sleep 25; Shot "url_1"; Start-Sleep 15; Shot "url_2" }
Get-Process | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object { Write-Host "window: $($_.ProcessName) '$($_.MainWindowTitle)'" }
Get-ChildItem "$dir\*.log", "$env:TEMP\mybookshelf-setup-extras.log" -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "--- $($_.FullName) ($($_.Length) bytes)"; Get-Content $_ -Tail 40 | ForEach-Object { Write-Host "LOG| $_" } }
if (Test-Path "$env:TEMP\extras-transcript.txt") { Get-Content "$env:TEMP\extras-transcript.txt" -Encoding UTF8 | ForEach-Object { Write-Host "TR| $_" } } else { Write-Host "TR| (no transcript)" }
Write-Host "claude on PATH: $((Get-Command claude -ErrorAction SilentlyContinue).Source)"
Get-ChildItem "$HOME\.local\bin" -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "local-bin: $($_.Name)" }
Get-Process powershell, pwsh, claude, node -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "proc: $($_.ProcessName) $($_.Id) '$($_.MainWindowTitle)'" }
