import os, json
from decimal import Decimal
import boto3

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

def to_json(o):
    if isinstance(o, Decimal):
        return float(o)
    raise TypeError

def lambda_handler(event, context):
    resp = table.scan()
    items = resp["Items"]
    while "LastEvaluatedKey" in resp:
        resp = table.scan(ExclusiveStartKey=resp["LastEvaluatedKey"])
        items.extend(resp["Items"])
    items.sort(key=lambda x: x.get("uploadedAt", ""), reverse=True)
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(items, default=to_json)}
