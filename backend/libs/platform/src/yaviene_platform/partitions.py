from zlib import crc32

PARTITION_COUNT = 8


def partition_of(key: str) -> int:
    return crc32(key.encode()) % PARTITION_COUNT


def stream_name(channel: str, partition: int) -> str:
    return f"{channel}.{partition}"


def dead_stream_name(channel: str) -> str:
    return f"{channel}.dead"
