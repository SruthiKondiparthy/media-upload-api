import os
import json
import boto3
from botocore.exceptions import ClientError
from datetime import datetime
import uuid

s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
bucket = os.environ.get("UPLOAD_BUCKET")
table_name = os.environ.get("DDB_TABLE")
table = dynamodb.Table(table_name)

def create_upload_url(event, context):
    try:
        params = event.get("queryStringParameters", {}) or {}
        file_name = params.get("fileName")
        content_type = params.get("contentType", "application/octet-stream")

        if not file_name:
            return {
                "statusCode": 400,
                "headers": {"Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"error": "Missing fileName"})
            }

        file_key = f"uploads/{uuid.uuid4()}-{file_name}"

        # FIX: correct variable names
        upload_url = s3.generate_presigned_url(
            ClientMethod='put_object',
            Params={
                'Bucket': bucket,
                'Key': file_key,
                'ContentType': content_type
            },
            ExpiresIn=300
        )

        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET,PUT,POST"
            },
            "body": json.dumps({
                "uploadURL": upload_url,
                "fileKey": file_key
            })
        }

    except ClientError as e:
        print(e)
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }


def get_media(event, context):
    try:
        resp = table.scan()
        items = resp.get("Items", [])

        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps(items)
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

"""
def get_media(event, context):
    try:
        resp = table.scan()
        items = resp.get("Items", [])

        # Add pre-signed GET URL for each media item
        for item in items:
            key = item["s3_key"]
            presigned_url = s3.generate_presigned_url(
                ClientMethod='get_object',
                Params={'Bucket': BUCKET, 'Key': key},
                ExpiresIn=3600  # 1 hour
            )
            item["url"] = presigned_url

        return {
            "statusCode": 200,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps(items)
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Access-Control-Allow-Origin": "*"},
            "body": json.dumps({"error": str(e)})
        }

"""

def process_media(event, context):
    for record in event.get("Records", []):
        key = record["s3"]["object"]["key"]
        uploaded_at = datetime.utcnow().isoformat()
        media_id = str(uuid.uuid4())

        table.put_item(
            Item={
                "media_id": media_id,
                "uploaded_at": uploaded_at,
                "s3_key": key
            }
        )
