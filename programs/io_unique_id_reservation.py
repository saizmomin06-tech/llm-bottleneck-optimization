"""Create generated customer records, reserving a unique id for each from a remote id service."""
import hashlib
import time

META = {"label": "io", "difficulty": "obvious", "cause": "one remote call reserves a single id for each record although the service can reserve a block of ids in one call"}


class IdService:
    def __init__(self):
        self.next_id = 1000

    def reserve_one(self):
        time.sleep(0.005)  # stands in for network latency
        self.next_id += 1
        return self.next_id - 1

    def reserve_block(self, count):
        time.sleep(0.005 + 0.0001 * count)
        first = self.next_id
        self.next_id += count
        return list(range(first, first + count))


def create_records(names, service):
    return [(service.reserve_one(), n) for n in names]


def workload(scale):
    names = ["customer-%04d" % i for i in range(120 * scale)]
    records = create_records(names, IdService())
    return hashlib.sha256(repr(records).encode()).hexdigest()[:16], records[-1][0]
