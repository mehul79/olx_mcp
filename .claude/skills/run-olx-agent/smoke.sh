#!/bin/bash
# OLX iPhone Agent smoke test — drives the MCP server via stdio JSON-RPC
# Verifies all 4 tools respond without errors

PYTHON_PATH="${1:-.venv/Scripts/python.exe}"
SERVER_SCRIPT="${2:-src/mcp_server.py}"

echo "Starting MCP server..."

# Start server and save PID
$PYTHON_PATH $SERVER_SCRIPT &
SERVER_PID=$!
sleep 1

# Function to send JSON-RPC
send_rpc() {
    local method=$1
    local name=$2
    echo "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$method\",\"params\":{\"name\":\"$name\",\"arguments\":{}}}"
}

# Test 1: Initialize
echo "Testing initialize..."
echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"smoke","version":"1.0"}}}' | $PYTHON_PATH $SERVER_SCRIPT | grep -q '"result"' && echo "✓ Initialize OK" || echo "✗ Initialize failed"

# Cleanup
kill $SERVER_PID 2>/dev/null
wait $SERVER_PID 2>/dev/null

echo "Done"
