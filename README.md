# NRL News Live

A Flask web app that pulls the latest NRL headlines from public RSS feeds and auto-refreshes
in the browser every couple of minutes. Packaged as a Docker image and ready to deploy to
AWS App Runner fronted by ECR.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
# open http://localhost:8080
```

Environment variables:

| Name | Default | Purpose |
|------|---------|---------|
| `PORT` | `8080` | Port Flask binds to |
| `REFRESH_INTERVAL_SECONDS` | `120` | How often the backend re-fetches the RSS feeds |

## Docker

```bash
docker build -t nrl-news .
docker run -p 8080:8080 nrl-news
```

## AWS deployment (one-time setup)

Infrastructure is defined with Terraform in `infra/` and provisions:

- **ECR repository** (`nrl-news`) for the container image
- **IAM role** allowing App Runner to pull from ECR
- **AWS App Runner service** that runs the container, exposes HTTPS, and auto-deploys
  whenever a new `:latest` tag is pushed to ECR
- **Health check** on `/healthz`

### Prerequisites

Once you share your AWS credentials I need:

1. An AWS account with permissions to create ECR, IAM, and App Runner resources.
2. A GitHub OIDC identity provider for AWS (one-time per account) so GitHub Actions can
   assume a deploy role without long-lived keys. If you'd rather use access keys, we can
   swap the workflow to use `aws-access-key-id` / `aws-secret-access-key` secrets instead.
3. An IAM role the Actions workflow can assume. Its ARN goes in the GitHub secret
   `AWS_DEPLOY_ROLE_ARN`.

### Provision the infra

```bash
cd infra
terraform init
terraform apply
```

Outputs:

- `ecr_repository_url` — push your first image here.
- `service_url` — public URL of the running app.

### First image push

App Runner will not start until at least one image exists in ECR. Push once manually, then
CI handles subsequent deploys:

```bash
aws ecr get-login-password --region ap-southeast-2 \
  | docker login --username AWS --password-stdin <ECR_REGISTRY>
docker build -t <ECR_URL>:latest .
docker push <ECR_URL>:latest
```

### Continuous deployment

`.github/workflows/deploy.yml` builds and pushes a new image to ECR on every push to
`main`. App Runner is configured with `auto_deployments_enabled = true`, so it redeploys
the service automatically when the `:latest` tag is updated.

## Project layout

```
app.py                  Flask app + background RSS refresher
templates/index.html    UI with polling JS
static/style.css        Styling
Dockerfile              Production container (gunicorn)
requirements.txt        Python deps
infra/                  Terraform (ECR + App Runner)
.github/workflows/      CI/CD to AWS
```
