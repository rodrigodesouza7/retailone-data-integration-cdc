"""One-time transactional RBAC provisioning. Existing roles cause a safe refusal."""
import argparse
from pathlib import Path
import re
import sys
import psycopg
from psycopg import sql
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    "oltp": ("retail_oltp", "oltp_admin", 5433, ("oltp_app", "oltp_cdc", "oltp_readonly"), ("retail",)),
    "analytics": ("retail_analytics", "analytics_admin", 5434, ("analytics_ingest", "analytics_transform", "analytics_readonly"), ("bronze", "silver", "gold")),
}


def provision(side, apply):
    db, admin, port, roles, schemas = TARGETS[side]
    cfg = dotenv_values(ROOT / ".env")
    prefix = side.upper() + "_DB_"
    expected = {"HOST": "127.0.0.1", "PORT": str(port), "NAME": db, "USER": admin}
    if any(cfg.get(prefix + k) != v for k, v in expected.items()):
        raise ValueError("Unexpected target configuration")
    passwords = [cfg.get(k) for k in ("OLTP_DB_PASSWORD", "ANALYTICS_DB_PASSWORD", *(r.upper() + "_PASSWORD" for t in TARGETS.values() for r in t[3]))]
    if not all(re.fullmatch(r"[0-9a-f]{64}", p or "") for p in passwords) or len(set(passwords)) != 8:
        raise ValueError("Invalid credentials")
    if any(cfg.get(r.upper() + "_USER") != r for r in roles):
        raise ValueError("Unexpected role configuration")
    base = ROOT / "infrastructure" / "postgres" / side
    scripts = [ (base / f).read_text() for f in ("roles.sql", "schemas.sql", "privileges.sql") ]
    with psycopg.connect(host="127.0.0.1", port=port, dbname=db, user=admin,
                         password=cfg[prefix + "PASSWORD"], connect_timeout=5) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database(), current_user, system_identifier::text FROM pg_control_system()")
            actual_db, actual_user, cluster = cur.fetchone()
            if (actual_db, actual_user) != (db, admin):
                raise ValueError("Unexpected database identity")
            cur.execute("SELECT pg_advisory_xact_lock(723891, 1)")
            cur.execute("SELECT rolname FROM pg_roles WHERE rolname !~ '^pg_' ORDER BY rolname")
            if cur.fetchall() != [(admin,)]:
                raise ValueError("Existing roles: refusing reexecution or drift")
            cur.execute("SELECT nspname FROM pg_namespace WHERE nspname !~ '^pg_' AND nspname NOT IN ('information_schema') ORDER BY nspname")
            if cur.fetchall() != [("public",)]:
                raise ValueError("Unexpected schemas")
            cur.execute("SELECT count(*) FROM pg_default_acl")
            if cur.fetchone()[0] != 0:
                raise ValueError("Unexpected default ACLs")
            cur.execute("SHOW password_encryption")
            if cur.fetchone()[0] != "scram-sha-256":
                raise ValueError("SCRAM required")
            print(f"{side}: target and baseline PASS; cluster {cluster}")
            if not apply:
                return
            # Suppress statement logging for this administrative session.
            cur.execute("SET LOCAL log_statement = 'none'")
            cur.execute("SET LOCAL log_min_error_statement = 'panic'")
            cur.execute("SET LOCAL log_min_duration_statement = -1")
            cur.execute("SET LOCAL log_min_duration_sample = -1")
            cur.execute("SET LOCAL log_transaction_sample_rate = 0")
            cur.execute("SET LOCAL password_encryption = 'scram-sha-256'")
            cur.execute(scripts[0], prepare=False)
            for role in roles:
                # Send a SCRAM verifier, not a plaintext password, in SQL.
                verifier = conn.pgconn.encrypt_password(cfg[role.upper() + "_PASSWORD"].encode(), role.encode(), b"scram-sha-256")
                cur.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(sql.Identifier(role), sql.Literal(verifier.decode())))
            for script in scripts[1:]:
                cur.execute(script, prepare=False)
            cur.execute("SELECT count(*) FROM pg_authid WHERE rolname = ANY(%s) AND rolpassword LIKE 'SCRAM-SHA-256$%%'", (list(roles),))
            if cur.fetchone()[0] != 3:
                raise ValueError("SCRAM verification failed")
            cur.execute("SELECT nspname FROM pg_namespace WHERE nspname = ANY(%s) AND pg_get_userbyid(nspowner) = %s ORDER BY nspname", (list(schemas), side + "_owner"))
            if [r[0] for r in cur.fetchall()] != sorted(schemas):
                raise ValueError("Schema ownership mismatch")
    print(f"{side}: transaction committed; full authorization audit pending")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=TARGETS, required=True)
    parser.add_argument("--apply", action="store_true", help="Apply changes; default is preflight only")
    args = parser.parse_args()
    try:
        provision(args.target, args.apply)
    except Exception as exc:
        # Do not print SQL or server diagnostics that might contain secrets.
        print(f"Provisioning stopped: {type(exc).__name__}; SQLSTATE={getattr(exc, 'sqlstate', None)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
