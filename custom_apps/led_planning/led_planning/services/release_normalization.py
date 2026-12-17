"""Private projection of already proved, unchanged release-owned Draft outputs.

No native records are changed. Only the fenced fresh proof reader can exclude
the exact Draft/Claim identities independently verified by release_control.
External lifecycle changes and allocations never enter this projection.
"""
from contextlib import contextmanager
from contextvars import ContextVar

from led_planning.services import release_sources

_outputs = ContextVar("led_release_normalized_outputs", default=None)


@contextmanager
def controlled_outputs(proof, entries):
    if release_sources.current() is not proof or not proof.reader_open or _outputs.get() is not None:
        release_sources.unavailable("Invalid operational source projection.")
    token = _outputs.set({"proof": proof,
        "Material Request": frozenset(row["material_request"] for row in entries),
        "LED Replenishment Claim": frozenset(row["claim"] for row in entries)})
    try:
        yield
    finally:
        _outputs.reset(token)


def excluded(doctype, name):
    projection = _outputs.get()
    if projection is None:
        return False
    proof = release_sources.current()
    if proof is not projection["proof"] or not proof.reader_open:
        release_sources.unavailable("Operational projection escaped its proof reader.")
    return name in projection.get(doctype, ())
