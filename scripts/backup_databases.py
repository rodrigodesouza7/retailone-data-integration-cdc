"""Create private logical backups without changing running services."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    dest = Path.home() / 'Documents' / ('retailone-backup-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    compose = ['docker', 'compose', '-f', 'compose.yaml', '-f', 'compose.cdc.yaml', 'exec', '-T']
    manifest = {}
    for target in ('oltp', 'analytics'):
        path = dest / (target + '.dump')
        service = 'postgres-' + target
        with path.open('xb') as out:
            subprocess.run(compose + [service, 'sh', '-c', 'PGPASSWORD="$POSTGRES_PASSWORD" pg_dump -w -Fc -U "$POSTGRES_USER" -d "$POSTGRES_DB"'], cwd=root, stdout=out, check=True)
        with path.open('rb') as inp:
            listing = subprocess.run(compose + [service, 'pg_restore', '-l'], cwd=root, stdin=inp, stdout=subprocess.PIPE, check=True).stdout
        if not listing or not path.stat().st_size:
            raise RuntimeError('Empty backup or archive listing')
        (dest / (target + '.list')).write_bytes(listing)
        with path.open('rb') as inp:
            manifest[path.name] = hashlib.file_digest(inp, 'sha256').hexdigest()
    (dest / 'sha256.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print('BACKUP ARCHIVES AND LISTINGS: PASS', dest)
    print('Restore and Kafka backup not tested by this command')


if __name__ == '__main__':
    main()
