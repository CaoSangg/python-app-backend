"""Check Phase 2 DSN/TLS environment offline without logging connection details."""

import os
import sys
from urllib.parse import parse_qsl, urlsplit


def validate_environment(environ):
    database_url = environ.get("DATABASE_URL", "")
    if not database_url:
        return "DATABASE_URL is required"
    try:
        if any(
            character.isspace() or ord(character) < 32 for character in database_url
        ):
            raise ValueError
        url = urlsplit(database_url)
        if (
            url.scheme != "postgresql+asyncpg"
            or not url.hostname
            or not url.path.strip("/")
            or url.fragment
            or (url.port is not None and not 1 <= url.port <= 65535)
        ):
            raise ValueError
        query = parse_qsl(url.query, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return (
            "DATABASE_URL must be a valid postgresql+asyncpg URL with host and database"
        )

    # SQLAlchemy forwards query keys as asyncpg keyword arguments. Native DSN
    # sslmode/sslrootcert options are not interchangeable with those arguments.
    if any(
        key.lower().startswith(("ssl", "pgssl")) or key.lower() in {"dsn", "direct_tls"}
        for key, _ in query
    ):
        return "Remove DSN TLS overrides; use PGSSLMODE=verify-full and PGSSLROOTCERT"
    if environ.get("PGSSLMODE") != "verify-full":
        return "PGSSLMODE must be verify-full"
    if environ.get("PGSSLROOTCERT") != "/etc/rds-ca/ca-bundle.pem":
        return "PGSSLROOTCERT must be /etc/rds-ca/ca-bundle.pem"
    return None


def main():
    if len(sys.argv) != 1:
        print(
            "DSN preflight failed: pass configuration through environment only",
            file=sys.stderr,
        )
        return 1
    error = validate_environment(os.environ)
    if error:
        print(f"DSN preflight failed: {error}", file=sys.stderr)
        return 1
    print(
        "DSN preflight PASS: environment contract; "
        "connection and CA contents not verified"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
