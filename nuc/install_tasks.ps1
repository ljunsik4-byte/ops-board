# 작업 스케줄러 등록: 본 실행 05:07·11:07·16:07·21:07, 재시도 각 :37 (KST)
# 관리자 PowerShell이면 '로그인하지 않아도 실행'(S4U)으로 등록해 재부팅 후 로그인 전에도 돎. 아니면 로그인 상태에서만.
param([string]$Base = "C:\자동화\notam")
$repo = Join-Path $Base "ops-board"
# pyw.exe(WindowsApps 바로가기)는 로그인 전 실행이 안 될 수 있어 실제 pythonw.exe 경로를 씀
$py = (& py -c "import sys;print(sys.executable)").Trim()
$pyw = Join-Path (Split-Path $py) "pythonw.exe"
$script = Join-Path $repo "nuc\run_notam.py"
$cfg = Join-Path $Base "config.ini"
$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$user = "$env:USERDOMAIN\$env:USERNAME"
$principal = if ($isAdmin) { New-ScheduledTaskPrincipal -UserId $user -LogonType S4U -RunLevel Limited } else { New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive }
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 1) -MultipleInstances IgnoreNew -RestartCount 2 -RestartInterval (New-TimeSpan -Minutes 10)
$main = "05:07","11:07","16:07","21:07" | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
$retry = "05:37","11:37","16:37","21:37" | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ }
$a1 = New-ScheduledTaskAction -Execute $pyw -Argument "`"$script`" --config `"$cfg`"" -WorkingDirectory $repo
$a2 = New-ScheduledTaskAction -Execute $pyw -Argument "`"$script`" --config `"$cfg`" --skip-if-recent 60" -WorkingDirectory $repo
Register-ScheduledTask -TaskName "NOTAM_Collect" -Action $a1 -Trigger $main -Settings $settings -Principal $principal -Force | Out-Null
Register-ScheduledTask -TaskName "NOTAM_Collect_Retry" -Action $a2 -Trigger $retry -Settings $settings -Principal $principal -Force | Out-Null
Write-Host "등록 완료 (S4U=$isAdmin)"
