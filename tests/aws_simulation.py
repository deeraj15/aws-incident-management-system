"""Run the actual handler against in-memory AWS doubles. No live AWS credentials."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import json

import boto3
from moto import mock_aws

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from cloud import handler, DynamoStore
from tickets import Conflict, change


class CloudTest(unittest.TestCase):
    @mock_aws
    def test_lambda_dynamodb_and_sns(self):
        with patch.dict(os.environ, {"AWS_DEFAULT_REGION":"ap-south-1", "TABLE_NAME":"DemoTickets",
                                     "AWS_ACCESS_KEY_ID":"testing", "AWS_SECRET_ACCESS_KEY":"testing",
                                     "AWS_EC2_METADATA_DISABLED":"true"}, clear=True):
            # Prevent any outbound connection even if the simulator stops intercepting calls.
            with patch("socket.socket.connect", side_effect=AssertionError("Network disabled")):
                db = boto3.resource("dynamodb")
                table = db.create_table(TableName="DemoTickets",
                    AttributeDefinitions=[{"AttributeName":"id","AttributeType":"S"}],
                    KeySchema=[{"AttributeName":"id","KeyType":"HASH"}],
                    BillingMode="PAY_PER_REQUEST")
                sns = boto3.client("sns")
                arn = sns.create_topic(Name="Alerts")["TopicArn"]
                os.environ["TOPIC_ARN"] = arn
                # A simulated queue captures the notification for inspection in this test only.
                queue = boto3.resource("sqs").create_queue(QueueName="TestInbox")
                sns.subscribe(TopicArn=arn, Protocol="sqs", Endpoint=queue.attributes["QueueArn"])
                event = json.loads((Path(__file__).parents[1] / "example.json").read_text(encoding="utf-8"))
                result = handler(event, None)
                self.assertEqual(result["notification"], "published")
                t = result["ticket"]
                self.assertEqual(t["priority"], "Medium")
                self.assertEqual(t, table.get_item(Key={"id":t["id"]})["Item"])
                message = json.loads(queue.receive_messages()[0].body)["Message"]
                self.assertEqual(message, result["preview"])
                self.assertNotIn(event["requester"], message)
                self.assertEqual(handler({"action":"list"}, None)["tickets"], [t])
                update = {"action":"update","id":t["id"],"status":"Resolved"}
                self.assertEqual(handler(update, None)["ticket"]["status"], "Resolved")
                with self.assertRaises(Conflict):
                    DynamoStore(table).save(change(t, "In progress"), t)
                self.assertEqual(handler({"action":"list"}, None)["tickets"][0]["status"], "Resolved")
                self.assertEqual(handler({**event,"subject":""}, None)["code"], 400)
                self.assertEqual(queue.receive_messages(), [])


if __name__ == "__main__":
    unittest.main()
