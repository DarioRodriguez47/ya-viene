from yaviene_platform.partitions import PARTITION_COUNT, partition_of, stream_name


def test_partition_is_crc32_of_the_key_modulo_the_count() -> None:
    # crc32(b"123456789") is the published check value 0xCBF43926.
    assert partition_of("123456789") == 0xCBF43926 % 8


def test_keys_spread_over_every_partition() -> None:
    used = {partition_of(f"BUS-{number:03}") for number in range(200)}

    assert used == set(range(PARTITION_COUNT))


def test_stream_name_appends_the_partition() -> None:
    assert stream_name("positions.reported", 3) == "positions.reported.3"
