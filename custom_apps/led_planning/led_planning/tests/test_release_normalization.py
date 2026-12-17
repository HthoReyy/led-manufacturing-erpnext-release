"""Exact private output projection; native ownership is verified separately."""
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import patch

from led_planning.services import release_normalization as projection, release_sources as sources


class ControlledOutputProjectionTests(TestCase):
    def test_saved_projection_is_reproduced_without_switching_actor_roles(self):
        from led_planning.adapters import mts
        from led_planning.services import release_control
        for private, saved_planner, actor_planner, expected in (
                (False, False, True, True), (True, False, True, False), (True, True, False, True)):
            with patch.object(release_control, "admitted_reader", return_value=private), \
                    patch.object(release_control, "planner_projection", return_value=saved_planner), \
                    patch.object(mts, "is_limited_planner", return_value=actor_planner):
                self.assertEqual(mts._planner_projection(), expected)

    def test_no_default_exclusion_or_client_flag(self):
        self.assertFalse(projection.excluded("Material Request", "MR"))
        with self.assertRaises(sources.ReleaseUnavailable):
            with projection.controlled_outputs(NS(reader_open=True), []):
                pass

    def test_only_exact_proved_names_are_projected_inside_reader(self):
        proof = NS(reader_open=True)
        with patch.object(sources, "current", return_value=proof):
            with projection.controlled_outputs(proof, [{"material_request": "MR", "claim": "CL"}]):
                self.assertTrue(projection.excluded("Material Request", "MR"))
                self.assertTrue(projection.excluded("LED Replenishment Claim", "CL"))
                self.assertFalse(projection.excluded("Material Request", "Foreign"))
                self.assertFalse(projection.excluded("Stock Ledger Entry", "MR"))
            self.assertFalse(projection.excluded("Material Request", "MR"))

    def test_writer_escape_and_nested_projection_reject(self):
        proof = NS(reader_open=True)
        with patch.object(sources, "current", return_value=proof):
            with projection.controlled_outputs(proof, []):
                with self.assertRaises(sources.ReleaseUnavailable):
                    with projection.controlled_outputs(proof, []):
                        pass
                proof.reader_open = False
                with self.assertRaises(sources.ReleaseUnavailable):
                    projection.excluded("Material Request", "MR")
            self.assertFalse(projection.excluded("Material Request", "MR"))
