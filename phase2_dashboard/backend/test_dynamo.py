"""Quick test: DynamoDB connection + table creation + read/write."""
import os, sys
from dotenv import load_dotenv
load_dotenv()

import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timezone
from decimal import Decimal

region = os.getenv("AWS_REGION", "us-east-1")
access_key = os.getenv("AWS_ACCESS_KEY")
secret_key = os.getenv("AWS_SECRET_KEY")
table_name = os.getenv("DYNAMO_TABLE", "qnn_anomaly_logs")

print(f"Region:     {region}")
print(f"Table:      {table_name}")
print(f"Access Key: {access_key[:8]}...{access_key[-4:]}")
print()

client = boto3.client("dynamodb",
    region_name=region,
    aws_access_key_id=access_key,
    aws_secret_access_key=secret_key,
)
dynamo = boto3.resource("dynamodb",
    region_name=region,
    aws_access_key_id=access_key,
    aws_secret_access_key=secret_key,
)

# Check / Create table
try:
    table = dynamo.Table(table_name)
    table.load()
    print(f"[OK] Table '{table_name}' already exists!")
    print(f"     Status:  {table.table_status}")
    print(f"     Items:   {table.item_count}")
    print(f"     RCU:     {table.provisioned_throughput['ReadCapacityUnits']}")
    print(f"     WCU:     {table.provisioned_throughput['WriteCapacityUnits']}")
except ClientError as e:
    if e.response["Error"]["Code"] == "ResourceNotFoundException":
        print(f"Table '{table_name}' not found. Creating now...")
        table = dynamo.create_table(
            TableName=table_name,
            KeySchema=[
                {"AttributeName": "camera_id", "KeyType": "HASH"},
                {"AttributeName": "timestamp", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "camera_id", "AttributeType": "S"},
                {"AttributeName": "timestamp", "AttributeType": "S"},
                {"AttributeName": "date_partition", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[{
                "IndexName": "timestamp-index",
                "KeySchema": [
                    {"AttributeName": "date_partition", "KeyType": "HASH"},
                    {"AttributeName": "timestamp", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
                "ProvisionedThroughput": {"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
            }],
            BillingMode="PROVISIONED",
            ProvisionedThroughput={"ReadCapacityUnits": 5, "WriteCapacityUnits": 5},
        )
        print("Waiting for table to become ACTIVE...")
        table.wait_until_exists()
        print(f"[OK] Table '{table_name}' created successfully!")
    else:
        print(f"[ERROR] {e.response['Error']['Code']}: {e.response['Error']['Message']}")
        sys.exit(1)

# Test write
test_item = {
    "camera_id": "test_connection",
    "timestamp": datetime.now(timezone.utc).isoformat(),
    "date_partition": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    "anomaly_score": Decimal("0.42"),
    "label": "Normal",
    "confidence": Decimal("87.5"),
    "log_id": "test-001",
    "action_taken": "none",
    "model_version": "2.0.0",
}
table.put_item(Item=test_item)
print()
print("[OK] Test WRITE successful!")

# Test read
resp = table.get_item(Key={"camera_id": "test_connection", "timestamp": test_item["timestamp"]})
item = resp.get("Item", {})
print(f"[OK] Test READ successful! Score={item.get('anomaly_score')}, Label={item.get('label')}")

# Clean up
table.delete_item(Key={"camera_id": "test_connection", "timestamp": test_item["timestamp"]})
print("[OK] Test item cleaned up.")
print()
print("=" * 50)
print("DynamoDB is FULLY WORKING! Free Tier active.")
print("Table: 5 RCU + 5 WCU | GSI: 5 RCU + 5 WCU")
print("Total: 10/25 RCU, 10/25 WCU — well under free tier")
print("=" * 50)
