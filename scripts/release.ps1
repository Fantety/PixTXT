Param(
    [ValidateSet("test", "prod")]
    [string]$Target = "test",
    [string]$PythonExe = "",
    [string]$PythonVersion = "3.12"
)

$ErrorActionPreference = "Stop"

if ($PythonExe -ne "") {
    if (-not (Test-Path $PythonExe)) {
        throw "Python executable not found: $PythonExe"
    }
    $script:UsePyLauncher = $false
    $script:PyCommand = $PythonExe
    $script:PyBaseArgs = @()
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $script:UsePyLauncher = $true
    $script:PyCommand = "py"
    $versionArg = "-$PythonVersion"
    try {
        & py $versionArg --version *> $null
        if ($LASTEXITCODE -ne 0) {
            throw "Python $PythonVersion is not available via py launcher."
        }
        $script:PyBaseArgs = @($versionArg)
    } catch {
        throw "Python $PythonVersion is not available via py launcher. Install it or pass -PythonExe."
    }
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $script:UsePyLauncher = $false
    $script:PyCommand = "python"
    $script:PyBaseArgs = @()
} else {
    throw "No Python executable found in PATH."
}

function Invoke-Py {
    param([string[]]$PyArgs)

    if ($script:UsePyLauncher) {
        & py @($script:PyBaseArgs + $PyArgs)
    } else {
        & $script:PyCommand @($script:PyBaseArgs + $PyArgs)
    }
    if ($LASTEXITCODE -ne 0) {
        $allArgs = $script:PyBaseArgs + $PyArgs
        throw "Command failed: $script:PyCommand $($allArgs -join ' ')"
    }
}

Write-Host "Using Python command: $script:PyCommand $($script:PyBaseArgs -join ' ')"

Write-Host "[1/4] Installing release tools..."
Invoke-Py -PyArgs @("-m", "pip", "install", "--upgrade", "pip", "build", "twine")

Write-Host "[2/4] Cleaning old dist artifacts..."
if (Test-Path "dist") {
    Remove-Item "dist" -Recurse -Force
}

Write-Host "[3/4] Building package..."
Invoke-Py -PyArgs @("-m", "build")

Write-Host "[4/4] Checking artifacts with twine..."
Invoke-Py -PyArgs @("-m", "twine", "check", "dist/*")

if ($Target -eq "test") {
    Write-Host "Uploading to TestPyPI..."
    Invoke-Py -PyArgs @("-m", "twine", "upload", "--repository", "testpypi", "dist/*")
    Write-Host "Done. Install test command:"
    Write-Host "py -$PythonVersion -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple pixtxt"
} else {
    Write-Host "Uploading to PyPI..."
    Invoke-Py -PyArgs @("-m", "twine", "upload", "dist/*")
    Write-Host "Done. Install command:"
    Write-Host "py -$PythonVersion -m pip install --upgrade pixtxt"
}
