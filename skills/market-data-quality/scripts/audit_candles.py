#!/usr/bin/env python3
"""流式检查单一固定周期的 UTC K 线，不联网、不改写输入。"""

import argparse
import csv
import re
import sys
from datetime import datetime
from decimal import Decimal
from pathlib import Path

HEADER = ["open_time", "open", "high", "low", "close", "volume"]
TIMESTAMP = "%Y-%m-%dT%H:%M:%SZ"
EPOCH = datetime(1970, 1, 1)
NUMBER = re.compile(r"[+-]?[0-9]+(?:\.[0-9]+)?")


def parse_record(row, number, interval):
    """先确认时间网格和精度，拒绝把格式错误误判成缺失的 K 线。"""
    if len(row) != len(HEADER):
        raise ValueError(f"record {number}: expected {len(HEADER)} columns")
    try:
        opened = datetime.strptime(row[0], TIMESTAMP)
    except ValueError:
        raise ValueError(f"record {number}: expected UTC YYYY-MM-DDTHH:MM:SSZ") from None
    if opened.isoformat() + "Z" != row[0]:
        raise ValueError(f"record {number}: expected UTC YYYY-MM-DDTHH:MM:SSZ")
    elapsed = opened - EPOCH
    seconds = elapsed.days * 86400 + elapsed.seconds
    if seconds % interval:
        raise ValueError(f"record {number}: off-grid open_time")
    for field, value in zip(HEADER[1:], row[1:]):
        if not NUMBER.fullmatch(value):
            raise ValueError(f"record {number}: invalid decimal in {field}")
    return seconds, tuple(Decimal(value) for value in row[1:])


def audit(stream, interval):
    """同一时间保留首条作比较基准，差异只报告，交由调用方确认修订规则。"""
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("expected header " + ",".join(HEADER))
    previous = first = None
    for number, row in enumerate(rows, start=2):
        stamp, values = parse_record(row, number, interval)
        prefix = f"record={number} time={row[0]}"
        opening, high, low, closing, volume = values
        if not (low <= opening <= high and low <= closing <= high):
            yield f"{prefix} issue=ohlc"
        if volume < 0:
            yield f"{prefix} issue=negative_volume"
        if previous is not None:
            if stamp < previous:
                raise ValueError(f"record {number}: open_time out of order")
            if stamp == previous:
                kind = "duplicate" if values == first else "conflict"
                yield f"{prefix} issue={kind}"
                continue
            missing = (stamp - previous) // interval - 1
            if missing:
                yield f"{prefix} issue=gap missing={missing}"
        previous, first = stamp, values
    if previous is None:
        raise ValueError("expected at least one candle")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--interval", type=int, required=True, help="周期秒数")
    args = parser.parse_args()
    if args.interval <= 0:
        parser.error("--interval must be positive")

    count = 0
    try:
        with args.file.open(encoding="utf-8-sig", newline="") as stream:
            for issue in audit(stream, args.interval):
                print(issue)
                count += 1
    except (OSError, ValueError, csv.Error) as error:
        print(f"incomplete audit: {error}", file=sys.stderr)
        return 2
    print(f"issues={count}")
    return int(count > 0)


if __name__ == "__main__":
    sys.exit(main())
