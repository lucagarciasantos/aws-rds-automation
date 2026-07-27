import os
import pyodbc

def db_connection_params():
    required_parameters = ["DB_ENDPOINT", "DB_PASSWORD"]

    for param in required_parameters:
        if os.getenv(param) is None:
            raise ValueError(f"{param} was not defined. Set in PowerShell with $env:{param}='YourParam'")

    return {
        "Server": os.getenv("DB_ENDPOINT"),
        "Database": "master",
        "Username": os.getenv("DB_USERNAME", "admin_user"),
        "Password": os.getenv("DB_PASSWORD"),
        "Driver": "{ODBC Driver 18 for SQL Server}"
    }

try:
    params = db_connection_params()

    conn_str = (
        f"DRIVER={params['Driver']};"
        f"SERVER={params['Server']},1433;"
        f"DATABASE={params['Database']};"
        f"UID={params['Username']};"
        f"PWD={params['Password']};"
        "TrustServerCertificate=yes;"
    )

    print("Connecting to the database...")
    
    conn = pyodbc.connect(conn_str, autocommit=True)
    cursor = conn.cursor()
    
    print("Connection successful. Creating new database...")

    db_name = "AppDatabase"

    cursor.execute(f"IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = '{db_name}') CREATE DATABASE {db_name}")
    cursor.execute(f"USE {db_name}")

    print("Creating 'Users' table...")

    cursor.execute("""
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='Users' and xtype='U')
        CREATE TABLE Users (
            UserID INT IDENTITY(1,1) PRIMARY KEY,
            Username VARCHAR(100) NOT NULL,
            CreatedAt DATETIME DEFAULT GETDATE()
        )
    """)

    print("Inserting test data...")

    cursor.execute("INSERT INTO Users (Username) VALUES ('AdminUser')")
    cursor.execute("INSERT INTO Users (Username) VALUES ('TestUser')")

    print("Database configured and data inserted successfully.")

except pyodbc.Error as e:
    print("Something went wrong.")
    print(e)
    
finally:
    if 'conn' in locals():
        conn.close()