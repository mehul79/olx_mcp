# OLX iPhone Agent smoke test — drives the MCP server via stdio JSON-RPC
# Verifies all 4 tools respond without errors

param(
    [string]$pythonPath = ".venv\Scripts\python.exe",
    [string]$serverScript = "src/mcp_server.py"
)

$ErrorActionPreference = "Stop"

Write-Host "Starting MCP server..." -ForegroundColor Cyan

# Start MCP server as subprocess
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $pythonPath
$psi.Arguments = $serverScript
$psi.UseShellExecute = $false
$psi.RedirectStandardInput = $true
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true

$proc = [System.Diagnostics.Process]::Start($psi)

# Helper to send JSON-RPC and read response
function Send-RPC {
    param(
        [System.Diagnostics.Process]$Process,
        [object]$Message,
        [string]$TestName
    )

    $jsonLine = ($Message | ConvertTo-Json -Compress) + "`n"
    $Process.StandardInput.Write($jsonLine)
    $Process.StandardInput.Flush()

    $response = $Process.StandardOutput.ReadLine()
    $data = $response | ConvertFrom-Json

    if ($data.error) {
        Write-Host "✗ $TestName failed: $($data.error.message)" -ForegroundColor Red
        return $false
    } else {
        Write-Host "✓ $TestName OK" -ForegroundColor Green
        return $true
    }
}

Start-Sleep -Milliseconds 500  # Let server start

$tests = @(
    @{
        name = "Initialize"
        msg = @{
            jsonrpc = "2.0"
            id = 1
            method = "initialize"
            params = @{
                protocolVersion = "2024-11-05"
                capabilities = @{}
                clientInfo = @{ name = "smoke"; version = "1.0" }
            }
        }
    },
    @{
        name = "List tools"
        msg = @{
            jsonrpc = "2.0"
            id = 2
            method = "tools/list"
            params = @{}
        }
    },
    @{
        name = "get_locations tool"
        msg = @{
            jsonrpc = "2.0"
            id = 3
            method = "tools/call"
            params = @{
                name = "get_locations"
                arguments = @{}
            }
        }
    },
    @{
        name = "get_market_price tool"
        msg = @{
            jsonrpc = "2.0"
            id = 4
            method = "tools/call"
            params = @{
                name = "get_market_price"
                arguments = @{ model = "iPhone 13" }
            }
        }
    }
)

$passed = 0
foreach ($test in $tests) {
    if (Send-RPC -Process $proc -Message $test.msg -TestName $test.name) {
        $passed++
    }
}

Write-Host ""
Write-Host "Results: $passed/$($tests.Count) tests passed" -ForegroundColor Cyan

# Cleanup
Write-Host "Stopping MCP server..." -ForegroundColor Cyan
$proc.StandardInput.Close()
if (!$proc.WaitForExit(5000)) {
    $proc.Kill()
}

if ($passed -eq $tests.Count) {
    Write-Host "✓ All smoke tests passed" -ForegroundColor Green
    exit 0
} else {
    Write-Host "✗ Some tests failed" -ForegroundColor Red
    exit 1
}
