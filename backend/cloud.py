"""Optional AWS entry point for direct, authenticated Lambda invocations."""
import os
import boto3
from botocore.exceptions import ClientError
from tickets import Conflict, respond


class DynamoStore:
    def __init__(self, table):
        self.table = table

    def get(self, key):
        return self.table.get_item(Key={"id": key}, ConsistentRead=True).get("Item")

    def all(self):
        page = self.table.scan(ConsistentRead=True)
        yield from page["Items"]
        while "LastEvaluatedKey" in page:
            page = self.table.scan(ExclusiveStartKey=page["LastEvaluatedKey"], ConsistentRead=True)
            yield from page["Items"]

    def save(self, ticket, old=None):
        condition = {"ConditionExpression": "attribute_not_exists(id)"}
        if old:
            condition = {"ConditionExpression": "#history = :previous",
                         "ExpressionAttributeNames": {"#history": "history"},
                         "ExpressionAttributeValues": {":previous": old["history"]}}
        try:
            self.table.put_item(Item=ticket, **condition)
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise Conflict from exc
            raise


def handler(event, context):
    store = DynamoStore(boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"]))

    def publish(message):
        boto3.client("sns").publish(TopicArn=os.environ["TOPIC_ARN"],
                                    Subject="New IT incident", Message=message)

    return respond(event, store, publish)
