# 윈도우 설치 화면을 단계별로 찍는다 (설명서 그림용, 2026-12-12).
# 깃허브 윈도우 러너에서 Setup.exe 를 사람처럼(무음 아님) 돌리며 창을 찍는다.
param([string]$Setup = "Setup.exe", [string]$Out = "shots")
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
}
"@
[W]::SetProcessDPIAware() | Out-Null
New-Item -ItemType Directory -Force $Out | Out-Null
try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch { Write-Host "resolution: $_" }
$n = 0
function Title($h) { $s = New-Object Text.StringBuilder 300; [W]::GetWindowText($h, $s, 300) | Out-Null; $s.ToString() }
function Front {
  # 설치 창(Setup.tmp 가 창 주인)과 앱 창을 앞으로
  Get-Process | Where-Object { $_.MainWindowHandle -ne 0 -and $_.ProcessName -match '^(Setup|Setup\.tmp|MyBookshelf|msedgewebview2)' } |
    ForEach-Object { [W]::SetForegroundWindow($_.MainWindowHandle) | Out-Null }
  Start-Sleep -Milliseconds 600
}
function Shot([string]$name) {
  $script:n++
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object Drawing.Bitmap $b.Width, $b.Height
  $g = [Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location, [Drawing.Point]::Empty, $b.Size); $g.Dispose()
  $base = "{0}\{1:d2}_{2}" -f $Out, $script:n, $name
  $bmp.Save("$base.full.png", [Drawing.Imaging.ImageFormat]::Png)
  $h = [W]::GetForegroundWindow(); $r = New-Object W+RECT
  if ([W]::DwmGetWindowAttribute($h, 9, [ref]$r, 16) -ne 0) { [W]::GetWindowRect($h, [ref]$r) | Out-Null }
  $w = $r.R - $r.L; $ht = $r.B - $r.T
  Write-Host ("[{0:d2}] {1}  front='{2}' rect={3},{4} {5}x{6}" -f $script:n, $name, (Title $h), $r.L, $r.T, $w, $ht)
  if ($w -gt 50 -and $ht -gt 50 -and $r.L -ge 0 -and $r.T -ge 0 -and $r.R -le $b.Width -and $r.B -le $b.Height) {
    $crop = $bmp.Clone((New-Object Drawing.Rectangle $r.L, $r.T, $w, $ht), $bmp.PixelFormat)
    $crop.Save("$base.png", [Drawing.Imaging.ImageFormat]::Png); $crop.Dispose()
  }
  $bmp.Dispose()
}
function Key([string]$k) { Front; [System.Windows.Forms.SendKeys]::SendWait($k); Start-Sleep -Milliseconds 2500 }

Write-Host "screen: $([System.Windows.Forms.Screen]::PrimaryScreen.Bounds)"
$dir = Join-Path $env:LOCALAPPDATA "My Bookshelf"
# ① 언어 고르는 창 — 어느 키가 한국어를 고르는지 모르므로 차례로 눌러 보고 찍은 뒤 닫는다.
$p = Start-Process $Setup -PassThru
Start-Sleep 8; Front
Shot "language_default"
foreach ($k in "{DOWN}", "{UP}", "{UP}", "{END}", "{HOME}") { Key $k; Shot ("language_" + $k.Trim("{}")) }
Key "{ESC}"; Start-Sleep 2
Get-Process | Where-Object { $_.ProcessName -match '^Setup' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep 3
# ② 한국어로 설치 (언어 창은 건너뛴다)
Start-Process $Setup -ArgumentList "/LANG=korean"
Start-Sleep 8; Front; Shot "page_a"
Key "{ENTER}"; Front; Shot "page_b"
Key "{ENTER}"; Front; Shot "page_c"
Key "{ENTER}"; Start-Sleep 3; Front; Shot "installing_1"
Start-Sleep 12; Front; Shot "installing_2"
# 설치가 끝날 때까지 — 바로가기가 여는 실행 파일이 생기면 끝난 것
for ($i = 0; $i -lt 150; $i++) { if (Test-Path "$dir\.venv\Scripts\MyBookshelf.exe") { break }; Start-Sleep 2 }
Write-Host "install wait: $($i*2)s  exe=$(Test-Path "$dir\.venv\Scripts\MyBookshelf.exe")"
Start-Sleep 12; Front; Shot "finished"
Key "{ENTER}"
Start-Sleep 50; Front; Shot "app_first_run_1"
Start-Sleep 25; Front; Shot "app_first_run_2"
# ③ «설정 창 열기» 를 눌러 뜨는 창 (번호 고르는 창)
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class M {
  [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, uint dx, uint dy, uint d, UIntPtr e);
  public static void Click(int x, int y) { SetCursorPos(x, y); System.Threading.Thread.Sleep(300); mouse_event(2, 0, 0, 0, UIntPtr.Zero); mouse_event(4, 0, 0, 0, UIntPtr.Zero); }
}
"@
$h = [W]::GetForegroundWindow(); $r = New-Object W+RECT; [W]::GetWindowRect($h, [ref]$r) | Out-Null
Write-Host "app window at $($r.L),$($r.T)"
[M]::Click($r.L + 228, $r.T + 388)      # «설정 창 열기» 단추 (앱 창 안 228,388)
Start-Sleep 10; Shot "ai_setup_window_1"
Start-Sleep 15; Shot "ai_setup_window_2"
Get-Process | Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object { Write-Host "window: $($_.ProcessName) '$($_.MainWindowTitle)'" }
if (Test-Path "$dir\install.log") { Get-Content "$dir\install.log" -Tail 15 }
