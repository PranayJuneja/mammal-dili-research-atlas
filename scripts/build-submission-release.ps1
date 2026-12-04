[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$Destination,

    [switch]$IncludeConditionalResearchData,

    [string]$RightsApprovalReference = ""
)

$ErrorActionPreference = "Stop"

$scriptDirectory = Split-Path -Parent $MyInvocation.MyCommand.Path
$repositoryRoot = (Resolve-Path (Join-Path $scriptDirectory "..")).Path
$localReleaseRoot = [System.IO.Path]::GetFullPath((Join-Path $repositoryRoot ".codex-local"))
$destinationPath = [System.IO.Path]::GetFullPath($Destination)
$releaseRootBoundary = $localReleaseRoot.TrimEnd(
    [System.IO.Path]::DirectorySeparatorChar,
    [System.IO.Path]::AltDirectorySeparatorChar
) + [System.IO.Path]::DirectorySeparatorChar

if (-not $destinationPath.StartsWith($releaseRootBoundary, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Destination must be inside $localReleaseRoot"
}
if ((Test-Path -LiteralPath $destinationPath) -or (Test-Path -LiteralPath "$destinationPath.zip")) {
    throw "Destination already exists: $destinationPath"
}
if ($IncludeConditionalResearchData -and [string]::IsNullOrWhiteSpace($RightsApprovalReference)) {
    throw "Conditional research data require -RightsApprovalReference. See manuscript/FIELD_LEVEL_REDISTRIBUTION.md."
}

New-Item -ItemType Directory -Path $destinationPath | Out-Null

function Copy-ReleaseFile {
    param([Parameter(Mandatory = $true)][string]$RelativePath)

    $sourcePath = Join-Path $repositoryRoot $RelativePath
    if (-not (Test-Path -LiteralPath $sourcePath -PathType Leaf)) {
        throw "Required release file is missing: $RelativePath"
    }
    $targetPath = Join-Path $destinationPath $RelativePath
    $targetDirectory = Split-Path -Parent $targetPath
    New-Item -ItemType Directory -Path $targetDirectory -Force | Out-Null
    Copy-Item -LiteralPath $sourcePath -Destination $targetPath
}

$fileLists = @("audit/release/source-files.txt")
if ($IncludeConditionalResearchData) {
    $fileLists += "audit/release/conditional-files.txt"
}
foreach ($list in $fileLists) {
    foreach ($entry in Get-Content -LiteralPath (Join-Path $repositoryRoot $list)) {
        if ($entry -notmatch '^[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*$' -or
            ($entry -split "/") -contains "..") {
            throw "Invalid release path in ${list}: $entry"
        }
        Copy-ReleaseFile $entry
    }
}

# Describe just the downloads actually present in this distribution. The report
# manifest separately identifies the full historical set of report companions.
$downloadsFile = Join-Path $destinationPath "public/results/download_manifest.json"
$downloads = Get-Content -Raw -LiteralPath $downloadsFile | ConvertFrom-Json
if (-not $IncludeConditionalResearchData) {
    $downloads.files.PSObject.Properties.Remove("important_false_negatives.csv")
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($downloadsFile, ($downloads | ConvertTo-Json -Depth 5), $utf8)
}
foreach ($entry in $downloads.files.PSObject.Properties) {
    $download = Join-Path (Split-Path -Parent $downloadsFile) $entry.Name
    if ((Get-FileHash -Algorithm SHA256 -LiteralPath $download).Hash -ne $entry.Value) {
        throw "Download hash mismatch: $($entry.Name)"
    }
}

$gitCommit = (& git -C $repositoryRoot rev-parse HEAD).Trim()
$gitBranch = (& git -C $repositoryRoot branch --show-current).Trim()
$gitDirty = [bool]((& git -C $repositoryRoot status --porcelain).Count)
$releaseMetadata = [ordered]@{
    schema_version = 1
    built_at_utc = [DateTime]::UtcNow.ToString("o")
    repository = "https://github.com/PranayJuneja/mammal-dili-research-atlas"
    git_commit = $gitCommit
    git_branch = $gitBranch
    git_worktree_dirty = $gitDirty
    conditional_research_data_included = [bool]$IncludeConditionalResearchData
    rights_approval_reference = $RightsApprovalReference
    deposit_ready = $false
    deposit_hold_reasons = @(
        "Exact signed IEC amendment wording is not available in the repository.",
        "Qualified independent molecular curation is incomplete (0/982 authenticated decisions).",
        "Biostatistician-approved dependence-aware sensitivity is not available.",
        "Field-level redistribution approval is not recorded.",
        "The final submission release still requires a tag, independent archive replay and DOI deposit."
    )
    funding = "No external grant funding; Pranay Juneja personally funded computational resources and other direct research costs; no external funder had a role in design, processing, analysis, interpretation, manuscript preparation, or the decision to submit."
    competing_interests = "The authors declare no financial or non-financial competing interests."
}
$metadataPath = Join-Path $destinationPath "RELEASE_METADATA.json"
$releaseMetadata | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $metadataPath -Encoding UTF8

$secretPatterns = @(
    "gho_[A-Za-z0-9_]+",
    "github_pat_[A-Za-z0-9_]+",
    "hf_[A-Za-z0-9]{20,}",
    "sk-[A-Za-z0-9]{20,}",
    "-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"
)
$textExtensions = @(".cff", ".csv", ".json", ".md", ".mjs", ".ps1", ".py", ".tex", ".toml", ".ts", ".tsx", ".txt", ".yaml", ".yml")
$textFiles = Get-ChildItem -LiteralPath $destinationPath -Recurse -File |
    Where-Object { $_.Extension -in $textExtensions }

foreach ($pattern in $secretPatterns) {
    $match = $textFiles | Select-String -Pattern $pattern
    if ($match) {
        throw "Potential secret matched release scan pattern '$pattern'."
    }
}

# Scan every staged file, including bytecode and other binary formats. Construct
# the needles at runtime so this scanner does not flag its own source text.
$separator = [System.IO.Path]::DirectorySeparatorChar
$absolutePathNeedles = @(
    ("C:" + $separator + "Users" + $separator),
    ("D:" + $separator + "Antigravity Projects")
)
$allStagedFiles = Get-ChildItem -LiteralPath $destinationPath -Recurse -File
foreach ($file in $allStagedFiles) {
    $bytes = [System.IO.File]::ReadAllBytes($file.FullName)
    $singleByteText = [System.Text.Encoding]::GetEncoding(28591).GetString($bytes)
    $utf16Text = [System.Text.Encoding]::Unicode.GetString($bytes)
    foreach ($needle in $absolutePathNeedles) {
        if (
            $singleByteText.IndexOf($needle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -or
            $utf16Text.IndexOf($needle, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
        ) {
            throw "Machine-specific absolute path found in release staging file: $($file.FullName)"
        }
    }
}

$hashLines = Get-ChildItem -LiteralPath $destinationPath -Recurse -File |
    Where-Object { $_.Name -ne "SHA256SUMS.txt" } |
    Sort-Object FullName |
    ForEach-Object {
        $relativeFile = $_.FullName.Substring($destinationPath.Length + 1).Replace("\", "/")
        $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $_.FullName).Hash.ToLowerInvariant()
        "$hash  $relativeFile"
    }
$hashPath = Join-Path $destinationPath "SHA256SUMS.txt"
$hashLines | Set-Content -LiteralPath $hashPath -Encoding ASCII

$archivePath = "$destinationPath.zip"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[IO.Compression.ZipFile]::CreateFromDirectory($destinationPath, $archivePath)

[pscustomobject]@{
    staging_directory = $destinationPath
    archive = $archivePath
    file_count = (Get-ChildItem -LiteralPath $destinationPath -Recurse -File).Count
    archive_sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $archivePath).Hash.ToLowerInvariant()
    conditional_research_data_included = [bool]$IncludeConditionalResearchData
    deposit_ready = $false
} | ConvertTo-Json -Depth 3
