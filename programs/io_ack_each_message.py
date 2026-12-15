"""Send a generated stream of messages to a remote queue and collect the acknowledgement for each."""
import hashlib
import time

META = {"label": "io", "difficulty": "subtle", "cause": "each message is sent alone and its acknowledgement awaited before the next, although the queue accepts up to 50 messages per call"}

MAX_BATCH = 50


def send(messages):
    if len(messages) > MAX_BATCH:
        raise ValueError("batch too large")
    time.sleep(0.005)  # stands in for network latency
    return [hashlib.sha256(m.encode()).hexdigest()[:6] for m in messages]


def send_all(messages):
    acks = []
    for m in messages:
        acks += send([m])
    return acks


def workload(scale):
    messages = ["msg-%05d" % i for i in range(150 * scale)]
    acks = send_all(messages)
    return hashlib.sha256("".join(acks).encode()).hexdigest()[:16], len(acks)
