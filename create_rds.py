import boto3
import os

from botocore.exceptions import ClientError

def db_parameters():
    required_parameters = ["DB_PASSWORD", "VPC_SECURITY_GROUP_ID"]

    for param in required_parameters:
        if os.getenv(param) is None:
            raise ValueError(f"{param} was not defined. Set in PowerShell with $env:{param} = 'YourParam'")

    return {
        "DBInstanceIdentifier": os.getenv("DB_INSTANCE_IDENTIFIER", "rds-sql-express-dev"),
        "AllocatedStorage": int(os.getenv("DB_STORAGE", "20")),
        "DBInstanceClass": os.getenv("DB_INSTANCE_CLASS", "db.t3.micro"),
        "Engine": os.getenv("DB_ENGINE", "sqlserver-ex"),
        "MasterUsername": os.getenv("DB_USERNAME", "admin_user"),
        "MasterUserPassword": os.getenv("DB_PASSWORD"),
        "VpcSecurityGroupIds": [os.getenv("VPC_SECURITY_GROUP_ID")],
        "PubliclyAccessible": True,
        "StorageType": "gp3"
    }

rds = boto3.client('rds', region_name=os.getenv("AWS_REGION", "us-east-1"))

try:
    params = db_parameters()

    rds.create_db_instance(**params)

    print("Request sent. Waiting for the instance to become available...")
    print("This should take a few minutes")

    waiter = rds.get_waiter('db_instance_available')
    waiter.wait(
        DBInstanceIdentifier = params["DBInstanceIdentifier"], 
        WaiterConfig = {'Delay': 30, 'MaxAttempts': 60}
    )

    response = rds.describe_db_instances(DBInstanceIdentifier = params["DBInstanceIdentifier"])
    endpoint = response['DBInstances'][0]['Endpoint']

    print("Instance is ready.")
    print(f"Endpoint: {endpoint['Address']}")
    print(f"Port: {endpoint['Port']}")

except ClientError as e:
    print("Something went wrong.")
    print(e.response["Error"]["Code"])
    print(e.response["Error"]["Message"])    
