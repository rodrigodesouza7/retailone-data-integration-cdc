import os
import sys
from pathlib import Path
from uuid import uuid4

import pytest

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "src")
)

from retail_data.common.database import connect
from retail_data.bronze.store import persist as persist_batch


def persist(db, stream, topic, start, messages):
    return persist_batch(db, stream, topic, start, messages, source=stream)

pytestmark = pytest.mark.skipif(
    os.getenv("RETAIL_BRONZE_INTEGRATION") != "1",
    reason="Explicit opt-in",
)

TOPIC = "retailone_v2.retail.customers"


class Message:
    def __init__(self, offset, key, value, headers, stamp):
        self._offset = offset
        self._key = key
        self._value = value
        self._headers = headers
        self._stamp = stamp

    def topic(self):
        return TOPIC

    def partition(self):
        return 0

    def offset(self):
        return self._offset

    def key(self):
        return self._key

    def value(self):
        return self._value

    def headers(self):
        return self._headers

    def timestamp(self):
        return self._stamp


def sample(db, offset):
    from base64 import b64decode

    key, value, headers, kind, stamp = db.execute(
        """
        SELECT key_bytes, value_bytes, headers,
               timestamp_type, kafka_timestamp
        FROM bronze.events
        WHERE topic = %s AND parse_status = 'valid'
        ORDER BY kafka_offset
        LIMIT 1
        """,
        (TOPIC,),
    ).fetchone()

    decoded_headers = [
        (k, None if v is None else b64decode(v))
        for k, v in headers
    ]

    ms = -1 if stamp is None else round(
        stamp.timestamp() * 1000
    )

    return Message(
        offset, key, value, decoded_headers, (kind, ms)
    )


def state(db, stream):
    count = db.execute(
        """
        SELECT count(*) FROM bronze.events
        WHERE stream_epoch = %s
        """,
        (stream,),
    ).fetchone()[0]

    row = db.execute(
        """
        SELECT next_offset FROM bronze.checkpoints
        WHERE stream_epoch = %s
        """,
        (stream,),
    ).fetchone()

    return count, None if row is None else row[0]


def test_duplicate_offset_rolls_back_batch():
    stream = uuid4()

    with connect("analytics", "ingest") as db:
        try:
            with pytest.raises(RuntimeError):
                persist(
                    db, stream, TOPIC, 0,
                    [sample(db, 0), sample(db, 0)],
                )

            assert state(db, stream) == (0, None)
        finally:
            db.rollback()


def test_checkpoint_resume_and_stale_batch():
    stream = uuid4()

    with connect("analytics", "ingest") as db:
        try:
            first = sample(db, 0)
            second = sample(db, 1)

            assert persist(
                db, stream, TOPIC, 0, [first]
            ) == (1, False)

            assert state(db, stream) == (1, 1)

            with pytest.raises(RuntimeError):
                persist(db, stream, TOPIC, 0, [first])

            assert state(db, stream) == (1, 1)

            assert persist(
                db, stream, TOPIC, 1, [second]
            ) == (2, False)

            assert state(db, stream) == (2, 2)
        finally:
            db.rollback()


def test_transport_replay_is_idempotent():
    stream = uuid4()

    with connect("analytics", "ingest") as db:
        try:
            msg = sample(db, 0)

            assert persist(
                db, stream, TOPIC, 0, [msg]
            ) == (1, False)

            db.execute(
                """
                UPDATE bronze.checkpoints
                SET next_offset = 0
                WHERE stream_epoch = %s
                """,
                (stream,),
            )

            assert persist(
                db, stream, TOPIC, 0, [msg]
            ) == (1, False)

            assert state(db, stream) == (1, 1)
        finally:
            db.rollback()


def test_legitimate_offset_gap():
    stream = uuid4()
    with connect("analytics", "ingest") as db:
        try:
            assert persist(db, stream, TOPIC, 0,
                           [sample(db, 0), sample(db, 2)]) == (3, False)
            assert state(db, stream) == (2, 3)
        finally:
            db.rollback()
