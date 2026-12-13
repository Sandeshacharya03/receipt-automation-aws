import os, urllib.parse, uuid, re
from decimal import Decimal
from datetime import datetime, timezone
import boto3

textract = boto3.client("textract")
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
sns = boto3.client("sns")
TOPIC_ARN = os.environ["TOPIC_ARN"]
MIN_CONFIDENCE = 90   # below this -> human review
BIG_EXPENSE = 1000    # alert above this amount

def clean_amount(text):
    try:
        return Decimal(re.sub(r"[^0-9.]", "", text))
    except Exception:
        return None

def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])

        resp = textract.analyze_expense(
            Document={"S3Object": {"Bucket": bucket, "Name": key}}
        )

        wanted = {"VENDOR_NAME": "vendor", "INVOICE_RECEIPT_DATE": "date", "TOTAL": "total"}
        found, confs = {}, []
        for doc in resp["ExpenseDocuments"]:
            for f in doc["SummaryFields"]:
                t = f["Type"]["Text"]
                if t in wanted and wanted[t] not in found:
                    found[wanted[t]] = f["ValueDetection"]["Text"]
                    confs.append(f["ValueDetection"]["Confidence"])

        confidence = min(confs) if confs else 0
        complete = all(k in found for k in ("vendor", "date", "total"))
        status = "PROCESSED" if (complete and confidence >= MIN_CONFIDENCE) else "NEEDS_REVIEW"

        total = clean_amount(found.get("total", ""))
        table.put_item(Item={
            "receiptId": str(uuid.uuid4()),
            "vendor": found.get("vendor", "UNKNOWN"),
            "date": found.get("date", "UNKNOWN"),
            "total": total if total is not None else Decimal("0"),
            "confidence": Decimal(str(round(confidence, 1))),
            "status": status,
            "s3Key": key,
            "uploadedAt": datetime.now(timezone.utc).isoformat(),
        })

        if status == "NEEDS_REVIEW":
            sns.publish(TopicArn=TOPIC_ARN, Subject="Receipt needs review",
                        Message=f"Low confidence or missing fields: {key}")
        elif total and total > BIG_EXPENSE:
            sns.publish(TopicArn=TOPIC_ARN, Subject="Large expense",
                        Message=f"{found.get('vendor')} ${total} ({key})")
    return {"statusCode": 200}
