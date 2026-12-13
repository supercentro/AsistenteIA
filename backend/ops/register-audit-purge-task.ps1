<#
.SYNOPSIS
  Schedule the weekly audit purge in Windows Task Scheduler (change `scheduled-audit-purge`).

.DESCRIPTION
  Without -Register or -Unregister it only shows what it would install and changes nothing.
  -Register copies the runner and its configuration to the install directory and creates a task of
  the current user (interactive, not elevated) that checks daily and at sign-in; the runner purges
  when 7 days have passed since the last success. Give Compose files from a checkout that does not
  move: the task uses them as they are at each run.

.EXAMPLE
  .\register-audit-purge-task.ps1 -ProjectDirectory C:\repo -ComposeFile C:\stable\docker-compose.yml -PythonPath C:\python\python.exe
#>
[CmdletBinding()]
param(
    [string]$ProjectDirectory,
    [string[]]$ComposeFile,
    [string]$PythonPath,
    [string]$ProjectName = 'asistenteia',
    [string]$InstallDirectory = (Join-Path $env:LOCALAPPDATA 'AsistenteIA\audit-purge'),
    [string]$TaskName = 'AsistenteIA audit purge',
    [string]$At = '10:00',
    [switch]$Register,
    [switch]$Unregister
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if ($Register -and $Unregister) { throw 'Use -Register or -Unregister, not both.' }

if ($Unregister) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    Write-Output "Removed the task '$TaskName'. Files stay in $InstallDirectory."
    return
}

if (-not $ProjectDirectory -or -not $ComposeFile -or -not $PythonPath) {
    throw '-ProjectDirectory, -ComposeFile and -PythonPath are required.'
}
foreach ($path in @($ProjectDirectory) + $ComposeFile + @($PythonPath)) {
    if (-not (Test-Path -LiteralPath $path)) { throw "Not found: $path" }
}
# A virtual environment disappears or changes with its checkout; the task needs a system Python.
$pythonDirectory = Split-Path -Parent (Resolve-Path -LiteralPath $PythonPath).Path
foreach ($directory in @($pythonDirectory, (Split-Path -Parent $pythonDirectory))) {
    if ($directory -and (Test-Path -LiteralPath (Join-Path $directory 'pyvenv.cfg'))) {
        throw "-PythonPath belongs to a virtual environment; use: uv python find --system 3.12"
    }
}
if (-not (Test-Path -LiteralPath (Join-Path $ProjectDirectory 'backend\.env.migrate'))) {
    throw "backend\.env.migrate is missing under $ProjectDirectory."
}

$source = Join-Path $PSScriptRoot 'audit_purge_runner.py'
$runner = Join-Path $InstallDirectory 'audit_purge_runner.py'
$configPath = Join-Path $InstallDirectory 'config.json'
# `pythonw` shows no console window; fall back to the given interpreter.
$quiet = Join-Path (Split-Path -Parent $PythonPath) 'pythonw.exe'
$interpreter = if (Test-Path -LiteralPath $quiet) { $quiet } else { $PythonPath }
$arguments = '"{0}" --config "{1}"' -f $runner, $configPath
$config = [ordered]@{
    project_name      = $ProjectName
    project_directory = (Resolve-Path -LiteralPath $ProjectDirectory).Path
    compose_files     = @($ComposeFile | ForEach-Object { (Resolve-Path -LiteralPath $_).Path })
} | ConvertTo-Json

Write-Output "Task '$TaskName': daily at $At and at sign-in, user $env:USERNAME, not elevated."
Write-Output "Action: $interpreter $arguments"
Write-Output "Configuration ($configPath):"
Write-Output $config

if (-not $Register) {
    Write-Output 'Nothing was changed. Run again with -Register to install.'
    return
}

New-Item -ItemType Directory -Force -Path $InstallDirectory | Out-Null
Copy-Item -LiteralPath $source -Destination $runner -Force
Set-Content -LiteralPath $configPath -Value $config -Encoding utf8

$user = "$env:USERDOMAIN\$env:USERNAME"
$action = New-ScheduledTaskAction -Execute $interpreter -Argument $arguments -WorkingDirectory $InstallDirectory
$logon = New-ScheduledTaskTrigger -AtLogOn -User $user
$logon.Delay = 'PT10M' # leave Docker Desktop time to start
$triggers = @((New-ScheduledTaskTrigger -Daily -At $At), $logon)
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers `
    -Principal $principal -Settings $settings -Force | Out-Null  # -Force: register again over it
Write-Output 'Registered. Nothing has run yet.'
