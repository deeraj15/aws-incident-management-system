# /// script
# requires-python = ">=3.10"
# dependencies = ["moto[dynamodb,sns]==5.2.7", "boto3==1.45.10"]
# ///
"""Optional lab. Run the UI against the Lambda handler with in-memory AWS services."""
import logging
import os
import sys
from pathlib import Path
from unittest.mock import patch
from http.server import ThreadingHTTPServer

import boto3
from moto import mock_aws
from server import Handler

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))
from cloud import handler


def run():
    # Empty the process environment and block outbound connections, including real AWS.
    fake = {"AWS_DEFAULT_REGION": "ap-south-1", "AWS_ACCESS_KEY_ID": "testing",
            "AWS_SECRET_ACCESS_KEY": "testing", "AWS_EC2_METADATA_DISABLED": "true",
            "TABLE_NAME": "LocalTickets"}
    with patch.dict(os.environ, fake, clear=True), mock_aws(), patch(
        "socket.socket.connect", side_effect=RuntimeError("Outbound network disabled")
    ):
        boto3.resource("dynamodb").create_table(
            TableName="LocalTickets",
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            BillingMode="PROVISIONED",
            ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
        )
        os.environ["TOPIC_ARN"] = boto3.client("sns").create_topic(Name="LocalAlerts")["TopicArn"]
        with ThreadingHTTPServer(("127.0.0.1", 8766), Handler) as server:
            server.process_event = lambda event: handler(event, None)
            print("Local AWS simulation at http://127.0.0.1:8766/", flush=True)
            print("Data clears on exit. Press Ctrl+C to stop.", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    run()
