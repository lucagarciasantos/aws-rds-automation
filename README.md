# AWS RDS Automation — SQL Server Provisioning with Python

Python automation that provisions, configures and tears down a Microsoft SQL Server
database on AWS RDS, end to end.

## Context

I work in technical support for an ERP product, and part of my routine is installing and
configuring SQL Server for clients during deployment — manually, following a written
procedure, one client at a time.

This project takes that same procedure and moves it into code, on the cloud. The goal was
to learn AWS by automating something I already understand well: create the database
service, configure it, and destroy it when it is no longer needed.

## Stack

- **Python 3** — `boto3` (AWS SDK), `pyodbc` (SQL Server connection)
- **AWS RDS** — SQL Server Express (`sqlserver-ex`), `db.t3.micro`, `gp3` storage
- Configuration entirely through environment variables — no credentials in source

## How it works

The workflow is split into three independent scripts, run in sequence:

| Script | What it does |
|---|---|
| `create_rds.py` | Provisions the RDS instance, waits until it is available, and prints the connection endpoint and port |
| `configure_db.py` | Connects to the instance over ODBC and applies the initial database setup (database, schema, seed data) |
| `teardown_rds.py` | Deletes the instance and waits for the deletion to complete |

**`create_rds.py`** validates that the required environment variables are set before calling
AWS (fail fast, so the script does not break halfway through). It then calls
`create_db_instance` and uses a boto3 waiter (`db_instance_available`) to poll until the
instance is ready — RDS provisioning is asynchronous and takes several minutes. Once
available, it queries the instance and prints the endpoint and port needed to connect.

**`configure_db.py`** connects through ODBC Driver 18 and applies the initial setup:
creates the application database, creates a `Users` table, and inserts seed rows. All the
SQL is idempotent (`IF NOT EXISTS`), so the script can be re-run safely without failing or
duplicating objects.

**`teardown_rds.py`** deletes the instance and waits on `db_instance_deleted` before
reporting success — the delete API returns immediately, but the instance takes minutes to
actually disappear (and to stop billing).

All three scripts catch AWS/ODBC errors and print the error code and message, so a failure
tells you what went wrong instead of just producing a stack trace.

## Requirements

- An AWS account and an IAM user with RDS permissions (not the root account)
- AWS CLI configured (`aws configure`)
- Python 3 with `boto3` and `pyodbc` installed
- [ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)
- A VPC security group allowing inbound TCP on port 1433 **from your IP only**

```bash
pip install boto3 pyodbc
```

## Configuration

All settings come from environment variables. Required variables have no default and the
script fails immediately if they are missing.

| Variable | Required | Default | Description |
|---|---|---|---|
| `DB_PASSWORD` | yes | — | Master user password |
| `VPC_SECURITY_GROUP_ID` | yes | — | Security group applied to the instance |
| `DB_ENDPOINT` | yes (configure step) | — | Endpoint printed by `create_rds.py` |
| `DB_INSTANCE_IDENTIFIER` | yes (teardown step) | `rds-sql-express-dev` | Instance name |
| `AWS_REGION` | no | `us-east-1` | Target AWS region |
| `DB_USERNAME` | no | `admin_user` | Master username |
| `DB_INSTANCE_CLASS` | no | `db.t3.micro` | Instance class |
| `DB_ENGINE` | no | `sqlserver-ex` | RDS engine |
| `DB_STORAGE` | no | `20` | Allocated storage in GB |

## Usage

Set the variables (PowerShell):

```powershell
$env:DB_PASSWORD="YourStrongPassword"
$env:VPC_SECURITY_GROUP_ID="sg-xxxxxxxxxxxx"
$env:DB_INSTANCE_IDENTIFIER="rds-sql-express-dev"
```

Provision the instance:

```powershell
python create_rds.py
```

Copy the endpoint from the output, then configure the database:

```powershell
$env:DB_ENDPOINT="your-instance.xxxxxxxx.us-east-1.rds.amazonaws.com"
python configure_db.py
```

When you are done, destroy the instance:

```powershell
python teardown_rds.py
```

## Technical decisions

These are deliberate trade-offs for a learning environment. Each one would be handled
differently in production:

- **No credentials in source.** Passwords and identifiers are injected through environment
  variables and excluded from version control. In production these would come from AWS
  Secrets Manager instead of the shell.
- **`PubliclyAccessible: True`.** The instance is reachable from my machine for testing;
  access is restricted by a security group scoped to a single IP. In production the
  database would sit in a private subnet, reached through a bastion host or VPN.
- **`TrustServerCertificate=yes`.** This skips TLS certificate validation on the ODBC
  connection, which is acceptable in a lab but not in production — the correct approach is
  to download the AWS RDS CA bundle and validate the certificate properly.
- **`SkipFinalSnapshot: True` on teardown.** Intentional here because the data is
  disposable and a final snapshot would incur storage cost. In production, deleting a
  database is irreversible, so a final snapshot would be mandatory.
- **Idempotent SQL.** The setup script uses `IF NOT EXISTS` so re-running it is safe —
  important for any automation that may be retried after a partial failure.
- **Waiters instead of sleep.** Both provisioning and deletion are asynchronous. Using
  boto3 waiters means the script reacts to actual state changes rather than guessing how
  long to wait.
- **Cost control.** The teardown script exists so no resource is left running by accident.
  Everything stays within AWS Free Tier limits.

## What I learned

Coming from a support background, the parts that took the most work were not the Python
itself but the AWS networking around the database: understanding how VPC, subnets and
security groups decide whether the instance is reachable at all — by far the most common
reason a database is created successfully and still refuses connections. Getting the ODBC
driver working on Windows and dealing with the asynchronous nature of RDS operations were
the other two.

## Next steps

- Reproduce the same infrastructure declaratively with Terraform
- Fetch the master password from AWS Secrets Manager instead of environment variables
- Validate the TLS certificate using the AWS RDS CA bundle
- Move the instance to a private subnet
