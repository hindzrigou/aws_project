import json, os, uuid, time
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key
from aws_xray_sdk.core import patch_all

patch_all()
table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def _json(o):
    if isinstance(o, Decimal):
        return int(o) if o % 1 == 0 else float(o)
    raise TypeError


def resp(code, body):
    return {"statusCode": code, "headers": {"Content-Type": "application/json"},
            "body": json.dumps(body, default=_json)}


def handler(event, context):
    user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
    method = event["httpMethod"]
    todo_id = (event.get("pathParameters") or {}).get("id")
    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return resp(400, {"error": "Invalid JSON"})

    if method == "GET":
        status = (event.get("queryStringParameters") or {}).get("status")
        if status:
            r = table.query(IndexName="status-index",
                            KeyConditionExpression=Key("userId").eq(user_id) & Key("status").eq(status))
        else:
            r = table.query(KeyConditionExpression=Key("userId").eq(user_id))
        return resp(200, r["Items"])

    if method == "POST":
        title = str(body.get("title", "")).strip()
        if not title or len(title) > 200:
            return resp(400, {"error": "title required (max 200 chars)"})
        item = {"userId": user_id, "todoId": str(uuid.uuid4()), "title": title,
                "status": "open", "createdAt": int(time.time())}
        table.put_item(Item=item)
        return resp(201, item)

    if method == "PUT" and todo_id:
        status = body.get("status")
        if status not in ("open", "done"):
            return resp(400, {"error": "status must be open or done"})
        try:
            r = table.update_item(
                Key={"userId": user_id, "todoId": todo_id},
                UpdateExpression="SET #s = :s",
                ConditionExpression="attribute_exists(todoId)",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":s": status},
                ReturnValues="ALL_NEW")
        except table.meta.client.exceptions.ConditionalCheckFailedException:
            return resp(404, {"error": "not found"})
        return resp(200, r["Attributes"])

    if method == "DELETE" and todo_id:
        table.delete_item(Key={"userId": user_id, "todoId": todo_id})
        return resp(204, {})

    return resp(405, {"error": "method not allowed"})
