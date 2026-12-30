$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$items = @(
    @('clover.pdf', 'https://arxiv.org/pdf/2410.08047v2'),
    @('logic_lm.pdf', 'https://aclanthology.org/2023.findings-emnlp.248.pdf'),
    @('logic_lm_plus.pdf', 'https://aclanthology.org/2024.nlrse-1.6.pdf'),
    @('verge.pdf', 'https://arxiv.org/pdf/2601.20055v2'),
    @('hedge.pdf', 'https://arxiv.org/pdf/2612.10817v1'),
    @('prefrag.pdf', 'https://aclanthology.org/2026.findings-acl.795.pdf'),
    @('rulearena.pdf', 'https://aclanthology.org/2025.acl-long.27.pdf')
)
foreach ($item in $items) {
    $dest = Join-Path $repoRoot ('references/' + $item[0])
    if (-not (Test-Path -LiteralPath $dest)) {
        Invoke-WebRequest -UseBasicParsing -Uri $item[1] -OutFile $dest -TimeoutSec 45
    }
    Write-Output $item[0]
}
