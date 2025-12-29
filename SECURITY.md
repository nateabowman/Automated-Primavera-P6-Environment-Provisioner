# Security Documentation

This document outlines the security measures implemented in the Primavera P6 Environment Provisioner and best practices for secure deployment.

## Security Features Implemented

### 1. Authentication & Authorization
- **Password Hashing**: All passwords are hashed using Werkzeug's password hashing (PBKDF2)
- **JWT Tokens**: Secure token-based authentication with configurable expiration
- **User Management**: Database-backed user authentication (no hardcoded credentials)
- **Rate Limiting**: Login endpoint limited to 5 attempts per minute

### 2. Input Validation & Sanitization
- **Input Length Limits**: All user inputs have maximum length restrictions
- **Format Validation**: Environment names, hostnames, and other fields validated with regex
- **SQL Injection Prevention**: Using SQLAlchemy ORM with parameterized queries
- **Command Injection Prevention**: All subprocess calls use `shell=False` and proper argument escaping
- **Path Traversal Prevention**: File paths validated to prevent directory traversal attacks

### 3. API Security
- **CORS Configuration**: Restricted to specific origins (configurable)
- **Rate Limiting**: API endpoints have rate limits to prevent abuse
- **Error Handling**: Generic error messages to prevent information leakage
- **HTTPS Enforcement**: Recommended for production (configure in reverse proxy)

### 4. Credential Management
- **No Hardcoded Passwords**: All credentials stored in configuration file
- **Secure File Permissions**: Inventory files created with restricted permissions (0600)
- **Temporary File Cleanup**: Inventory files deleted after use
- **Secret Generation**: Automatic secret generation with warnings in development

### 5. Subprocess Security
- **No Shell Execution**: All subprocess calls use `shell=False`
- **Argument Escaping**: Using `shlex.quote()` for safe argument handling
- **Path Validation**: All file paths validated before use
- **Timeout Protection**: All subprocess calls have timeouts

### 6. Error Handling
- **Generic Error Messages**: Internal errors don't expose system details
- **Structured Logging**: Security events logged appropriately
- **No Stack Traces**: Stack traces not exposed to clients

## Security Configuration

### Required Production Settings

1. **Strong Secrets**: Set in `config/config.yaml`:
   ```yaml
   dashboard:
     secret_key: "<strong-random-secret-64-chars>"
     jwt_secret: "<strong-random-secret-64-chars>"
     default_admin_password: "<strong-password>"
   ```

2. **CORS Origins**: Restrict to your frontend domain:
   ```yaml
   dashboard:
     cors_origins:
       - "https://your-domain.com"
   ```

3. **Environment Variable**: Set production mode:
   ```bash
   export FLASK_ENV=production
   ```

4. **HTTPS**: Use reverse proxy (nginx/Apache) with SSL certificates

5. **Database**: Use PostgreSQL/MySQL with strong passwords, not SQLite

## Security Best Practices

### Deployment
1. **Change Default Passwords**: Immediately change default admin password
2. **Use Environment Variables**: For sensitive config, use environment variables
3. **Regular Updates**: Keep all dependencies updated
4. **Backup Encryption**: Encrypt database backups
5. **Network Security**: Restrict network access to API server
6. **Log Monitoring**: Monitor logs for suspicious activity

### Code Security
1. **Dependency Scanning**: Regularly scan dependencies for vulnerabilities
2. **Code Review**: Review all code changes for security issues
3. **Penetration Testing**: Regular security audits
4. **Access Control**: Implement role-based access control if needed

### Infrastructure Security
1. **VM Security**: Use strong passwords for Windows VMs
2. **Network Isolation**: Isolate provisioned VMs appropriately
3. **Firewall Rules**: Configure proper firewall rules
4. **SSH/WinRM**: Use key-based authentication where possible
5. **Certificate Management**: Use proper SSL certificates

## Known Security Considerations

### Current Limitations
1. **Password Storage**: Passwords in config file (consider using secrets management)
2. **Inventory Files**: Temporary files with passwords (cleaned up after use)
3. **No 2FA**: Single-factor authentication only
4. **No Audit Logging**: Consider adding detailed audit logs

### Recommendations for Production
1. **Secrets Management**: Use HashiCorp Vault, AWS Secrets Manager, or similar
2. **Ansible Vault**: Encrypt sensitive Ansible variables
3. **Network Policies**: Implement network segmentation
4. **Monitoring**: Set up security monitoring and alerting
5. **Backup Security**: Encrypt backups and store securely

## Reporting Security Issues

If you discover a security vulnerability, please:
1. **Do NOT** create a public GitHub issue
2. Email security concerns to the maintainers
3. Provide detailed information about the vulnerability
4. Allow time for the issue to be addressed before disclosure

## Security Checklist

Before deploying to production:
- [ ] Changed default admin password
- [ ] Set strong SECRET_KEY and JWT_SECRET
- [ ] Configured CORS origins
- [ ] Set FLASK_ENV=production
- [ ] Enabled HTTPS
- [ ] Configured database with strong password
- [ ] Restricted network access
- [ ] Set up log monitoring
- [ ] Configured firewall rules
- [ ] Reviewed and updated all dependencies
- [ ] Tested backup and recovery procedures

