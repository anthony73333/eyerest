param(
    [switch]$Console,
    [switch]$Windowed,
    [switch]$Clean,
    [switch]$OneFile,
    [string]$Name = "EyeRest"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = (Get-Location).Path
$PyProjectPath = Join-Path $ProjectRoot "pyproject.toml"
$PackagePath = Join-Path $ProjectRoot "src\eye_rest_reminder"

if (-not (Test-Path $PyProjectPath) -or -not (Test-Path $PackagePath)) {
    Write-Error "Please run this script from the project root directory, for example: D:\eyereminder"
    exit 1
}

try {
    python -m PyInstaller --version | Out-Null
}
catch {
    Write-Host "PyInstaller is not available. Please install it first:"
    Write-Host "python -m pip install pyinstaller"
    exit 1
}

if ($Clean) {
    $BuildPath = Join-Path $ProjectRoot "build"
    $DistPath = Join-Path $ProjectRoot "dist"
    $SpecPath = Join-Path $ProjectRoot "$Name.spec"

    if (Test-Path $BuildPath) {
        Remove-Item $BuildPath -Recurse -Force
    }

    if (Test-Path $DistPath) {
        Remove-Item $DistPath -Recurse -Force
    }

    if (Test-Path $SpecPath) {
        Remove-Item $SpecPath -Force
    }
}

$EntryPath = Join-Path $ProjectRoot "src\eye_rest_reminder\__main__.py"

if (-not (Test-Path $EntryPath)) {
    Write-Error "Entry file not found: $EntryPath"
    exit 1
}

$PyInstallerArgs = @(
    "--name", $Name
)

if ($OneFile) {
    Write-Host "Warning: CustomTkinter projects should use onedir first. If onefile fails, use onedir."
    $PyInstallerArgs += "--onefile"
}
else {
    $PyInstallerArgs += "--onedir"
}

if ($Console) {
    $PyInstallerArgs += "--console"
}
else {
    $PyInstallerArgs += "--windowed"
}

$PyInstallerArgs += @(
    "--collect-data", "customtkinter",
    "--collect-submodules", "customtkinter"
)

$IconPath = Join-Path $ProjectRoot "assets\eyerest.ico"
if (Test-Path $IconPath) {
    $PyInstallerArgs += @("--icon", $IconPath)
}

$PyInstallerArgs += $EntryPath

Write-Host "Building $Name..."
Write-Host "Project root: $ProjectRoot"
Write-Host "Entry: $EntryPath"
Write-Host "Mode: $(if ($OneFile) { 'onefile' } else { 'onedir' })"
Write-Host "Console: $(if ($Console) { 'yes' } else { 'no' })"

python -m PyInstaller @PyInstallerArgs

if ($LASTEXITCODE -ne 0) {
    Write-Error "PyInstaller failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

if ($OneFile) {
    $OutputPath = Join-Path $ProjectRoot "dist\$Name.exe"
}
else {
    $OutputPath = Join-Path $ProjectRoot "dist\$Name\$Name.exe"
}

Write-Host "Build completed."
Write-Host "Output: $OutputPath"

if (-not (Test-Path $OutputPath)) {
    Write-Warning "Expected output file was not found. Please check the PyInstaller logs above."
}