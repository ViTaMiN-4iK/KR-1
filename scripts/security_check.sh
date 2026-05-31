#!/bin/bash
# Security analysis script for UEBA system

echo "=== UEBA Security Analysis ==="
echo ""

# Run Bandit SAST
echo "Running Bandit (SAST)..."
bandit -r src/ -f json -o security/bandit_report.json || true
bandit -r src/ -f screen || true
echo ""

# Run Safety check
echo "Running Safety (dependency check)..."
safety check --json --output security/safety_report.json || true
safety check || true
echo ""

# Run pip-audit
echo "Running pip-audit..."
pip-audit --format=json --output security/pip_audit.json || true
pip-audit || true
echo ""

echo "=== Security Analysis Complete ==="
echo "Reports saved to security/ directory"
