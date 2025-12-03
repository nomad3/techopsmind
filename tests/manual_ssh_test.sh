#!/bin/bash
# Manual SSH Hop Test
# Run this script and enter password when prompted

echo "======================================================================"
echo "MANUAL SSH HOP TEST"
echo "======================================================================"
echo ""
echo "This script will test the SSH hop chain manually."
echo "You'll need to enter the password when prompted."
echo ""
echo "SSH Chain: Gateway → Backup → Target (ppfximondb2)"
echo ""
echo "======================================================================"

# Default values (can be overridden by env vars)
GATEWAY_HOST=${SSH_GATEWAY_HOST:-"YOUR_GATEWAY_HOST"}
GATEWAY_PORT=${SSH_GATEWAY_PORT:-2222}
GATEWAY_USER=${SSH_GATEWAY_USER:-"YOUR_GATEWAY_USER"}

echo ""
echo "[Step 1] Testing Gateway Connection"
echo "----------------------------------------------------------------------"
echo "Command: ssh -p $GATEWAY_PORT $GATEWAY_USER@$GATEWAY_HOST 'hostname'"
echo ""
echo "Please enter password when prompted..."
ssh -p $GATEWAY_PORT \
    -o KexAlgorithms=+diffie-hellman-group1-sha1 \
    -o HostKeyAlgorithms=+ssh-rsa \
    -o StrictHostKeyChecking=no \
    $GATEWAY_USER@$GATEWAY_HOST 'hostname'

if [ $? -eq 0 ]; then
    echo "✅ Gateway connection successful!"
else
    echo "❌ Gateway connection failed"
    exit 1
fi

echo ""
echo "[Step 2] Testing Gateway → Backup Hop"
echo "----------------------------------------------------------------------"
echo "Command: ssh gateway 'ssh backup hostname'"
echo ""
echo "Please enter password when prompted..."
ssh -p $GATEWAY_PORT \
    -o KexAlgorithms=+diffie-hellman-group1-sha1 \
    -o HostKeyAlgorithms=+ssh-rsa \
    -o StrictHostKeyChecking=no \
    $GATEWAY_USER@$GATEWAY_HOST \
    'ssh backup hostname'

if [ $? -eq 0 ]; then
    echo "✅ Backup hop successful!"
else
    echo "❌ Backup hop failed"
    exit 1
fi

echo ""
echo "[Step 3] Testing Full Chain: Gateway → Backup → Target"
echo "----------------------------------------------------------------------"
echo "Command: ssh gateway 'ssh backup sudo su - root -c \"ssh ppfximondb2 hostname\"'"
echo ""
echo "Please enter password when prompted..."
ssh -p $GATEWAY_PORT \
    -o KexAlgorithms=+diffie-hellman-group1-sha1 \
    -o HostKeyAlgorithms=+ssh-rsa \
    -o StrictHostKeyChecking=no \
    $GATEWAY_USER@$GATEWAY_HOST \
    'ssh backup "sudo su - root -c \"ssh ppfximondb2 hostname\""'

if [ $? -eq 0 ]; then
    echo "✅ Full chain successful!"
else
    echo "❌ Full chain failed"
    echo ""
    echo "Trying alternative command structure..."
    ssh -p $GATEWAY_PORT \
        -o KexAlgorithms=+diffie-hellman-group1-sha1 \
        -o HostKeyAlgorithms=+ssh-rsa \
        -o StrictHostKeyChecking=no \
        $GATEWAY_USER@$GATEWAY_HOST \
        "ssh backup 'sudo ssh ppfximondb2 hostname'"

    if [ $? -eq 0 ]; then
        echo "✅ Alternative chain worked!"
    fi
fi

echo ""
echo "======================================================================"
echo "TEST COMPLETE"
echo "======================================================================"
echo ""
echo "Please share the output of this script so I can:"
echo "1. Identify which step succeeds/fails"
echo "2. See the exact error messages"
echo "3. Determine the correct command structure"
echo ""
echo "======================================================================"
