#!/usr/bin/env python3
"""
Create Redshift Schema
This script creates the dimensional model tables in Redshift
"""

import psycopg2
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_schema():
    """Create Redshift schema from SQL file"""

    print("=" * 60)
    print("Creating Redshift Schema")
    print("=" * 60)

    # Get connection parameters
    host = os.getenv('REDSHIFT_HOST')
    port = int(os.getenv('REDSHIFT_PORT', 5439))
    database = os.getenv('REDSHIFT_DATABASE')
    user = os.getenv('REDSHIFT_USER')
    password = os.getenv('REDSHIFT_PASSWORD')

    print(f"\n📍 Connecting to: {host}")
    print(f"📊 Database: {database}")
    print(f"👤 User: {user}\n")

    try:
        # Connect to Redshift
        print("⏳ Connecting to Redshift...")
        conn = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password,
            connect_timeout=30
        )
        print("✅ Connected successfully!\n")

        # Read SQL file
        sql_file = 'sql/ddl_schema_redshift.sql'
        print(f"📄 Reading SQL file: {sql_file}")

        with open(sql_file, 'r') as f:
            schema_sql = f.read()

        print(f"✅ SQL file loaded ({len(schema_sql)} characters)\n")

        # Execute SQL
        print("⏳ Creating tables...")
        cursor = conn.cursor()

        # Split by semicolons and execute each statement
        statements = [s.strip() for s in schema_sql.split(';') if s.strip()]

        for i, statement in enumerate(statements, 1):
            if statement:
                try:
                    print(f"   Executing statement {i}/{len(statements)}...")
                    cursor.execute(statement)
                    conn.commit()
                except Exception as e:
                    print(f"   ⚠️  Warning on statement {i}: {e}")
                    conn.rollback()
                    # Continue with next statement

        print("\n✅ Schema creation completed!\n")

        # Verify tables were created
        print("🔍 Verifying tables...")
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)

        tables = cursor.fetchall()
        print(f"\n📊 Tables created ({len(tables)} total):")
        for table in tables:
            print(f"   ✅ {table[0]}")

        # Close connection
        cursor.close()
        conn.close()

        print("\n" + "=" * 60)
        print("✅ Schema creation successful!")
        print("=" * 60)

    except psycopg2.OperationalError as e:
        print(f"\n❌ Connection failed!")
        print(f"Error: {e}")
        print("\n💡 Troubleshooting:")
        print("   1. Check that your IP is whitelisted in Redshift security group")
        print("   2. Verify Redshift cluster is 'Available' status")
        print("   3. Check .env file has correct credentials")
        print("   4. Ensure cluster is publicly accessible")
        return False

    except FileNotFoundError:
        print(f"\n❌ SQL file not found: {sql_file}")
        print("   Make sure you're running this from the project root directory")
        return False

    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True

if __name__ == "__main__":
    success = create_schema()
    exit(0 if success else 1)
