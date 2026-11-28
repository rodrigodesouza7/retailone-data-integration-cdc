"""Explicit deployment identity; never infer a new generation silently."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL


def source_epoch(cluster):
    if not isinstance(cluster, str) or not cluster.isascii() or not cluster.isdecimal() or int(cluster) <= 0:
        raise ValueError('Invalid PostgreSQL system identifier')
    return uuid5(NAMESPACE_URL, 'retailone:postgres:' + cluster)


def deployment():
    from dotenv import dotenv_values
    from .database import connect
    from confluent_kafka import Consumer
    cfg = dotenv_values(Path(__file__).resolve().parents[3] / '.env.identity', interpolate=False)
    expected = {t: cfg.get(t.upper() + '_SYSTEM_ID') for t in ('oltp', 'analytics')}
    for t, value in expected.items():
        source_epoch(value)
        with connect(t, 'admin') as db:
            actual = str(db.execute('SELECT system_identifier FROM pg_control_system()').fetchone()[0])
        if actual != value:
            raise RuntimeError(t + ' cluster identity mismatch')
    kafka = cfg.get('KAFKA_CLUSTER_ID')
    if not kafka:
        raise ValueError('Missing expected Kafka identity')
    consumer = Consumer({'bootstrap.servers': 'localhost:9092', 'broker.address.family': 'v4', 'group.id': 'retailone-identity-check', 'enable.auto.commit': False})
    try:
        if consumer.list_topics(timeout=15).cluster_id != kafka:
            raise RuntimeError('Kafka cluster identity mismatch')
    finally:
        consumer.close()
    return source_epoch(expected['oltp']), kafka
