"""Synthetic, single-run timings from the repository root."""
from random import Random
from time import perf_counter

from backend.application.execution import Simulator, Status
from backend.application.ingestion import SyntheticReader, ingest
from backend.domain import Revision, plan


def fixture(n: int) -> SyntheticReader:
    row = dict(local=False, item=dict(kind="track", availability="available",
               title="Example", catalog="repeat", artists=[dict(name="A")]))
    return SyntheticReader(Revision("benchmark", f"size-{n}"), [row] * n)


def measure(n: int) -> None:
    reader = fixture(n)
    start = perf_counter()
    source = ingest(reader)
    read = perf_counter() - start
    target = list(source.keys)
    Random(42).shuffle(target)
    start = perf_counter()
    proposal = plan(source, target)
    planned = perf_counter() - start
    writer = Simulator(source)
    start = perf_counter()
    token = writer.confirm(proposal)
    confirmed = perf_counter() - start
    start = perf_counter()
    result = writer.execute(proposal, token)
    simulated = perf_counter() - start
    if result.status != Status.COMPLETE or result.last.order != tuple(target):
        raise RuntimeError("simulation failed")
    print(n, f"{read:.6f}", f"{planned:.6f}", proposal.count,
          f"{confirmed:.6f}", f"{simulated:.6f}")


if __name__ == "__main__":
    print("slots ingestion_s planning_s moves confirmation_s execution_s")
    for size in (0, 1, 100, 101, 1000, 10000):
        measure(size)
