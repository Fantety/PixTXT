Param(
    [ValidateSet("test", "prod")]
    [string]$Target = "test"
)

$ErrorActionPreference = "Stop"

Write-Host "[1/4] Installing release tools..."
python -m pip install --upgrade build twine

Write-Host "[2/4] Cleaning old dist artifacts..."
if (Test-Path "dist") {
    Remove-Item "dist" -Recurse -Force
}

Write-Host "[3/4] Building package..."
python -m build

Write-Host "[4/4] Checking artifacts with twine..."
python -m twine check dist/*

if ($Target -eq "test") {
    Write-Host "Uploading to TestPyPI..."
    python -m twine upload --repository testpypi dist/*
    Write-Host "Done. Install test command:"
    Write-Host "python -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple pixtxt"
} else {
    Write-Host "Uploading to PyPI..."
    python -m twine upload dist/*
    Write-Host "Done. Install command:"
    Write-Host "python -m pip install --upgrade pixtxt"
}
