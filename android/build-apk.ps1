param(
    [string]$Sdk = $env:ANDROID_HOME,
    [string]$RaylibArchive = $env:POTION_RAYLIB_ARCHIVE
)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
if (-not $Sdk) { $Sdk = $env:ANDROID_SDK_ROOT }
if (-not $Sdk) {
    $localSdk = Join-Path $PSScriptRoot 'sdk-path.txt'
    if (Test-Path -LiteralPath $localSdk) { $Sdk = (Get-Content -LiteralPath $localSdk -Raw).Trim() }
}
if (-not $Sdk) { $Sdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk' }
if (-not $RaylibArchive) {
    $localRaylib = Join-Path $Sdk 'potion-raylib-5.5.tar.gz'
    if (Test-Path -LiteralPath $localRaylib) { $RaylibArchive = $localRaylib }
}
$sdkTools = Join-Path $Sdk 'build-tools\35.0.0'
$ndk = Join-Path $Sdk 'ndk\28.2.13676358'
$toolchain = Join-Path $ndk 'build\cmake\android.toolchain.cmake'
$androidJar = Join-Path $Sdk 'platforms\android-35\android.jar'
$aapt2 = Join-Path $sdkTools 'aapt2.exe'
$zipalign = Join-Path $sdkTools 'zipalign.exe'
$signer = Join-Path $sdkTools 'apksigner.bat'
$d8 = Join-Path $sdkTools 'd8.bat'
foreach ($path in $toolchain, $androidJar, $aapt2, $zipalign, $signer, $d8) {
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        throw "Missing Android tool: $path. Set ANDROID_HOME and install platforms;android-35, build-tools;35.0.0 and ndk;28.2.13676358."
    }
}

if (-not $env:JAVA_HOME) {
    $jdkRoot = Join-Path $env:ProgramFiles 'Java'
    $jdk = Get-ChildItem -LiteralPath $jdkRoot -Directory -Filter 'jdk-*' -ErrorAction SilentlyContinue |
        Sort-Object { [version]($_.Name -replace '^jdk-', '') } -Descending | Select-Object -First 1
    if ($jdk) { $env:JAVA_HOME = $jdk.FullName }
}
if (-not $env:JAVA_HOME) { throw 'Set JAVA_HOME to your JDK directory (JDK 17 or newer).' }
$keytool = Join-Path $env:JAVA_HOME 'bin\keytool.exe'
$javac = Join-Path $env:JAVA_HOME 'bin\javac.exe'
if (-not (Test-Path -LiteralPath $keytool)) { throw "JDK keytool missing: $keytool" }

$ninja = (Get-Command ninja.exe -ErrorAction SilentlyContinue).Source
if (-not $ninja) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
    if (Test-Path -LiteralPath $vswhere) {
        $ninja = & $vswhere -latest -products '*' -find '**\CMake\Ninja\ninja.exe' | Select-Object -First 1
    }
}
if (-not $ninja) { throw 'Install Ninja or add the C++ CMake tools component to Visual Studio Build Tools.' }

function Invoke-BuildTool([string]$program, [string[]]$parameters) {
    & $program @parameters
    if ($LASTEXITCODE -ne 0) { throw "$program exited with code $LASTEXITCODE" }
}

$build = Join-Path $project 'build-android'
$null = New-Item -ItemType Directory -Path $build -Force
$classes = Join-Path $build 'classes'
$dex = Join-Path $build 'dex'
$null = New-Item -ItemType Directory -Path $classes, $dex -Force
Invoke-BuildTool $javac @('--release', '8', '-classpath', $androidJar, '-d', $classes,
    (Join-Path $PSScriptRoot 'GameActivity.java'))
Invoke-BuildTool $d8 @('--release', '--min-api', '23', '--lib', $androidJar, '--output', $dex,
    (Join-Path $classes 'io/github/supportol/potiongame/GameActivity.class'))
$abis = @('arm64-v8a', 'x86_64')
foreach ($abi in $abis) {
    $native = Join-Path $build $abi
    $argsForCMake = @('-S', $project, '-B', $native, '-G', 'Ninja',
        "-DCMAKE_MAKE_PROGRAM=$ninja",
        "-DCMAKE_TOOLCHAIN_FILE=$toolchain", "-DANDROID_ABI=$abi", '-DANDROID_PLATFORM=android-23',
        '-DANDROID_STL=c++_static', '-DCMAKE_BUILD_TYPE=Release')
    if ($RaylibArchive) { $argsForCMake += "-DPOTION_RAYLIB_ARCHIVE=$($RaylibArchive.Replace('\', '/'))" }
    Invoke-BuildTool cmake $argsForCMake
    Invoke-BuildTool cmake @('--build', $native, '--target', 'SpellcraftDiner')
}

$drawable = Join-Path $build 'res\drawable'
$null = New-Item -ItemType Directory -Path $drawable -Force
$icon = Join-Path $drawable 'potion_icon.png'
Copy-Item -LiteralPath (Join-Path $project 'assets/items/potions/fire.png') -Destination $icon -Force
Invoke-BuildTool $aapt2 @('compile', '-o', $build, $icon)
$unsigned = Join-Path $build 'unsigned.apk'
$aligned = Join-Path $build 'aligned.apk'
$signed = Join-Path $build 'signed.apk'
Invoke-BuildTool $aapt2 @('link', '-o', $unsigned, '-I', $androidJar,
    '--manifest', (Join-Path $PSScriptRoot 'AndroidManifest.xml'),
    (Join-Path $build 'drawable_potion_icon.png.flat'))

Add-Type -AssemblyName System.IO.Compression.FileSystem
Add-Type -AssemblyName System.IO.Compression
$archive = [IO.Compression.ZipFile]::Open($unsigned, [IO.Compression.ZipArchiveMode]::Update)
try {
    $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
        $archive, (Join-Path $dex 'classes.dex'), 'classes.dex')
    $assetList = Get-Content -LiteralPath (Join-Path $build 'arm64-v8a/android-assets.txt') -Raw -Encoding UTF8
    foreach ($asset in $assetList.Split(';')) {
        if (-not $asset) { continue }
        $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $archive, (Join-Path $project "assets/$asset"), "assets/$asset")
    }
    foreach ($abi in $abis) {
        $null = [IO.Compression.ZipFileExtensions]::CreateEntryFromFile(
            $archive, (Join-Path $build "$abi/libSpellcraftDiner.so"), "lib/$abi/libSpellcraftDiner.so")
    }
} finally {
    $archive.Dispose()
}
Invoke-BuildTool $zipalign @('-f', '4', $unsigned, $aligned)

# The development key is local to this Windows user and is never packaged.
$keyFolder = Join-Path $env:LOCALAPPDATA 'PotionGame\AndroidSigning'
$key = Join-Path $keyFolder 'debug.keystore'
if (-not (Test-Path -LiteralPath $key)) {
    $null = New-Item -ItemType Directory -Path $keyFolder -Force
    Invoke-BuildTool $keytool @('-genkeypair', '-keystore', $key, '-storepass', 'android',
        '-keypass', 'android', '-alias', 'androiddebugkey', '-dname', 'CN=Android Debug,O=Android,C=US',
        '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000')
}
Invoke-BuildTool $signer @('sign', '--ks', $key, '--ks-key-alias', 'androiddebugkey',
    '--ks-pass', 'pass:android', '--key-pass', 'pass:android', '--out', $signed, $aligned)
Invoke-BuildTool $signer @('verify', '--verbose', $signed)
Copy-Item -LiteralPath $signed -Destination (Join-Path $project 'SpellcraftDiner.apk') -Force
Write-Host 'Android build complete: SpellcraftDiner.apk'
