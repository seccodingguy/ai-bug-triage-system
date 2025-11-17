# Secrets Management Guide

## Overview

This guide explains how to properly manage sensitive data like API keys, passwords, and tokens in the Bug Triage System and Research Assistant projects.

## ⚠️ Security Best Practices

### 1. **Never Commit Secrets to Git**

Add these files to your `.gitignore`:

```gitignore
# Environment files
.env
.env.local
.env.*.local

# Configuration files with secrets
system_config.json
config.json
*_secrets.json

# Python cache
__pycache__/
*.pyc
*.pyo

# Virtual environments
venv/
.venv/
```

### 2. **Use Environment Variables**

The recommended approach is to use environment variables:

```bash
# Copy the example file
cp .env.example .env

# Edit .env with your actual credentials
nano .env  # or your preferred editor
```

### 3. **Alternative: Use system_config.json (Not Recommended for Production)**

If you must use `system_config.json`:

1. **Never commit it to version control**
2. Store it outside the project directory in production
3. Use environment-specific config files
4. Set restrictive file permissions:

```bash
chmod 600 system_config.json  # Only owner can read/write
```

## 🔐 Environment Variables Priority

The application loads secrets in this order (later overrides earlier):

1. Default values in code
2. `system_config.json` (if exists)
3. `.env` file (if exists)
4. System environment variables (highest priority)

## 📦 Production Deployment

### For Bug Triage System:

```bash
# Install production dependencies only
pip install -r requirements-prod.txt

# Set environment variables (choose one method):

# Method 1: Export directly
export JIRA_API_TOKEN="your-token"
export OLLAMA_HOST="localhost"

# Method 2: Use .env file
cp .env.example .env
# Edit .env with your values

# Method 3: Use secret management service
# AWS Secrets Manager, HashiCorp Vault, etc.
```

### For Research Assistant:

```bash
# Set API keys via environment variables
export AZURE_OPENAI_API_KEY="your-key"
export POE_API_KEY="your-poe-key"
export OLLAMA_BASE_URL="http://localhost:11434"

# Or use .env file
cp .env.example .env
# Edit .env with your values
```

## 🔍 Checking for Exposed Secrets

Before committing code, check for accidentally exposed secrets:

```bash
# Search for potential secrets in staged files
git diff --cached | grep -i "api[_-]key\|password\|secret\|token"

# Use git-secrets (install first)
git secrets --scan

# Use bandit for Python security issues
bandit -r . -ll
```

## 🛡️ Secret Management Services

For production environments, use a dedicated secret management service:

### AWS Secrets Manager

```python
import boto3
import json

def get_secret(secret_name):
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId=secret_name)
    return json.loads(response['SecretString'])

# Usage
secrets = get_secret('bug-triage/production')
jira_token = secrets['JIRA_API_TOKEN']
```

### HashiCorp Vault

```python
import hvac

client = hvac.Client(url='http://vault:8200')
client.token = os.environ['VAULT_TOKEN']

# Read secret
secret = client.secrets.kv.v2.read_secret_version(
    path='bug-triage/production'
)
jira_token = secret['data']['data']['JIRA_API_TOKEN']
```

### Azure Key Vault

```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

credential = DefaultAzureCredential()
client = SecretClient(
    vault_url="https://your-vault.vault.azure.net/",
    credential=credential
)

jira_token = client.get_secret("JIRA-API-TOKEN").value
```

## 📝 Configuration File Security

### Current Implementation Issues (Fixed)

Previously, `system_config.json` contained sensitive data:

```json
{
  "jira": {
    "api_token": "exposed-in-plain-text"  // ❌ BAD
  }
}
```

### Recommended Approach

Use environment variables in config:

```python
import os
from dataclasses import dataclass

@dataclass
class JiraConfig:
    server_url: str = os.getenv('JIRA_SERVER_URL', '')
    username: str = os.getenv('JIRA_USERNAME', '')
    api_token: str = os.getenv('JIRA_API_TOKEN', '')  # ✅ GOOD
```

## 🔄 Rotating Secrets

Regular secret rotation is essential:

1. **Generate new credentials** in the service (Jira, Azure, etc.)
2. **Update environment variables** in production
3. **Restart services** to pick up new values
4. **Revoke old credentials** after verification
5. **Update documentation** with rotation date

## 📋 Secret Inventory Checklist

Track these secrets:

### Bug Triage System
- [ ] Jira API Token
- [ ] Redis Password (if used)
- [ ] Ollama API Key (if used)

### Research Assistant
- [ ] Azure OpenAI API Key
- [ ] Poe API Key
- [ ] Azure OpenAI Endpoint URL

## 🚨 What to Do If Secrets Are Exposed

If you accidentally commit secrets to Git:

1. **Immediately revoke the exposed credentials**
2. **Generate new credentials**
3. **Remove from Git history**:

```bash
# Remove file from all history
git filter-branch --force --index-filter \
  "git rm --cached --ignore-unmatch path/to/secret/file" \
  --prune-empty --tag-name-filter cat -- --all

# Force push (coordinate with team)
git push origin --force --all
```

4. **Scan for unauthorized access**
5. **Update incident response documentation**

## 📚 Additional Resources

- [OWASP Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html)
- [GitHub Secret Scanning](https://docs.github.com/en/code-security/secret-scanning)
- [AWS Secrets Manager Best Practices](https://docs.aws.amazon.com/secretsmanager/latest/userguide/best-practices.html)
