# Serverless Receipt Automation on AWS

Upload a photo or PDF of a receipt. AWS reads the vendor, date, and total, stores them, and shows them on a dashboard. Receipts the AI is unsure about are flagged for human review.

Built as my cloud computing capstone project.

## The problem

Small businesses and nonprofits often type receipts into spreadsheets by hand. It is slow, error-prone, and stressful at tax or audit time. Example: 20 hours a month at $20/hour is about $4,800 a year in labor. (Illustrative figure. Replace with a real organization's numbers.)

## Architecture

```
Browser dashboard
   |  1. GET /upload-url  -> API Gateway -> Lambda (GetUploadUrl) -> pre-signed S3 URL
   |  2. PUT file         -> S3 bucket (uploads/)
   v
S3 event -> Lambda (ProcessReceipt) -> Textract AnalyzeExpense
                                    -> DynamoDB (Receipts)
                                    -> SNS email (needs review / large expense)
Browser dashboard
   |  GET /receipts -> API Gateway -> Lambda (GetReceipts) -> DynamoDB
```

| Service | Role |
|---|---|
| S3 | Private storage for receipt files, encrypted, versioned |
| Lambda | Serverless compute for processing and the API |
| Textract (AnalyzeExpense) | AI service that extracts vendor, date, total |
| DynamoDB | On-demand NoSQL table for extracted data |
| API Gateway (HTTP API) | Web endpoints for the dashboard |
| SNS | Email alerts |
| CloudWatch | Logs and monitoring |
| IAM | One least-privilege role per function |

## Key design decisions

- **Serverless:** no servers to patch, pay per use, scales automatically.
- **Human-in-the-loop:** results under 90% confidence, or with missing fields, are marked `NEEDS_REVIEW` and trigger an alert.
- **Pre-signed URLs:** the browser uploads directly to a private bucket. No public bucket and no AWS keys in the browser.
- **Least privilege:** each Lambda role allows only the actions it needs (see `iam/`).

## Repo layout

```
lambda/      ProcessReceipt, GetReceipts, GetUploadUrl (Python 3)
iam/         Inline policies (replace the YOUR-... placeholders)
s3/          Bucket CORS configuration
dashboard/   Static HTML/JS dashboard
```

## Setup (summary)

1. Pick one region (us-east-1) and use it for everything. Textract must be in the same region as the S3 bucket.
2. Create a private S3 bucket with an `uploads/` folder (versioning and encryption on).
3. Create DynamoDB table `Receipts` (partition key `receiptId`, String, on-demand).
4. Create SNS Standard topic `receipt-alerts` and confirm an email subscription.
5. Create the three Lambda functions, set environment variables (`TABLE_NAME`, `TOPIC_ARN`, `BUCKET_NAME`), attach the inline policies from `iam/`.
6. Add an S3 trigger on `uploads/` for `ProcessReceipt`.
7. Create an HTTP API with `GET /receipts` and `GET /upload-url`, enable CORS, and deploy.
8. Put the API address into `dashboard/index.html` and apply `s3/bucket_cors.json` to the bucket.

## Lessons learned

- A mismatched region between S3 and Lambda gives `InvalidS3ObjectException` from Textract.
- A route with no Lambda integration stops the HTTP API from deploying.
- A Lambda role has no permissions beyond logging until you add them, so access errors name the exact missing action.
- A FIFO SNS topic cannot send email. Use Standard.

## Known limitations and next steps

- Textract sometimes reads the wrong text as the vendor name. Add a cleanup step and editable fields.
- Synchronous Textract handles images and single-page PDFs. Multi-page PDFs need the asynchronous API.
- The API has no login yet. Next: Amazon Cognito authorizer.
- Next: infrastructure as code (AWS SAM) and CI/CD (GitHub Actions), CloudFront hosting.

## Cost

Serverless, pay-per-use. For a small organization this is typically a few dollars a month or less. Verify with the AWS Pricing Calculator.

## Use of AI tools

Textract is the AI service inside the product. I also used an AI assistant for coding and documentation help, and I tested and reviewed everything myself.
