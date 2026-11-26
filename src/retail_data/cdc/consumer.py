"""Bounded read-only scan with explicit offsets; never commits."""
import time
from uuid import uuid4
from confluent_kafka import Consumer, TopicPartition
from .events import validate

def consumer():
    return Consumer({"broker.address.family": "v4", 'bootstrap.servers':'localhost:9092','group.id':'retailone-audit-'+str(uuid4()),'enable.auto.commit':False,'enable.auto.offset.store':False,'auto.offset.reset':'error'})

def bounds(c, topic):
    metadata = c.list_topics(topic, timeout=15).topics[topic]
    if metadata.error or set(metadata.partitions) != {0}:
        raise RuntimeError('Expected one healthy partition: '+topic)
    return c.get_watermark_offsets(TopicPartition(topic,0),timeout=15,cached=False)

def scan(c, topic, start, end, timeout=90):
    low, high = bounds(c,topic)
    if not low <= start <= end <= high:
        raise RuntimeError('Offset range unavailable')
    if start == end:
        return
    c.assign([TopicPartition(topic,0,start)])
    deadline = time.monotonic()+timeout
    while time.monotonic()<deadline:
        msg = c.poll(1)
        if msg is None:
            continue
        if msg.error():
            raise RuntimeError(str(msg.error()))
        if msg.offset() >= end:
            return
        yield msg, validate(topic,msg.key(),msg.value())
        if msg.offset() == end-1:
            return
    raise RuntimeError('Scan did not reach requested boundary')
