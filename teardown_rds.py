import boto3
import os
from botocore.exceptions import ClientError

def teardown_parameters():
    required_parameters = ["DB_INSTANCE_IDENTIFIER"]

    for param in required_parameters:
        if os.getenv(param) is None:
            raise ValueError(f"{param} was not defined. Set in PowerShell with $env:{param}='YourParam'")

    return {
        "DBInstanceIdentifier": os.getenv("DB_INSTANCE_IDENTIFIER"),
        "SkipFinalSnapshot": True,
        "DeleteAutomatedBackups": True
    }

rds = boto3.client('rds', region_name=os.getenv("AWS_REGION", "us-east-1"))

try:
    params = teardown_parameters()

    print(f"Sending delete request for instance '{params['DBInstanceIdentifier']}'...")
    
    rds.delete_db_instance(**params)
    
    print("Delete request sent. Waiting for the instance to be completely deleted...")
    print("This should take a few minutes")
    
    waiter = rds.get_waiter('db_instance_deleted')
    waiter.wait(
        DBInstanceIdentifier=params["DBInstanceIdentifier"],
        WaiterConfig={'Delay': 30, 'MaxAttempts': 60}
    )
    
    print("Instance deleted successfully.")
    
except ClientError as e:
    print("Something went wrong.")
    print(e.response["Error"]["Code"])
    print(e.response["Error"]["Message"])