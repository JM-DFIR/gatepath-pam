#!/bin/bash

echo "🔐 Initializing Vault..."

# Wait for Vault to be ready
sleep 5

# Check if already initialized
if docker exec gatepath-pasgp-vault-1 vault status 2>&1 | grep -q "Sealed.*false"; then
    echo "✅ Vault already initialized and unsealed"
    exit 0
fi

# Initialize Vault (only if not initialized)
INIT_OUTPUT=$(docker exec gatepath-pasgp-vault-1 vault operator init -key-shares=1 -key-threshold=1 -format=json 2>/dev/null)

if [ $? -eq 0 ]; then
    UNSEAL_KEY=$(echo $INIT_OUTPUT | jq -r '.unseal_keys_b64[0]')
    ROOT_TOKEN=$(echo $INIT_OUTPUT | jq -r '.root_token')
    
    echo "✅ Vault initialized"
    echo "Unseal Key: $UNSEAL_KEY"
    echo "Root Token: $ROOT_TOKEN"
    
    # Save to .env
    echo "" >> .env
    echo "# Vault Credentials (Auto-generated)" >> .env
    echo "VAULT_UNSEAL_KEY=$UNSEAL_KEY" >> .env
    echo "VAULT_TOKEN=$ROOT_TOKEN" >> .env
    
    # Unseal Vault
    docker exec gatepath-pasgp-vault-1 vault operator unseal $UNSEAL_KEY
    echo "✅ Vault unsealed"
    
    # Enable KV v2 engine
    docker exec -e VAULT_TOKEN=$ROOT_TOKEN gatepath-pasgp-vault-1 \
        vault secrets enable -path=gatepath kv-v2
    echo "✅ KV v2 engine enabled at gatepath/"
    
    echo ""
    echo "🎉 Vault is ready!"
else
    echo "ℹ️  Vault may already be initialized. Attempting unseal..."
    
    # Try to unseal with existing key from .env
    if [ -f .env ]; then
        UNSEAL_KEY=$(grep VAULT_UNSEAL_KEY .env | cut -d '=' -f2)
        if [ ! -z "$UNSEAL_KEY" ]; then
            docker exec gatepath-pasgp-vault-1 vault operator unseal $UNSEAL_KEY
            echo "✅ Vault unsealed with existing key"
        fi
    fi
fi