---
name: aws-skills
description: "AWS development with CDK, serverless patterns, IAM, and infrastructure as code. Use when working with AWS services, Lambda, DynamoDB, S3, CloudFormation, or CDK."
metadata:
  source: "agents:shared"
  runtime: "antigravity"
---

# AWS Skills

## Purpose
Guide AWS development using best practices for CDK, serverless, IAM, and common AWS patterns.

## Core Areas

### CDK (Cloud Development Kit)
- Prefer CDK v2 (aws-cdk-lib)
- Use L2/L3 constructs over L1 (Cfn*) when available
- Stack organization: separate stateful (DB, S3) from stateless (Lambda, API GW)
- Use `cdk diff` before `cdk deploy`

### Serverless Patterns
- Lambda: single responsibility, <15s timeout for API, cold start optimization
- API Gateway: REST vs HTTP API (prefer HTTP API for cost)
- DynamoDB: single-table design, GSI for access patterns
- SQS/SNS: decouple services, use DLQ for failed messages
- Step Functions: orchestrate complex workflows

### IAM Best Practices
- Least privilege: grant only what's needed
- Use managed policies where possible
- Never use wildcards (*) in production IAM policies
- Use IAM roles (not keys) for service-to-service auth

### Common Patterns
- Event-driven: S3 → Lambda → DynamoDB
- API: API GW → Lambda → DynamoDB
- Async processing: API GW → SQS → Lambda
- File processing: S3 → EventBridge → Step Functions → Lambda

## Guidelines
- Always use environment variables for configuration
- Enable X-Ray tracing for observability
- Use Powertools for Lambda (logging, tracing, metrics)
- Tag all resources for cost allocation
