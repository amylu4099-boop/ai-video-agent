# ============================================================================
# push_to_github.ps1
# 把本地项目 (commit 87ec4c7) 推到一个 private GitHub 仓库
# 用法: $env:GH_TOKEN="ghp_..."; .\push_to_github.ps1 -Owner "michael" -Repo "agent-creator"
# ============================================================================
param(
    [Parameter(Mandatory=$true)][string]$Owner,
    [Parameter(Mandatory=$true)][string]$Repo
)

$ErrorActionPreference = "Stop"
$proj = "C:\Users\Michael\Desktop\AI视频生成agent\AI视频生成Agent"
Set-Location $proj

$token = $env:GH_TOKEN
if (-not $token) {
    Write-Host "ERROR: env var GH_TOKEN not set. Run: `$env:GH_TOKEN='ghp_xxxxx'; .\push_to_github.ps1 ..." -ForegroundColor Red
    exit 1
}

$api = "https://api.github.com"
$headers = @{
    "Authorization" = "token $token"
    "Accept" = "application/vnd.github+json"
    "User-Agent" = "agent-creator-script"
}

# 1. 验证 token + 取当前 user
Write-Host "step 1: 验证 GitHub token..." -ForegroundColor Cyan
$me = Invoke-RestMethod -Headers $headers -Method Get -Uri "$api/user" -ErrorAction Stop
Write-Host "  user: $($me.login) (id=$($me.id))" -ForegroundColor Green

# 2. 检查 repo 是否已存在
Write-Host "step 2: 检查 repo $Owner/$Repo ..." -ForegroundColor Cyan
try {
    $existing = Invoke-RestMethod -Headers $headers -Method Get -Uri "$api/repos/$Owner/$Repo" -ErrorAction Stop
    $vis = $existing.private ? "private" : "public"
    Write-Host "  repo EXISTS (visibility=$vis, branch=$($existing.default_branch))" -ForegroundColor Yellow
    $repoUrl = $existing.clone_url
} catch {
    Write-Host "  repo not found, creating private repo..." -ForegroundColor Yellow
    $body = @{
        name = $Repo
        private = $true
        description = "二创工 Hermes Agent - 短视频二创自动化 (12 步工作流 + 51 Skill)"
        auto_init = $false
    } | ConvertTo-Json
    $created = Invoke-RestMethod -Headers $headers -Method Post -Uri "$api/user/repos" -Body $body -ErrorAction Stop
    $repoUrl = $created.clone_url
    Write-Host "  CREATED private repo: $repoUrl" -ForegroundColor Green
}

# 3. 设 remote
Write-Host "step 3: 设置 git remote..." -ForegroundColor Cyan
$remoteExists = git remote get-url origin 2>$null
if ($remoteExists) {
    Write-Host "  remote origin already: $remoteExists" -ForegroundColor Yellow
    git remote set-url origin $repoUrl
} else {
    git remote add origin $repoUrl
    Write-Host "  added remote: $repoUrl" -ForegroundColor Green
}

# 4. 推送
Write-Host "step 4: git push -u origin master (or main)..." -ForegroundColor Cyan
$branch = (git symbolic-ref --short HEAD)
Write-Host "  current branch: $branch"
git push -u origin $branch 2>&1 | Out-String

# 5. 验证
Write-Host "step 5: 验证 remote repo 状态..." -ForegroundColor Cyan
$remote = Invoke-RestMethod -Headers $headers -Method Get -Uri "$api/repos/$Owner/$Repo" -ErrorAction Stop
$vis = $remote.private ? "private" : "PUBLIC!"
Write-Host "  visibility: $vis" -ForegroundColor $(if ($remote.private) {"Green"} else {"Red"})
Write-Host "  default_branch: $($remote.default_branch)" -ForegroundColor Green
Write-Host "  size: $($remote.size) KB" -ForegroundColor Green
Write-Host "  url: $($remote.html_url)" -ForegroundColor Green

Write-Host ""
Write-Host "DONE! 回退用: git checkout 87ec4c7" -ForegroundColor Green
