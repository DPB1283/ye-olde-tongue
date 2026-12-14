# Ye Olde Tongue installer for Windows.
#   irm https://raw.githubusercontent.com/GITHUB_USER/ye-olde-tongue/main/install.ps1 | iex
$ErrorActionPreference = 'Stop'
$url = 'https://github.com/GITHUB_USER/ye-olde-tongue/archive/refs/heads/main.zip'

function Find-Python {
    foreach ($name in 'py', 'python', 'python3') {
        $cmd = Get-Command $name -ErrorAction SilentlyContinue
        # skip the Microsoft Store placeholder that only opens the store
        if ($cmd -and $cmd.Source -notmatch 'WindowsApps') {
            $ver = & $cmd.Source -c "import sys; print(sys.version_info >= (3, 8))" 2>$null
            if ($ver -eq 'True') { return $cmd.Source }
        }
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Host 'Python 3.8+ is needed first. Get it from https://www.python.org/downloads/' -ForegroundColor Yellow
    Write-Host '(tick "Add python.exe to PATH" in the installer), then run this command again.'
    return
}

Write-Host 'Installing Ye Olde Tongue...' -ForegroundColor DarkYellow
& $py -m pip install --upgrade --quiet --disable-pip-version-check $url
if ($LASTEXITCODE -ne 0) { Write-Host 'Install failed, see the error above.' -ForegroundColor Red; return }

# pip may put the command in a Scripts folder that is not on PATH yet: add it.
$dirs = & $py -c "import sysconfig, os; print(sysconfig.get_path('scripts')); print(sysconfig.get_path('scripts', os.name + '_user'))"
$scripts = $dirs | Where-Object { Test-Path (Join-Path $_ 'medieval.exe') } | Select-Object -First 1
if ($scripts) {
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $onPath = ($env:Path -split ';') + ($userPath -split ';') | Where-Object { $_.TrimEnd('\') -ieq $scripts.TrimEnd('\') }
    if (-not $onPath) {
        [Environment]::SetEnvironmentVariable('Path', ($userPath.TrimEnd(';') + ';' + $scripts), 'User')
        $env:Path += ";$scripts"
        Write-Host "Added $scripts to your PATH (open a new terminal if 'medieval' is not found)."
    }
}

Write-Host ''
Write-Host 'Huzzah! Ye Olde Tongue is installed.' -ForegroundColor DarkYellow
Write-Host '  medieval                 interactive mode'
Write-Host '  medieval hello friend    translate some words'
Write-Host '  medieval --update        get the newest words later'
