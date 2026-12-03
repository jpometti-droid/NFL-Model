# Optional AWS hosting

This deploys the static dashboard only. The model notebook remains in GitHub and Jupyter; weekly CSV imports remain in the user's browser session. The workflow uploads only `index.html`, not notebooks, CSV exports, source data, or documentation.

## Architecture

`GitHub main branch` → GitHub Actions OIDC → narrowly scoped IAM role → private S3 bucket → CloudFront with Origin Access Control → HTTPS dashboard.

The S3 bucket blocks public access. CloudFront is the only principal allowed to read objects from it. GitHub Actions receives temporary credentials through OIDC; no AWS access keys are stored in GitHub or this repository.

## Prerequisites

- Sign in to the intended AWS lab account and open AWS CloudShell, or use an AWS CLI session already authenticated to that account.
- The lab account must allow CloudFormation, S3, CloudFront, IAM role creation, and IAM OIDC federation. Some classroom lab policies restrict one or more of these services.
- GitHub repository administration access to add repository variables.
- Choose an AWS region permitted by the lab. CloudFront is global; the S3 bucket is created in the selected region.

Before creating anything, verify the active account:

```bash
aws sts get-caller-identity
```

Confirm the returned account is the intended lab account. An account number by itself does not grant API access or prove which account the CLI is authenticated to.

## 1. Create the private S3 + CloudFront site

From the repository root, run:

```bash
aws cloudformation deploy \
  --template-file infra/aws/static-site.yml \
  --stack-name nfl-model-dashboard \
  --region <YOUR_AWS_REGION>
```

Read the stack outputs:

```bash
aws cloudformation describe-stacks \
  --stack-name nfl-model-dashboard \
  --region <YOUR_AWS_REGION> \
  --query "Stacks[0].Outputs" \
  --output table
```

Save the values for `SiteBucketName`, `DistributionId`, and `CloudFrontDomainName`. CloudFront distribution creation can take several minutes. The dashboard will not appear until the first deployment uploads `index.html`.

## 2. Configure GitHub's OIDC provider in AWS

In the AWS console, open **IAM → Identity providers**. Check whether an OpenID Connect provider already exists for:

- Provider URL: `https://token.actions.githubusercontent.com`
- Audience: `sts.amazonaws.com`

Create it only if it does not already exist. Copy its provider ARN. Reusing an existing provider avoids an IAM duplicate-provider error.

## 3. Create the restricted GitHub deployment role

From the repository root, substitute the OIDC provider ARN and the S3 / CloudFront outputs saved above:

```bash
aws cloudformation deploy \
  --template-file infra/aws/github-actions-role.yml \
  --stack-name nfl-model-github-deploy \
  --region <YOUR_AWS_REGION> \
  --capabilities CAPABILITY_NAMED_IAM \
  --parameter-overrides \
    GitHubOIDCProviderArn=<OIDC_PROVIDER_ARN> \
    GitHubRepository=jpometti-droid/NFL-Model \
    BranchName=main \
    BucketName=<SITE_BUCKET_NAME> \
    DistributionId=<CLOUDFRONT_DISTRIBUTION_ID>
```

Retrieve the deployment role ARN:

```bash
aws cloudformation describe-stacks \
  --stack-name nfl-model-github-deploy \
  --region <YOUR_AWS_REGION> \
  --query "Stacks[0].Outputs[?OutputKey=='GitHubDeployRoleArn'].OutputValue | [0]" \
  --output text
```

The role trust is restricted to this repository's `main` branch. Its permissions allow listing the one site bucket, uploading only `index.html`, and invalidating only the configured CloudFront distribution.

## 4. Add GitHub repository variables

In **GitHub → NFL-Model → Settings → Secrets and variables → Actions → Variables**, add:

| Variable | Value |
|---|---|
| `AWS_DEPLOY_ENABLED` | `true` |
| `AWS_ROLE_ARN` | Output `GitHubDeployRoleArn` |
| `AWS_REGION` | The region used for the S3 bucket |
| `AWS_S3_BUCKET` | Output `SiteBucketName` |
| `AWS_CLOUDFRONT_DISTRIBUTION_ID` | Output `DistributionId` |

No long-lived AWS credentials or access keys are needed. The role ARN and region are configuration values, not credentials.

## 5. Deploy

After the variables are configured, push an update to `index.html` on `main`, or manually run **Deploy dashboard to AWS** from the GitHub Actions tab. The workflow uploads the dashboard and requests a CloudFront cache invalidation.

The public site URL is:

`https://<CloudFrontDomainName>/`

## Notes

- The workflow is opt-in and remains skipped until `AWS_DEPLOY_ENABLED=true`.
- GitHub Pages remains available as a separate hosting option.
- The S3 bucket stays private; do not enable S3 static website hosting or public bucket access.
- AWS resources can incur charges. Review the lab's allowed services, budget, and teardown rules first.
- To remove the AWS site, delete the GitHub Actions variables, empty the site bucket, then delete the `nfl-model-github-deploy` and `nfl-model-dashboard` CloudFormation stacks. For example, run `aws s3 rm s3://<SITE_BUCKET_NAME> --recursive` before deleting the site stack. Delete the deployment-role stack before the site stack.
