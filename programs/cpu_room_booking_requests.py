"""Accept room booking requests in arrival order, rejecting any that overlap an accepted booking."""
import random

META = {"label": "cpu", "difficulty": "obvious", "cause": "each request is checked against every accepted booking one by one instead of searching a sorted structure"}


class RoomCalendar:
    def __init__(self):
        self.bookings = []

    def is_free(self, start, end):
        for s, e, _ in self.bookings:
            if start < e and s < end:
                return False
        return True

    def book(self, start, end, ident):
        if self.is_free(start, end):
            self.bookings.append((start, end, ident))
            return True
        return False


def make_requests(count, horizon, seed):
    rng = random.Random(seed)
    out = []
    for ident in range(count):
        start = rng.randrange(horizon)
        out.append((start, start + rng.randrange(1, 40), ident))
    return out


def idle_gaps(bookings):
    ordered = sorted(bookings)
    gaps = []
    for prev, nxt in zip(ordered, ordered[1:]):
        gaps.append(nxt[0] - prev[1])
    gaps.sort(reverse=True)
    return gaps[:5]


def workload(scale):
    accepted_total = 0
    id_sum = 0
    gap_sum = 0
    for day in range(scale):
        calendar = RoomCalendar()
        for start, end, ident in make_requests(6000, 90000, 900 + day):
            if calendar.book(start, end, ident):
                id_sum += ident * (day + 1)
        accepted_total += len(calendar.bookings)
        gap_sum += sum(idle_gaps(calendar.bookings))
    return (accepted_total, id_sum, gap_sum)
