# Serverless REST API on AWS

> AWS Certified Solutions Architect – Associate · Graduation Project (Manara)  
> **Author:** Hind Zrigou · [zrigouhind@gmail.com](mailto:zrigouhind@gmail.com)  
> **Architecture type:** Serverless · **Deployment:** AWS SAM (Infrastructure as Code)

A secure, scalable and low-cost serverless application: a **React** single-page web app served by **CloudFront**, calling a
**REST API** (API Gateway + Lambda + DynamoDB) that is protected by **Amazon Cognito** authentication and **AWS WAF**,
and traced end to end with **AWS X-Ray**. The whole stack deploys (and deletes) with one command.

## Table of contents
1. [Architecture](#1-architecture)
2. [AWS services used](#2-aws-services-used)
3. [Design decisions](#3-design-decisions)
4. [Security](#4-security)
5. [Reliability and scalability](#5-reliability-and-scalability)
6. [Cost](#6-cost)
7. [Deployment](#7-deployment)
8. [Testing](#8-testing)
9. [Well-Architected Framework mapping](#9-well-architected-framework-mapping)
10. [Repository structure](#10-repository-structure)
11. [Cleanup](#11-cleanup)
12. [Known limitations and next steps](#12-known-limitations-and-next-steps)

## 1. Architecture

![AWS serverless architecture diagram](docs/architecture.png)

| Step | Description |
|---|---|
| 1 | The user signs up / signs in on the Cognito Hosted UI and receives a JWT (ID token). |
| 2 | The browser requests the web app through CloudFront (HTTPS only). |
| 3 | CloudFront serves static files from a **private** S3 bucket using Origin Access Control (OAC). |
| 4 | Calls to `/api/*` are routed by CloudFront to API Gateway with the JWT in the `Authorization` header. |
| 5 | An AWS WAF web ACL on the API stage applies rate limiting, optional country blocking, and OWASP / SQL injection rules. |
| 6 | API Gateway validates the JWT against Cognito, applies a usage plan, and caches GET responses by Authorization header and `status` query. |
| 7 | API Gateway invokes the Lambda function (least-privilege IAM role). |
| 8 | Lambda reads and writes the user's items in DynamoDB (partition key = user id taken from the token). |
| 9 | DynamoDB Streams invokes a separate Lambda consumer for change-event processing. |
| 10 | X-Ray traces requests; API Gateway and Lambda send logs and metrics to CloudWatch. |

### API
| Method | Path | Description |
|---|---|---|
| GET | `/api/todos` | List the caller's todos (optional `?status=open\|done`, uses the GSI) |
| POST | `/api/todos` | Create a todo `{"title": "..."}` |
| PUT | `/api/todos/{id}` | Update status `{"status": "open\|done"}` |
| DELETE | `/api/todos/{id}` | Delete a todo |

All routes require a valid Cognito JWT and an API key from the usage plan.

## 2. AWS services used

| Service | Role in the solution |
|---|---|
| Amazon CloudFront + OAC | HTTPS CDN and single entry point; caches static assets; keeps S3 private |
| Amazon S3 | Hosts the static frontend (public access fully blocked) |
| Amazon API Gateway (REST) | Public API, Cognito authorizer, API keys / usage plan, per-token response cache, throttling, X-Ray, access metrics |
| Amazon Cognito User Pool | User registration and authentication, Hosted UI, JWT issuance |
| AWS Lambda | Stateless CRUD business logic (Python 3.12) |
| Amazon DynamoDB | NoSQL storage, on-demand capacity, GSI, Streams, point-in-time recovery, encryption at rest |
| AWS WAF | Rate-based rule (100 requests / 5 min / IP), optional geo blocking, AWS managed Common (OWASP) and SQLi rule sets |
| AWS X-Ray | Distributed tracing across API Gateway → Lambda → DynamoDB |
| Amazon CloudWatch | Logs, metrics and WAF metrics |
| AWS IAM | Least-privilege execution role for Lambda |
| DynamoDB Streams + Lambda | Processes table changes asynchronously; the example consumer logs event names and keys |
| AWS CloudFormation / SAM | Infrastructure as Code |

## 3. Design decisions

| Decision | Why |
|---|---|
| **Serverless** | No servers to patch, automatic scaling, pay only for what is used. |
| **DynamoDB on-demand** | Unpredictable traffic, no capacity planning. Key `userId` + `todoId` gives each user an isolated partition and single-digit-millisecond access. |
| **GSI `status-index`** | Query "open" or "done" todos efficiently without a table scan. |
| **CloudFront in front of S3 *and* API** | One domain (no CORS), TLS everywhere, edge caching for static files. |
| **OAC instead of a public bucket** | Only CloudFront can read the bucket. |
| **Regional WAF on the API stage** | Protects the API even if CloudFront is bypassed (a CloudFront-scoped web ACL would have to live in us-east-1). |
| **Cognito instead of custom auth** | Managed identity, password policy and token issuance. |
| **API Gateway caching** | GET responses are cached for 60 seconds with the `Authorization` header and `status` query in the cache key, preventing cross-user or cross-filter responses. CloudFront caching remains disabled for API responses. |
| **Usage plan** | A generated API key is required alongside Cognito authentication and is governed by per-client throttling and a monthly quota. The browser-visible key is for usage metering, not authentication. |
| **AWS SAM** | Reproducible deployments, one command to create or destroy. |

## 4. Security
- **Authentication:** Cognito JWT required on every API route.
- **Authorization:** the user id comes from the *verified token*, never from the request body, so users can only access their own items.
- **Edge / API protection:** AWS WAF with rate limiting, optional geo blocking, OWASP Common rules and SQL injection rules. WAF Bot Control is not enabled.
- **Least privilege:** the Lambda role only gets CRUD rights on one DynamoDB table (`DynamoDBCrudPolicy`).
- **Data protection:** HTTPS only, S3 public access blocked, S3 and DynamoDB encrypted at rest, DynamoDB PITR enabled.
- **Input validation:** title length and status values are validated in Lambda.
- **Throttling:** API Gateway limits of 50 req/s (burst 100) and a usage plan quota of 10,000 requests per month per API key.

## 5. Reliability and scalability
- Lambda, API Gateway, DynamoDB, S3 and CloudFront are managed, multi-AZ services with no single point of failure.
- Lambda and DynamoDB (on-demand) scale automatically with traffic.
- Throttling and WAF rate limiting protect the backend from spikes and abuse.
- DynamoDB point-in-time recovery allows restoring to any second in the last 35 days.

## 6. Cost
Everything is pay-per-use, so a demo costs close to nothing and idle cost is near zero.
Costs are driven by requests (API Gateway, Lambda, CloudFront), DynamoDB read/write units, AWS WAF rules, and the API Gateway cache cluster, which is billed hourly even when idle. Review current AWS pricing before leaving the stack deployed.
Run `./scripts/cleanup.sh` when you are done. See the [AWS Pricing Calculator](https://calculator.aws/) for an estimate of your own usage.

## 7. Deployment

### Prerequisites
- An AWS account and the [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured (`aws configure`)
- [AWS SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- Python 3.12 (for `sam build`)
- Node.js and npm (for the React frontend build)

### Deploy
```bash
git clone https://github.com/hindzrigou/aws_project.git
cd aws_project
./scripts/deploy.sh serverless-todo eu-west-1
```
To block selected countries, pass their comma-separated ISO alpha-2 codes as a third argument (for example `./scripts/deploy.sh serverless-todo eu-west-1 CN,RU`). The default is to block no countries.
The script builds the React frontend and Lambda, deploys the stack, generates `frontend/dist/config.js` with the Cognito settings and API key,
uploads the compiled frontend to S3 and invalidates the CloudFront cache. At the end it prints the site URL
(`https://dxxxxxxxx.cloudfront.net`). The first deployment takes about 10 minutes (CloudFront).

Open the URL, click **Sign in / Sign up**, create an account (email verification code), then add and complete tasks.

## 8. Testing
Automated end-to-end checks:
```bash
./scripts/smoke-test.sh serverless-todo eu-west-1
```

| Test | Expected result |
|---|---|
| Call the API without a token | `401 Unauthorized` |
| Create / list / update / delete with a valid token | `201` / `200` / `200` / `204` |
| Send 250 rapid requests from one IP | `403 Forbidden` from the WAF rate rule after the limit is reached |
| Open AWS X-Ray → Service map | API Gateway → Lambda → DynamoDB trace |
| Write a todo and inspect DynamoDB Streams / Lambda logs | Stream consumer receives the change record |

## 9. Well-Architected Framework mapping

| Pillar | How the solution addresses it |
|---|---|
| **Operational Excellence** | Infrastructure as Code, CloudWatch logs and metrics, X-Ray tracing, scripted deploy and tests |
| **Security** | Cognito, WAF, least-privilege IAM, private S3 with OAC, encryption at rest and in transit |
| **Reliability** | Managed multi-AZ services, throttling, DynamoDB point-in-time recovery |
| **Performance Efficiency** | CloudFront edge caching, DynamoDB single-digit-ms latency, automatic scaling |
| **Cost Optimization** | Pay-per-request model, no idle compute, CloudFront `PriceClass_100` |

## 10. Repository structure
```
.
├── template.yaml            # SAM / CloudFormation template (all infrastructure)
├── src/
│   ├── app.py               # Lambda CRUD handler
│   ├── stream_handler.py    # DynamoDB Streams consumer
│   └── requirements.txt
├── frontend/
│   ├── src/                 # React UI and styles
│   ├── package.json         # Frontend dependencies and build command
│   └── index.html           # Vite entry point
├── scripts/
│   ├── deploy.sh            # Build, deploy, upload frontend
│   ├── cleanup.sh           # Delete everything
│   ├── get-token.sh         # Create test user and print a JWT
│   ├── smoke-test.sh        # End-to-end tests (401 / CRUD / WAF)
│   └── make_diagram.py      # Regenerates docs/architecture.svg
├── docs/
│   ├── architecture.png
│   └── architecture.svg
├── LICENSE
└── README.md
```

## 11. Cleanup
```bash
./scripts/cleanup.sh serverless-todo eu-west-1
```
Empties the S3 bucket and deletes the CloudFormation stack, removing every resource created by this project.

## 12. Known limitations and next steps
- Custom domain with Route 53 and ACM, and a CloudFront-scoped WAF in us-east-1
- Authorization Code + PKCE flow instead of the implicit flow in the demo frontend
- WAF Bot Control (optional managed rule group with additional AWS charges)
- DynamoDB Streams consumer integration with SNS or another downstream business service
- CI/CD pipeline (GitHub Actions or CodePipeline) running `sam validate` and `cfn-lint`

## License
MIT – see [LICENSE](LICENSE).
