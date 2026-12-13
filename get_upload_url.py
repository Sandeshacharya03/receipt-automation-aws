import os, json, uuid
import boto3

s3 = boto3.client("s3")
BUCKET = os.environ["BUCKET_NAME"]
ALLOWED = ("jpg", "jpeg", "png", "pdf")

def lambda_handler(event, context):
    qs = event.get("queryStringParameters") or {}
    ext = qs.get("ext", "jpg").lower()
    if ext not in ALLOWED:
        return {"statusCode": 400, "body": json.dumps({"error": "unsupported file type"})}
    key = f"uploads/{uuid.uuid4()}.{ext}"
    url = s3.generate_presigned_url(
        "put_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=300)
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
            "body": json.dumps({"url": url, "key": key})}
