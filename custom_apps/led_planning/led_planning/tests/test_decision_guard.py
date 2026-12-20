"""The protected section of an approval, without a site (BR-006, AC-52)."""
import unittest
from unittest.mock import patch

import frappe

from led_planning.services import decision_guard as guard, release_sources as sources


class Refused(Exception):
    pass


def refuse(message="", exception=None, **kwargs):
    raise Refused(str(message))


class Writer:
    """A database that records statements and can refuse a lock."""
    transaction_writes = 0

    def __init__(self, *, busy=0, engine="InnoDB", isolation="REPEATABLE-READ", rows=2):
        self.busy, self.engine, self.isolation, self.rows, self.log = busy, engine, isolation, rows, []

    def rollback(self):
        self.log.append("rollback")

    def sql(self, query, values=None):
        if "@@tx_isolation" in query:
            return ((self.isolation, "10.11.19-MariaDB"),)
        if "information_schema" in query:
            return tuple((table, self.engine) for table in values[0])
        self.log.append(query)
        if self.busy:
            self.busy -= 1
            raise frappe.QueryTimeoutError
        return ((1,),) * self.rows


class Guard(unittest.TestCase):
    def protect(self, writer, *, named=lambda remaining: None, rows=lambda: None, wait=15):
        with patch.object(frappe, "local", frappe._dict(db=writer)), patch.object(frappe, "db", writer), patch.object(frappe, "throw", refuse), \
                patch.object(sources, "_clean_writer", lambda w: w.log.append("clean")), patch.object(sources, "refresh_authorization", lambda: writer.log.append("rights")), \
                patch.object(guard, "PAUSE_SECONDS", 0), patch.object(guard, "WAIT_SECONDS", wait):
            return guard.protect("C", named, rows)

    def test_every_proven_source_is_locked_in_one_order_and_never_waited_for(self):
        writer = Writer()
        proof = self.protect(writer, named=lambda remaining: writer.log.append("named"), rows=lambda: writer.log.append("rows"))
        locks = [entry for entry in writer.log if "FOR UPDATE" in entry]
        self.assertEqual([entry.split("`")[1] for entry in locks], sorted((*sources.TABLES, "tabSingles")))
        self.assertTrue(all(entry.endswith("FOR UPDATE NOWAIT") for entry in locks))
        self.assertEqual(writer.log[:3], ["rollback", "clean", "named"])
        self.assertEqual(writer.log[-2:], ["rows", "rights"])
        self.assertEqual(proof.metrics["rows_scanned"], 2 * len(locks))

    def test_a_conflict_gives_everything_back_before_the_next_attempt(self):
        writer = Writer(busy=2)
        self.protect(writer)
        attempts = " ".join("L" if "FOR UPDATE" in entry else entry for entry in writer.log).split("rights")[0]
        self.assertTrue(attempts.startswith("rollback clean L rollback rollback clean L rollback rollback clean L L"), attempts[:120])

    def test_lasting_conflict_ends_in_a_refusal_without_locks(self):
        writer = Writer(busy=10 ** 6)
        with self.assertRaisesRegex(Refused, "Nothing was approved. Try again"):
            self.protect(writer, wait=0)
        self.assertEqual(writer.log[-1], "rollback")

    def test_unproven_database_or_size_is_refused(self):
        for writer, text in ((Writer(engine="MyISAM"), "cannot be protected"), (Writer(isolation="READ-COMMITTED"), "cannot be protected"),
                             (Writer(rows=sources.ROW_CAP + 1), "larger than the proven"), (Writer(rows=sources.TOTAL_CAP // 20), "larger than the proven")):
            with self.subTest(text), self.assertRaisesRegex(Refused, text):
                self.protect(writer)
            self.assertEqual(writer.log[-1], "rollback")

    def test_a_request_with_staged_changes_is_refused(self):
        writer = Writer()
        writer.transaction_writes = 1
        with self.assertRaisesRegex(Refused, "request of its own"):
            self.protect(writer)
        self.assertEqual(writer.log, [])

    def test_the_proof_never_authorizes_a_release(self):
        writer, reader = Writer(), object()
        proof = sources.Proof("C", writer)

        class Opened:
            def __enter__(self):
                proof.reader_open, frappe.local.db = True, reader

            def __exit__(self, *error):
                proof.reader_open, frappe.local.db = False, writer
        with patch.object(frappe, "local", frappe._dict(db=writer)), patch.object(sources, "fresh_reader", lambda p: Opened()):
            self.assertRaises(sources.ReleaseUnavailable, sources.require_creation)
            with guard.reading(proof):
                self.assertIs(sources.current(), proof)
                self.assertRaises(sources.ReleaseUnavailable, sources.require_creation)
            self.assertIsNone(sources.current())
            self.assertRaises(sources.ReleaseUnavailable, sources.require_creation)


if __name__ == "__main__":
    unittest.main()
