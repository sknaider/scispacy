# Security Policy

## Supported Versions

We release patches for security vulnerabilities in the following versions:

| Version | Supported          |
| ------- | ------------------ |
| 0.6.x   | :white_check_mark: |
| 0.5.x   | :white_check_mark: |
| < 0.5   | :x:                |

## Reporting a Vulnerability

The scispaCy team takes security vulnerabilities seriously. We appreciate your efforts to responsibly disclose your findings.

### How to Report

**Please do not report security vulnerabilities through public GitHub issues.**

Instead, please report them via email to:

- **Email**: ai2-info@allenai.org
- **Subject**: [SECURITY] scispaCy Security Vulnerability Report

### What to Include

Please include the following information in your report:

1. **Description**: A clear description of the vulnerability
2. **Impact**: What kind of vulnerability is it? Who is impacted?
3. **Reproduction**: Step-by-step instructions to reproduce the issue
4. **Affected Versions**: Which versions of scispaCy are affected?
5. **Proposed Fix** (optional): If you have suggestions for how to fix the issue
6. **Your Contact Info**: How we can reach you for follow-up

### Response Timeline

- **Initial Response**: Within 48 hours
- **Status Update**: Within 7 days
- **Fix Timeline**: Varies based on severity, but typically:
  - **Critical**: 1-7 days
  - **High**: 7-30 days
  - **Medium**: 30-90 days
  - **Low**: Next scheduled release

### Disclosure Policy

- We will acknowledge receipt of your vulnerability report within 48 hours
- We will provide a more detailed response within 7 days indicating the next steps
- We will keep you informed about the progress toward a fix
- We will credit you in our security advisory (unless you prefer to remain anonymous)

Once a security patch is available:
- We will release a new version with the fix
- We will publish a security advisory on GitHub
- We will update this SECURITY.md file if necessary

## Security Measures

scispaCy implements the following security measures:

### 1. Dependency Management
- Regular automated dependency updates via Dependabot
- Security scanning of dependencies
- Pinned versions in production releases

### 2. Code Security
- Automated security scanning with Bandit
- Regular security audits
- Type checking with MyPy
- Comprehensive testing with pytest

### 3. Data Handling
- **URL Validation**: All URLs are validated against an allowlist
- **Path Sanitization**: File paths are sanitized to prevent traversal attacks
- **File Size Limits**: Downloads are limited to prevent DoS attacks
- **Timeout Protection**: All network operations have timeouts
- **Secure Downloads**: HTTPS is enforced where possible

### 4. Network Security
- Request timeouts to prevent hanging connections
- Retry logic with exponential backoff
- SSL/TLS verification for HTTPS connections
- Rate limiting considerations

### 5. Input Validation
- All user inputs are validated
- Sanitization of filenames and paths
- JSON schema validation where applicable

## Known Security Considerations

### Data Privacy

scispaCy processes biomedical and scientific text, which may contain sensitive information:

- **No Data Transmission**: scispaCy does not transmit processed data to external servers
- **Local Processing**: All NLP processing happens locally
- **Model Downloads**: Models are downloaded from AWS S3 (ai2-s2-scispacy bucket)
- **Caching**: Downloaded models are cached locally in `~/.scispacy/`

### Third-Party Dependencies

scispaCy depends on several third-party packages:

- **spaCy**: Core NLP functionality
- **scikit-learn**: Machine learning algorithms
- **nmslib**: Approximate nearest neighbor search
- **scipy/numpy**: Numerical computations

We monitor these dependencies for security vulnerabilities and update regularly.

### S3 Bucket Access

- Models are hosted on public S3 buckets
- URLs are validated against an allowlist
- ETags are used to verify file integrity
- HTTPS is used for all downloads

## Security Best Practices for Users

If you're using scispaCy in a production environment:

1. **Use Virtual Environments**: Isolate scispaCy in a virtual environment
2. **Pin Versions**: Pin scispaCy and dependency versions in production
3. **Regular Updates**: Keep scispaCy and dependencies up to date
4. **Input Validation**: Validate and sanitize all inputs to scispaCy
5. **Access Control**: Restrict access to cached models and data
6. **Logging**: Enable logging to monitor for unusual activity
7. **Network Security**: Use firewalls to restrict outbound connections if needed
8. **HIPAA/PHI**: If processing PHI, ensure compliance with relevant regulations

## Security Features in Enterprise Mode

The enterprise improvements include:

### Enhanced Error Handling
- Custom exception hierarchy
- Detailed error messages with context
- Graceful degradation

### Structured Logging
- JSON logging for production environments
- Audit trails for security events
- Configurable log levels

### Security Validations
- URL allowlisting
- Path traversal prevention
- File size limits
- Timeout enforcement

### Retry Logic
- Exponential backoff
- Maximum retry limits
- Timeout protection

## Compliance

scispaCy is designed to support use in regulated environments:

- **HIPAA**: Can be used with PHI if proper safeguards are in place
- **GDPR**: No data is transmitted externally
- **SOC 2**: Suitable for use in SOC 2 compliant systems
- **ISO 27001**: Compatible with information security management systems

## Security Audit History

| Date       | Type          | Findings | Status   |
|------------|---------------|----------|----------|
| 2025-01-16 | Internal      | Multiple | Addressed|

## Contact

For security concerns, please contact:
- **Email**: ai2-info@allenai.org
- **GitHub**: https://github.com/allenai/scispacy/security

For general questions:
- **Issues**: https://github.com/allenai/scispacy/issues

## Attribution

We appreciate the security research community and will credit researchers who responsibly disclose vulnerabilities (unless they prefer to remain anonymous).

## Changes to This Policy

This security policy may be updated from time to time. Please check back regularly for updates.

**Last Updated**: 2025-01-16
