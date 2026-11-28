import re
from pathlib import Path

import pymysql


DATABASE_NAME_PATTERN = re.compile(r"^[A-Za-z0-9_]+$")


def _connection_options(config):
    return {
        "host": config["DB_HOST"],
        "port": config["DB_PORT"],
        "user": config["DB_USER"],
        "password": config["DB_PASSWORD"],
        "charset": "utf8mb4",
        "autocommit": True,
    }


def _schema_statements(schema_text):
    statements = []
    for raw_statement in schema_text.split(";"):
        statement = raw_statement.strip()
        if not statement:
            continue
        if statement.upper().startswith("CREATE DATABASE IF NOT EXISTS"):
            continue
        if statement.upper().startswith("USE "):
            continue
        statements.append(statement)
    return statements


def initialize_database(config):
    database_name = config["DB_NAME"]
    if not DATABASE_NAME_PATTERN.fullmatch(database_name):
        raise ValueError("DB_NAME may contain only letters, numbers, and underscores.")

    server_options = _connection_options(config)
    server_connection = pymysql.connect(**server_options)
    try:
        with server_connection.cursor() as cursor:
            cursor.execute(
                f"""
                CREATE DATABASE IF NOT EXISTS `{database_name}`
                CHARACTER SET utf8mb4
                COLLATE utf8mb4_0900_ai_ci
                """
            )
    finally:
        server_connection.close()

    schema_path = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"
    schema_text = schema_path.read_text(encoding="utf-8")
    statements = _schema_statements(schema_text)

    database_options = {
        **server_options,
        "database": database_name,
    }
    database_connection = pymysql.connect(**database_options)
    try:
        with database_connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)

            cursor.execute("SHOW COLUMNS FROM sys_user WHERE Field = 'avatar_filename'")
            if cursor.fetchone() is None:
                cursor.execute(
                    "ALTER TABLE sys_user "
                    "ADD COLUMN avatar_filename VARCHAR(255) NULL AFTER phone"
                )
    finally:
        database_connection.close()
