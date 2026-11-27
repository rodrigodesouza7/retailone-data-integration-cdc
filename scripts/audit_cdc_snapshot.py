
"""Audit RetailOne initial CDC snapshot offsets."""

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

COMPOSE = [
    "docker",
    "compose",
    "-f",
    "compose.yaml",
    "-f",
    "compose.cdc.yaml",
]

BOOTSTRAP_SERVER = "kafka:29092"

EXPECTED_COUNTS = {
    "stores": 2,
    "products": 10,
    "customers": 10,
    "sales": 30,
    "sale_items": 30,
    "payments": 27,
    "returns": 7,
    "return_items": 7,
    "refunds": 7,
    "inventory_movements": 54,
}


def kafka_command(script, *args):
    """Execute a Kafka CLI command inside the broker."""

    command = [
        *COMPOSE,
        "exec",
        "-T",
        "kafka",
        f"/opt/kafka/bin/{script}",
        "--bootstrap-server",
        BOOTSTRAP_SERVER,
        *args,
    ]

    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )

    return result.stdout.strip()


def list_topics():
    """Return the available Kafka topics."""

    output = kafka_command(
        "kafka-topics.sh",
        "--list",
    )

    return set(output.splitlines())


def get_offsets(topic, timestamp):
    """Return partition offsets for a specific topic."""

    output = kafka_command(
        "kafka-get-offsets.sh",
        "--topic",
        topic,
        "--time",
        str(timestamp),
    )

    offsets = {}

    for line in output.splitlines():

        parts = line.strip().rsplit(":", 2)

        if len(parts) != 3:
            continue

        topic_name, partition, offset = parts

        if topic_name != topic:
            continue

        offsets[int(partition)] = int(offset)

    if not offsets:
        raise RuntimeError(
            f"No offsets returned for {topic}"
        )

    return offsets


def count_offset_span(topic):
    """Calculate the available offset span."""

    earliest = get_offsets(topic, -2)
    latest = get_offsets(topic, -1)

    if earliest.keys() != latest.keys():
        raise RuntimeError(
            f"Partition mismatch for {topic}"
        )

    total = 0

    for partition in latest:

        difference = (
            latest[partition] - earliest[partition]
        )

        if difference < 0:
            raise RuntimeError(
                f"Invalid offset range for {topic}"
            )

        total += difference

    return total


def main():
    """Reconcile Kafka offsets with snapshot expectations."""

    print("=" * 72)
    print("RETAILONE - CDC INITIAL SNAPSHOT AUDIT")
    print("=" * 72)

    topics = list_topics()

    expected_total = sum(EXPECTED_COUNTS.values())

    actual_total = 0
    passed = 0
    failed = 0

    print(
        f"{'TABLE':<25}"
        f"{'EXPECTED':>10}"
        f"{'OFFSETS':>10}"
        f"{'STATUS':>12}"
    )

    print("-" * 72)

    for table, expected in EXPECTED_COUNTS.items():

        topic = f"retailone_v2.retail.{table}"

        if topic not in topics:

            failed += 1

            print(
                f"{table:<25}"
                f"{expected:>10}"
                f"{'-':>10}"
                f"{'MISSING':>12}"
            )

            continue

        actual = count_offset_span(topic)

        actual_total += actual

        if actual == expected:

            status = "PASS"
            passed += 1

        else:

            status = "FAIL"
            failed += 1

        print(
            f"{table:<25}"
            f"{expected:>10}"
            f"{actual:>10}"
            f"{status:>12}"
        )

    print("-" * 72)

    print(f"Expected snapshot records: {expected_total}")
    print(f"Available offset span:     {actual_total}")
    print(f"Tables passed:             {passed}")
    print(f"Tables failed:             {failed}")

    if failed or actual_total != expected_total:

        print("AUDIT RESULT: FAILED")

        return 1

    print("AUDIT RESULT: PASSED")

    return 0


if __name__ == "__main__":

    try:

        sys.exit(main())

    except (
        RuntimeError,
        ValueError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:

        print(f"ERROR: {exc}", file=sys.stderr)

        sys.exit(1)
