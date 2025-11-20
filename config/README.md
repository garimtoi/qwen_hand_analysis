# Configuration Files

This directory contains GCP, Firestore, and infrastructure configuration files.

## Files

### Firestore
- `firestore.indexes.json` - Firestore index definitions
- `firestore.rules` - Security rules for Firestore

### Infrastructure
- `nginx.conf` - Nginx reverse proxy configuration

### Security Notes

**IMPORTANT**: Never commit sensitive credentials to git!

Sensitive files (already in `.gitignore`):
- `gcp-service-account.json` - GCP service account credentials
- `credentials.json` - Any other credentials

Store these files:
1. In this `config/` folder (local development)
2. In environment variables (production)
3. In secret management service (GCP Secret Manager, AWS Secrets Manager, etc.)
