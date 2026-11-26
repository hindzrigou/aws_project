import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    for record in event.get("Records", []):
        keys = record.get("dynamodb", {}).get("Keys", {})
        logger.info(
            "DynamoDB stream event=%s keys=%s",
            record.get("eventName"),
            keys,
        )
