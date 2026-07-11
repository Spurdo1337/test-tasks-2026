from __future__ import annotations

import os

import pendulum
from airflow.decorators import dag, task
from snowflake.snowpark import Session

from snowflake_sql import BOOTSTRAP_STATEMENTS, BRONZE_LOAD_PROC, GOLD_PROC, SILVER_PROC

# Fully-qualified name of the policy created inside BOOTSTRAP_STATEMENTS,
# needed before that list runs - see _detach_row_access_policy_everywhere.
ROW_ACCESS_POLICY_FQN = "AIRLINE_DWH.SECURITY.RAP_FACT_FLIGHTS_COUNTRY"


def _env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or value == "":
        raise ValueError(f"Environment variable {name} is required")
    return value


def get_session(schema: str = "BRONZE") -> Session:
    """Create a Snowpark session from environment variables."""
    config = {
        "account": _env("SNOWFLAKE_ACCOUNT"),
        "user": _env("SNOWFLAKE_USER"),
        "password": _env("SNOWFLAKE_PASSWORD"),
        "role": _env("SNOWFLAKE_ROLE", "ACCOUNTADMIN"),
        "warehouse": _env("SNOWFLAKE_WAREHOUSE"),
        "database": _env("SNOWFLAKE_DATABASE"),
        "schema": schema,
        "client_session_keep_alive": True,
    }
    return Session.builder.configs(config).create()


def _detach_row_access_policy_everywhere(session: Session, policy_fqn: str) -> None:
    """
    Detach `policy_fqn` from every table/view that currently has it
    attached, wherever in the account that is. Looks up all current
    attachments via INFORMATION_SCHEMA.POLICY_REFERENCES and issues an
    ALTER TABLE/VIEW ... DROP ALL ROW ACCESS POLICIES for each one. This
    lets BOOTSTRAP_STATEMENTS freely CREATE OR REPLACE the policy
    afterwards, regardless of what it's currently attached to.
    """
    try:
        refs = session.sql(
            "SELECT REF_DATABASE_NAME, REF_SCHEMA_NAME, REF_ENTITY_NAME, REF_ENTITY_DOMAIN "
            "FROM TABLE(AIRLINE_DWH.INFORMATION_SCHEMA.POLICY_REFERENCES("
            f"POLICY_NAME => '{policy_fqn}'))"
        ).collect()
    except Exception:
        return

    for row in refs:
        ref_db = row["REF_DATABASE_NAME"]
        ref_schema = row["REF_SCHEMA_NAME"]
        ref_entity = row["REF_ENTITY_NAME"]
        ref_domain = (row["REF_ENTITY_DOMAIN"] or "").upper()
        object_kind = "VIEW" if "VIEW" in ref_domain else "TABLE"
        fq_entity = f"{ref_db}.{ref_schema}.{ref_entity}"
        session.sql(
            f"ALTER {object_kind} IF EXISTS {fq_entity} DROP ALL ROW ACCESS POLICIES"
        ).collect()


@dag(
    dag_id="snowflake_bootstrap",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    tags=["snowflake", "bootstrap"],
    doc_md="Creates all Snowflake objects used by the demo.",
)
def snowflake_bootstrap():
    @task
    def bootstrap_objects() -> str:
        session = get_session("BRONZE")
        try:
            _detach_row_access_policy_everywhere(session, ROW_ACCESS_POLICY_FQN)
            for statement in BOOTSTRAP_STATEMENTS:
                session.sql(statement).collect()
            session.sql(BRONZE_LOAD_PROC).collect()
            session.sql(SILVER_PROC).collect()
            session.sql(GOLD_PROC).collect()
            return "Bootstrap completed"
        finally:
            session.close()

    bootstrap_objects()


snowflake_bootstrap()
