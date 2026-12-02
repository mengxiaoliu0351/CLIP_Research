param(
    [Parameter(Mandatory=$true)][string]$OutputDirectory,
    [switch]$AnnotationOnly
)
$ErrorActionPreference = 'Stop'
$InputRoot = [System.IO.Path]::GetFullPath($OutputDirectory)
$AnnotationRoot = Join-Path $InputRoot 'annotations'
$ModelRoot = Join-Path $InputRoot 'clip-vit-base-patch32-local'
New-Item -ItemType Directory -Force -Path $AnnotationRoot | Out-Null

function Save-VerifiedFile {
    param([string]$Url, [string]$Destination, [string]$ExpectedHash)
    if (Test-Path -LiteralPath $Destination) {
        if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedHash) {
            throw "An existing file has a different SHA256; choose a clean destination: $Destination"
        }
        Write-Output "Verified existing: $Destination"
        return
    }
    $TemporaryPath = $Destination + '.download'
    if (Test-Path -LiteralPath $TemporaryPath) { throw "An unfinished download exists: $TemporaryPath" }
    Invoke-WebRequest -Uri $Url -OutFile $TemporaryPath -TimeoutSec 600
    if ((Get-FileHash -LiteralPath $TemporaryPath -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedHash) {
        throw "Downloaded file SHA256 differs; retained for inspection: $TemporaryPath"
    }
    Move-Item -LiteralPath $TemporaryPath -Destination $Destination
    Write-Output "Downloaded and verified: $Destination"
}

$ExpectedAnnotation = 'db779ee2c5df40c25ff0eebeca464f6124b620cc4a9398650aea71fd1b53d4af'
$AnnotationFile = Join-Path $AnnotationRoot 'dataset_flickr30k.json'
if (Test-Path -LiteralPath $AnnotationFile) {
    if ((Get-FileHash -LiteralPath $AnnotationFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedAnnotation) {
        throw 'Existing annotation differs; choose a clean destination.'
    }
} else {
    $ArchiveFile = Join-Path $InputRoot 'caption_datasets.zip'
    if (-not (Test-Path -LiteralPath $ArchiveFile)) {
        Invoke-WebRequest -Uri 'https://cs.stanford.edu/people/karpathy/deepimagesent/caption_datasets.zip' -OutFile $ArchiveFile -TimeoutSec 120
    }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $Archive = [System.IO.Compression.ZipFile]::OpenRead($ArchiveFile)
    try {
        $Entries = @($Archive.Entries | Where-Object { $_.Name -eq 'dataset_flickr30k.json' })
        if ($Entries.Count -ne 1) { throw 'Expected exactly one Flickr30k annotation in original archive.' }
        [System.IO.Compression.ZipFileExtensions]::ExtractToFile($Entries[0], $AnnotationFile, $false)
    } finally { $Archive.Dispose() }
    if ((Get-FileHash -LiteralPath $AnnotationFile -Algorithm SHA256).Hash.ToLowerInvariant() -ne $ExpectedAnnotation) {
        throw 'Extracted annotation SHA256 differs.'
    }
}
Write-Output "Annotation verified: $AnnotationFile"
if ($AnnotationOnly) { return }

New-Item -ItemType Directory -Force -Path $ModelRoot | Out-Null
$ManifestPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'evidence/base_model_manifest.json'
$Manifest = Get-Content -LiteralPath $ManifestPath -Raw | ConvertFrom-Json
foreach ($Entry in $Manifest.files) {
    if ($Entry.file -notin @('config.json','preprocessor_config.json','tokenizer_config.json','special_tokens_map.json','tokenizer.json','vocab.json','merges.txt','pytorch_model.bin')) {
        throw 'Unexpected file in model manifest.'
    }
    Save-VerifiedFile -Url $Entry.url -Destination (Join-Path $ModelRoot $Entry.file) -ExpectedHash $Entry.sha256
}
Write-Output 'Public annotation and all eight base-model files are ready. Obtain images separately using the official Flickr30k portal and its terms.'
