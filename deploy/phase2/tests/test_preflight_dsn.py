import os
import subprocess
import sys
from pathlib import Path

import pytest


PREFLIGHT = Path(__file__).resolve().parents[1] / "preflight_dsn.py"
PASSWORD = "fixture-password-never-log"
DSN = f"postgresql+asyncpg://audit:{PASSWORD}@db.example.invalid/songs"


def run_preflight(**overrides):
    environment = {
        **os.environ,
        "DATABASE_URL": DSN,
        "PGSSLMODE": "verify-full",
        "PGSSLROOTCERT": "/etc/rds-ca/ca-bundle.pem",
        **overrides,
    }
    result = subprocess.run(
        [sys.executable, str(PREFLIGHT)],
        env=environment,
        capture_output=True,
        text=True,
        timeout=10,
    )
    combined = result.stdout + result.stderr
    assert PASSWORD not in combined
    assert DSN not in combined
    assert "Traceback" not in combined
    return result


@pytest.mark.parametrize("query", ["", "?prepared_statement_cache_size=0"])
def test_accepts_environment_tls_contract(query):
    result = run_preflight(DATABASE_URL=DSN + query)
    assert result.returncode == 0
    assert "DSN preflight PASS" in result.stdout


@pytest.mark.parametrize(
    "query",
    [
        "sslmode=disable",
        "sslmode=prefer",
        "sslmode=allow",
        "sslmode=require",
        "sslmode=verify-ca",
        "sslmode=verify-full",
        "ssl=disable",
        "ssl=verify-full",
        "sslrootcert=/tmp/other.pem",
        "sslmode=verify-full&sslmode=disable",
        "%73slmode=disable",
        "SSLMODE=prefer",
        "sslmode=",
        "dsn=other",
        "direct_tls=false",
    ],
)
def test_rejects_dsn_tls_overrides(query):
    result = run_preflight(DATABASE_URL=DSN + "?" + query)
    assert result.returncode == 1
    assert "Remove DSN TLS overrides" in result.stderr


@pytest.mark.parametrize(
    "mode", ["", "disable", "prefer", "allow", "require", "verify-ca"]
)
def test_requires_verify_full(mode):
    result = run_preflight(PGSSLMODE=mode)
    assert result.returncode == 1
    assert "PGSSLMODE must be verify-full" in result.stderr


@pytest.mark.parametrize("path", ["", "/tmp/ca.pem", "/etc/rds-ca/other.pem"])
def test_requires_contract_ca_path(path):
    result = run_preflight(PGSSLROOTCERT=path)
    assert result.returncode == 1
    assert "PGSSLROOTCERT must be /etc/rds-ca/ca-bundle.pem" in result.stderr


@pytest.mark.parametrize(
    "dsn",
    [
        "",
        "not-a-url",
        "postgresql://db.example.invalid/songs",
        DSN + "\n",
        DSN.replace("db.example.invalid", "[broken"),
        DSN.replace("db.example.invalid", "db.example.invalid:bad"),
        DSN + "?sslmode",
        DSN + "#fragment",
        DSN.rsplit("/", 1)[0],
    ],
)
def test_rejects_missing_or_malformed_dsn_without_leaking(dsn):
    result = run_preflight(DATABASE_URL=dsn)
    assert result.returncode == 1
    assert "DSN preflight failed" in result.stderr
