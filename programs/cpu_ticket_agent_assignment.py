"""Assign incoming support tickets to the agent with the lowest current workload."""
import random
from dataclasses import dataclass

META = {"label": "cpu", "difficulty": "obvious", "cause": "all agents are fully sorted for every ticket just to find the least loaded one instead of using a heap"}


@dataclass
class Agent:
    ident: int
    load: int = 0
    handled: int = 0


def make_tickets(count, seed):
    rng = random.Random(seed)
    return [(i, rng.randrange(1, 14)) for i in range(count)]


def next_agent(agents):
    ordered = sorted(agents, key=lambda a: (a.load, a.ident))
    return ordered[0]


def effort_percentiles(tickets):
    efforts = sorted(effort for _, effort in tickets)
    n = len(efforts)
    return [efforts[n * p // 100] for p in (50, 90, 99)]


def workload(scale):
    agents = [Agent(i) for i in range(400)]
    tickets = make_tickets(3500 * scale, 55)
    digest = 0
    for ticket_id, effort in tickets:
        agent = next_agent(agents)
        agent.load += effort
        agent.handled += 1
        digest = (digest * 31 + agent.ident + ticket_id) % 1000003
    loads = [a.load for a in agents]
    return (digest, max(loads), min(loads), effort_percentiles(tickets))
