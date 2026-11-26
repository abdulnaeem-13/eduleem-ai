param([switch]$Evidence,[string]$Cluster='eduleem')
$ErrorActionPreference='Stop'
function Check { if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE)" } }
foreach ($tool in 'docker','kubectl','kind') { Get-Command $tool -ErrorAction Stop | Out-Null }
Push-Location (Join-Path $PSScriptRoot '..')
try {
    if (-not $Evidence) {
        docker compose build
        Check
        $clusters = kind get clusters
        Check
        if ($clusters -notcontains $Cluster) { kind create cluster --name $Cluster; Check }
        kind load docker-image eduleem-frontend:local eduleem-api:local eduleem-ai:local --name $Cluster
        Check
        $ctx = "kind-$Cluster"
        kubectl --context $ctx create namespace eduleem --dry-run=client -o yaml | kubectl --context $ctx apply -f -
        Check
        $existing = kubectl --context $ctx -n eduleem get secret local-secrets --ignore-not-found -o name
        Check
        if (-not $existing) {
            $token=[Guid]::NewGuid().ToString('N')+[Guid]::NewGuid().ToString('N')
            @{apiVersion='v1';kind='Secret';metadata=@{name='local-secrets';namespace='eduleem'};stringData=@{AI_INTERNAL_TOKEN=$token}} |
                ConvertTo-Json -Depth 5 -Compress | kubectl --context $ctx apply -f -
            Check
        }
        kubectl --context $ctx apply -k infra/k8s/base
        Check
        foreach ($component in 'frontend','api','ai') { kubectl --context $ctx -n eduleem rollout status "deployment/$component" --timeout=180s; Check }
        Write-Host "Run in a second terminal: kubectl --context $ctx -n eduleem port-forward svc/frontend 8080:8080"
        Write-Host 'Then open http://127.0.0.1:8080 and run python tests/smoke.py http://127.0.0.1:8080'
        return
    }
    $ctx = "kind-$Cluster"
    Write-Host 'Baseline: one AI replica'
    kubectl --context $ctx -n eduleem scale deployment/ai --replicas=1
    Check
    kubectl --context $ctx -n eduleem rollout status deployment/ai --timeout=120s
    Check
    kubectl --context $ctx -n eduleem get pods -l app=ai
    Check
    Write-Host 'Scale: three AI replicas'
    kubectl --context $ctx -n eduleem scale deployment/ai --replicas=3
    Check
    kubectl --context $ctx -n eduleem rollout status deployment/ai --timeout=120s
    Check
    kubectl --context $ctx -n eduleem get pods -l app=ai
    Check
    python tests/smoke.py http://127.0.0.1:8080
    Check
    $pod = kubectl --context $ctx -n eduleem get pods -l app=ai -o 'jsonpath={.items[0].metadata.name}'
    Check
    Write-Host "Delete $pod and wait for a replacement"
    kubectl --context $ctx -n eduleem delete pod $pod --wait=true
    Check
    kubectl --context $ctx -n eduleem rollout status deployment/ai --timeout=120s
    Check
    kubectl --context $ctx -n eduleem get pods -l app=ai
    Check
    python tests/smoke.py http://127.0.0.1:8080
    Check
} finally { Pop-Location }

