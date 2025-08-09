---
url: "https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock"
title: "Claude Code on Amazon Bedrock - Anthropic"
---

[Anthropic home page![light logo](https://mintlify.s3.us-west-1.amazonaws.com/anthropic/logo/light.svg)![dark logo](https://mintlify.s3.us-west-1.amazonaws.com/anthropic/logo/dark.svg)](https://docs.anthropic.com/)

English

Search...

Ctrl K

Search...

Navigation

Deployment

Claude Code on Amazon Bedrock

[Welcome](https://docs.anthropic.com/en/home) [Developer Platform](https://docs.anthropic.com/en/docs/intro) [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) [Model Context Protocol (MCP)](https://docs.anthropic.com/en/docs/mcp) [API Reference](https://docs.anthropic.com/en/api/messages) [Resources](https://docs.anthropic.com/en/resources/overview) [Release Notes](https://docs.anthropic.com/en/release-notes/overview)

## [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#prerequisites)  Prerequisites

Before configuring Claude Code with Bedrock, ensure you have:

- An AWS account with Bedrock access enabled
- Access to desired Claude models (e.g., Claude Sonnet 4) in Bedrock
- AWS CLI installed and configured (optional - only needed if you don’t have another mechanism for getting credentials)
- Appropriate IAM permissions

## [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#setup)  Setup

### [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#1-enable-model-access)  1\. Enable model access

First, ensure you have access to the required Claude models in your AWS account:

1. Navigate to the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/)
2. Go to **Model access** in the left navigation
3. Request access to desired Claude models (e.g., Claude Sonnet 4)
4. Wait for approval (usually instant for most regions)

### [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#2-configure-aws-credentials)  2\. Configure AWS credentials

Claude Code uses the default AWS SDK credential chain. Set up your credentials using one of these methods:

**Option A: AWS CLI configuration**

Copy

```bash
aws configure

```

**Option B: Environment variables (access key)**

Copy

```bash
export AWS_ACCESS_KEY_ID=your-access-key-id
export AWS_SECRET_ACCESS_KEY=your-secret-access-key
export AWS_SESSION_TOKEN=your-session-token

```

**Option C: Environment variables (SSO profile)**

Copy

```bash
aws sso login --profile=<your-profile-name>

export AWS_PROFILE=your-profile-name

```

**Option D: Bedrock API keys**

Copy

```bash
export AWS_BEARER_TOKEN_BEDROCK=your-bedrock-api-key

```

Bedrock API keys provide a simpler authentication method without needing full AWS credentials. [Learn more about Bedrock API keys](https://aws.amazon.com/blogs/machine-learning/accelerate-ai-development-with-amazon-bedrock-api-keys/).

#### [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#advanced-credential-configuration)  Advanced credential configuration

Claude Code supports two configuration settings for dynamic AWS credential management:

##### `awsAuthRefresh`

This setting specifies a command for foreground authentication operations where output is visible to the user. It is typically used for SSO browser flows.

Example:

Copy

```json
{
  "awsAuthRefresh": "aws sso login --profile myprofile"
}

```

##### `awsCredentialExport`

This setting specifies a command that outputs AWS credentials in JSON format to stdout. The output is not displayed to the user, but is used by Claude Code for subsequent Bedrock requests.

Required output format is JSON with the following properties:

Copy

```json
{
  "Credentials": {
    "AccessKeyId": "value",
    "SecretAccessKey": "value",
    "SessionToken": "value"
  }
}

```

Example:

Copy

```json
{
  "awsCredentialExport": "aws sts get-session-token --profile myprofile --output json"
}

```

These settings can be used to call scripts that invoke alternative identity systems.

### [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#3-configure-claude-code)  3\. Configure Claude Code

Set the following environment variables to enable Bedrock:

Copy

```bash
# Enable Bedrock integration
export CLAUDE_CODE_USE_BEDROCK=1
export AWS_REGION=us-east-1  # or your preferred region

# Optional: Override the region for the small/fast model (Haiku)
export ANTHROPIC_SMALL_FAST_MODEL_AWS_REGION=us-west-2

```

When enabling Bedrock for Claude Code, keep the following in mind:

- `AWS_REGION` is a required environment variable. Claude Code does not read from the `.aws` config file for this setting.
- When using Bedrock, the `/login` and `/logout` commands are disabled since authentication is handled through AWS credentials.
- You can use settings files for environment variables like `AWS_PROFILE` that you don’t want to leak to other processes. See [Settings](https://docs.anthropic.com/en/docs/claude-code/settings) for more information.

### [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#4-model-configuration)  4\. Model configuration

Claude Code uses these default models for Bedrock:

| Model type | Default value |
| --- | --- |
| Primary model | `us.anthropic.claude-3-7-sonnet-20250219-v1:0` |
| Small/fast model | `us.anthropic.claude-3-5-haiku-20241022-v1:0` |

To customize models, use one of these methods:

Copy

```bash
# Using inference profile ID
export ANTHROPIC_MODEL='us.anthropic.claude-opus-4-20250514-v1:0'
export ANTHROPIC_SMALL_FAST_MODEL='us.anthropic.claude-3-5-haiku-20241022-v1:0'

# Using application inference profile ARN
export ANTHROPIC_MODEL='arn:aws:bedrock:us-east-2:your-account-id:application-inference-profile/your-model-id'

# Optional: Disable prompt caching if needed
export DISABLE_PROMPT_CACHING=1

```

[Prompt caching](https://docs.anthropic.com/en/docs/build-with-claude/prompt-caching) may not be available in all regions

## [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#iam-configuration)  IAM configuration

Create an IAM policy with the required permissions for Claude Code:

Copy

```json
{
  "Version": "2012-10-17",
  "Statement": [\
    {\
      "Effect": "Allow",\
      "Action": [\
        "bedrock:InvokeModel",\
        "bedrock:InvokeModelWithResponseStream",\
        "bedrock:ListInferenceProfiles"\
      ],\
      "Resource": [\
        "arn:aws:bedrock:*:*:inference-profile/*",\
        "arn:aws:bedrock:*:*:application-inference-profile/*"\
      ]\
    }\
  ]
}

```

For more restrictive permissions, you can limit the Resource to specific inference profile ARNs.

For details, see [Bedrock IAM documentation](https://docs.aws.amazon.com/bedrock/latest/userguide/security-iam.html).

We recommend creating a dedicated AWS account for Claude Code to simplify cost tracking and access control.

## [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#troubleshooting)  Troubleshooting

If you encounter region issues:

- Check model availability: `aws bedrock list-inference-profiles --region your-region`
- Switch to a supported region: `export AWS_REGION=us-east-1`
- Consider using inference profiles for cross-region access

If you receive an error “on-demand throughput isn’t supported”:

- Specify the model as an [inference profile](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html) ID

## [​](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock\#additional-resources)  Additional resources

- [Bedrock documentation](https://docs.aws.amazon.com/bedrock/)
- [Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)
- [Bedrock inference profiles](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html)
- [Claude Code on Amazon Bedrock: Quick Setup Guide](https://community.aws/content/2tXkZKrZzlrlu0KfH8gST5Dkppq/claude-code-on-amazon-bedrock-quick-setup-guide)

Was this page helpful?

YesNo

[Overview](https://docs.anthropic.com/en/docs/claude-code/third-party-integrations) [Google Vertex AI](https://docs.anthropic.com/en/docs/claude-code/google-vertex-ai)

On this page

- [Prerequisites](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#prerequisites)
- [Setup](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#setup)
- [1\. Enable model access](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#1-enable-model-access)
- [2\. Configure AWS credentials](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#2-configure-aws-credentials)
- [Advanced credential configuration](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#advanced-credential-configuration)
- [3\. Configure Claude Code](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#3-configure-claude-code)
- [4\. Model configuration](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#4-model-configuration)
- [IAM configuration](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#iam-configuration)
- [Troubleshooting](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#troubleshooting)
- [Additional resources](https://docs.anthropic.com/en/docs/claude-code/amazon-bedrock#additional-resources)