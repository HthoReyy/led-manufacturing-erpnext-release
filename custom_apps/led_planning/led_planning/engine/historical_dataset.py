"""Canonical Feature 01 values and date-bound Merkle proofs."""
import hashlib
import json
from datetime import date, timedelta
from decimal import Decimal

START = date(2024, 1, 1)
END = date(2027, 6, 30)
SEED = 20270101
VERSION = "SYN-SO-20270101-v1"
DAY = b"F01:day:v1\0"
NODE = b"F01:node:v1\0"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def quantity(value):
    number = Decimal(str(value))
    if not number.is_finite() or number < 0:
        raise ValueError("Expected finite nonnegative quantity")
    fixed = format(number, "f")
    return (fixed.rstrip("0").rstrip(".") if "." in fixed else fixed) if number else "0"


def days(start, end):
    return (start + timedelta(days=i) for i in range((end - start).days + 1))


def date_leaf(identity, payload):
    return hashlib.sha256(DAY + canonical([identity, payload])).digest()


def parent(left, right):
    return hashlib.sha256(NODE + left + right).digest()


def merkle_levels(leaves):
    if not leaves:
        raise ValueError("Empty Merkle tree")
    levels = [list(leaves)]
    while len(levels[-1]) > 1:
        level = levels[-1]
        levels.append([parent(level[i], level[min(i + 1, len(level) - 1)])
                       for i in range(0, len(level), 2)])
    return levels


def proof_for(levels, index):
    proof = []
    for level in levels[:-1]:
        proof.append(level[min(index ^ 1, len(level) - 1)].hex())
        index //= 2
    return proof


def verify_proof(leaf, index, size, proof, root):
    if not 0 <= index < size or not isinstance(proof, list) or len(proof) != (size - 1).bit_length():
        return False
    for encoded in proof:
        if not isinstance(encoded, str) or len(encoded) != 64:
            return False
        try:
            sibling = bytes.fromhex(encoded)
        except ValueError:
            return False
        if len(sibling) != 32 or (index ^ 1 >= size and sibling != leaf):
            return False
        leaf = parent(sibling, leaf) if index % 2 else parent(leaf, sibling)
        index //= 2
        size = (size + 1) // 2
    return leaf.hex() == root
