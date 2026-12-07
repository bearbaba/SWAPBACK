"""Off-chain unit tests for SwapbackExchange (stub GenVM runtime).

Run:  python3 -m unittest discover -s tests -v
"""
import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "contracts"))

import stub_genlayer as stub

stub.install()

from SwapbackExchange import SwapbackExchange  # noqa: E402
from genlayer import UserError  # noqa: E402

OPERATOR = "0x9999999999999999999999999999999999999999"
BUYER = "0x1111111111111111111111111111111111111111"
SELLER = "0x2222222222222222222222222222222222222222"
THIRD = "0x3333333333333333333333333333333333333333"
T0 = 1_800_000_000
SKU = "SKU-HEADPHONES-X2"
BRIEF_ELIGIBLE = (
    "Listing advertised: Bluetooth 5.3 with multipoint and 40 hours battery. "
    "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery."
)
BRIEF_DENIED = (
    "Listing advertised: Bluetooth 5.3 with multipoint and 40 hours battery. "
    "Delivered unit: Bluetooth 5.3 with multipoint and 40 hours battery. "
    "Buyer prefers a different color."
)
RUBRIC = (
    "Exchange is eligible when the delivered item materially conflicts with the "
    "advertised specification. Preference changes without a specification "
    "conflict are not eligible."
)
SHA = hashlib.sha256(b"swapback-test-snapshot").hexdigest()


def llm(outcome, quote, clause="materially conflicts with the advertised specification"):
    return {"outcome": outcome, "quote": quote, "clause": clause,
            "reason": "scripted test verdict"}


class SwapbackTest(unittest.TestCase):
    def setUp(self):
        stub.reset()
        stub.set_now(T0)
        stub.set_sender(OPERATOR)
        self.c = SwapbackExchange()
        self.c.seed_inventory(SKU, 2)

    # helpers ---------------------------------------------------------------
    def file(self, claim_id="claim-1", brief=BRIEF_ELIGIBLE, seller=SELLER, buyer=BUYER):
        stub.set_sender(buyer)
        self.c.file_claim(claim_id, buyer, seller, SKU, SHA, brief, RUBRIC)

    def adjudicate_eligible(self, claim_id="claim-1"):
        stub.script_llm(
            llm("ELIGIBLE", "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery."),
            llm("ELIGIBLE", "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery."),
        )
        stub.set_sender(OPERATOR)
        self.c.adjudicate(claim_id)

    def adjudicate_denied(self, claim_id="claim-1"):
        stub.script_llm(
            llm("DENIED", "Delivered unit: Bluetooth 5.3 with multipoint and 40 hours battery.",
                clause="Preference changes without a specification conflict are not eligible."),
            llm("DENIED", "Delivered unit: Bluetooth 5.3 with multipoint and 40 hours battery.",
                clause="Preference changes without a specification conflict are not eligible."),
        )
        stub.set_sender(OPERATOR)
        self.c.adjudicate(claim_id)

    def claim(self, claim_id="claim-1"):
        return json.loads(self.c.get_claim(claim_id))

    def inv(self):
        return json.loads(self.c.get_inventory(SKU))

    def reserve(self, claim_id="claim-1", hold=3600):
        stub.set_sender(BUYER)
        self.c.reserve(claim_id, self.claim(claim_id)["decision_digest"], hold)

    # inventory -------------------------------------------------------------
    def test_seed_inventory_conserves(self):
        inv = self.inv()
        self.assertEqual((inv["seeded"], inv["available"], inv["held"], inv["fulfilled"]), (2, 2, 0, 0))
        self.assertTrue(inv["conserved"])

    def test_seed_by_non_operator_reverts(self):
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.seed_inventory(SKU, 1)

    def test_seed_zero_quantity_reverts(self):
        stub.set_sender(OPERATOR)
        with self.assertRaises(UserError):
            self.c.seed_inventory(SKU, 0)

    def test_restock_adds_to_seeded_and_available(self):
        stub.set_sender(OPERATOR)
        self.c.seed_inventory(SKU, 3)
        inv = self.inv()
        self.assertEqual((inv["seeded"], inv["available"]), (5, 5))

    # filing ------------------------------------------------------------------
    def test_file_claim_records_buyer_and_seller(self):
        self.file()
        cl = self.claim()
        self.assertEqual(cl["status"], "FILED")
        self.assertEqual(cl["buyer"], BUYER)
        self.assertEqual(cl["seller"], SELLER)

    def test_file_duplicate_claim_id_reverts(self):
        self.file()
        with self.assertRaises(UserError):
            self.file()

    def test_file_with_bad_sha_reverts(self):
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.file_claim("claim-x", BUYER, SELLER, SKU, "not-a-sha", BRIEF_ELIGIBLE, RUBRIC)

    def test_file_unknown_sku_reverts(self):
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.file_claim("claim-x", BUYER, SELLER, "SKU-UNKNOWN", SHA, BRIEF_ELIGIBLE, RUBRIC)

    def test_file_buyer_equals_seller_reverts(self):
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.file_claim("claim-x", BUYER, BUYER, SKU, SHA, BRIEF_ELIGIBLE, RUBRIC)

    def test_file_oversized_brief_reverts(self):
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.file_claim("claim-x", BUYER, SELLER, SKU, SHA, "x" * 12001, RUBRIC)

    # adjudication --------------------------------------------------------------
    def test_adjudicate_eligible_records_grounded_verdict(self):
        self.file()
        self.adjudicate_eligible()
        cl = self.claim()
        self.assertEqual(cl["status"], "ELIGIBLE")
        self.assertIn(cl["quote"], BRIEF_ELIGIBLE)
        self.assertIn(cl["clause"], RUBRIC)
        self.assertEqual(len(cl["decision_digest"]), 64)

    def test_adjudicate_denied(self):
        self.file(brief=BRIEF_DENIED)
        self.adjudicate_denied()
        self.assertEqual(self.claim()["status"], "DENIED")

    def test_adjudicate_twice_reverts(self):
        self.file()
        self.adjudicate_eligible()
        stub.set_sender(OPERATOR)
        with self.assertRaises(UserError):
            self.c.adjudicate("claim-1")

    def test_adjudicate_by_non_operator_reverts(self):
        self.file()
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.adjudicate("claim-1")

    def test_validator_disagreement_records_no_verdict(self):
        self.file()
        stub.script_llm(
            llm("ELIGIBLE", "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery."),
            llm("DENIED", "Delivered unit: Bluetooth 5.0, no multipoint, 18 hours battery."),
        )
        stub.set_sender(OPERATOR)
        with self.assertRaises(UserError):
            self.c.adjudicate("claim-1")
        self.assertEqual(self.claim()["status"], "FILED")
        self.assertEqual(self.claim()["decision_digest"], "")

    def test_ungrounded_quote_rejected_by_validators(self):
        self.file()
        stub.script_llm(
            llm("ELIGIBLE", "this sentence is not in the brief"),
            llm("ELIGIBLE", "this sentence is not in the brief"),
        )
        stub.set_sender(OPERATOR)
        with self.assertRaises(UserError):
            self.c.adjudicate("claim-1")
        self.assertEqual(self.claim()["status"], "FILED")

    # reserve / fulfill -----------------------------------------------------------
    def test_reserve_moves_one_unit_to_held(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        inv = self.inv()
        self.assertEqual((inv["available"], inv["held"], inv["fulfilled"]), (1, 1, 0))
        self.assertEqual(self.claim()["status"], "RESERVED")
        self.assertEqual(self.claim()["hold_deadline"], T0 + 3600)

    def test_double_reserve_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        with self.assertRaises(UserError):
            self.reserve()

    def test_reserve_denied_claim_reverts(self):
        self.file(brief=BRIEF_DENIED); self.adjudicate_denied()
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.reserve("claim-1", self.claim()["decision_digest"], 3600)
        self.assertEqual(self.inv()["available"], 2)

    def test_reserve_wrong_digest_reverts(self):
        self.file(); self.adjudicate_eligible()
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.reserve("claim-1", "0" * 64, 3600)

    def test_reserve_by_non_buyer_reverts(self):
        self.file(); self.adjudicate_eligible()
        stub.set_sender(SELLER)
        with self.assertRaises(UserError):
            self.c.reserve("claim-1", self.claim()["decision_digest"], 3600)

    def test_reserve_hold_window_bounds(self):
        self.file(); self.adjudicate_eligible()
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.reserve("claim-1", self.claim()["decision_digest"], 10)
        with self.assertRaises(UserError):
            self.c.reserve("claim-1", self.claim()["decision_digest"], 604801)

    def test_reserve_when_out_of_stock_reverts(self):
        for i in (1, 2, 3):
            self.file(claim_id=f"claim-{i}")
            self.adjudicate_eligible(f"claim-{i}")
        self.reserve("claim-1"); self.reserve("claim-2")
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.reserve("claim-3", self.claim("claim-3")["decision_digest"], 3600)
        inv = self.inv()
        self.assertEqual((inv["available"], inv["held"]), (0, 2))
        self.assertTrue(inv["conserved"])

    def test_fulfill_moves_held_to_fulfilled_once(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(SELLER)
        self.c.fulfill("claim-1")
        inv = self.inv()
        self.assertEqual((inv["available"], inv["held"], inv["fulfilled"]), (1, 0, 1))
        self.assertEqual(self.claim()["status"], "FULFILLED")

    def test_double_fulfill_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(SELLER)
        self.c.fulfill("claim-1")
        with self.assertRaises(UserError):
            self.c.fulfill("claim-1")

    def test_fulfill_without_reserve_reverts(self):
        self.file(); self.adjudicate_eligible()
        stub.set_sender(SELLER)
        with self.assertRaises(UserError):
            self.c.fulfill("claim-1")

    def test_fulfill_by_wrong_role_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.fulfill("claim-1")
        stub.set_sender(THIRD)
        with self.assertRaises(UserError):
            self.c.fulfill("claim-1")

    def test_operator_warehouse_may_fulfill(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(OPERATOR)
        self.c.fulfill("claim-1")
        self.assertEqual(self.claim()["status"], "FULFILLED")

    def test_operator_may_file_on_behalf_of_buyer(self):
        stub.set_sender(OPERATOR)
        self.c.file_claim("claim-op", BUYER, SELLER, SKU, SHA, BRIEF_ELIGIBLE, RUBRIC)
        self.assertEqual(self.claim("claim-op")["buyer"], BUYER)

    def test_third_party_cannot_file_for_buyer(self):
        stub.set_sender(THIRD)
        with self.assertRaises(UserError):
            self.c.file_claim("claim-x", BUYER, SELLER, SKU, SHA, BRIEF_ELIGIBLE, RUBRIC)

    # expiry / cancel --------------------------------------------------------------
    def test_expire_before_deadline_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve(hold=3600)
        stub.set_now(T0 + 3599)
        with self.assertRaises(UserError):
            self.c.expire_hold("claim-1")

    def test_expired_hold_releases_unit_and_allows_rereserve(self):
        self.file(); self.adjudicate_eligible(); self.reserve(hold=30)
        stub.set_now(T0 + 31)
        stub.set_sender(THIRD)  # permissionless sweep
        self.c.expire_hold("claim-1")
        inv = self.inv()
        self.assertEqual((inv["available"], inv["held"]), (2, 0))
        cl = self.claim()
        self.assertEqual(cl["status"], "ELIGIBLE")
        self.assertEqual(cl["holds_expired"], 1)
        self.reserve(hold=3600)
        self.assertEqual(self.claim()["status"], "RESERVED")

    def test_fulfill_after_expiry_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve(hold=30)
        stub.set_now(T0 + 31)
        stub.set_sender(SELLER)
        with self.assertRaises(UserError):
            self.c.fulfill("claim-1")

    def test_cancel_reserved_releases_unit(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(BUYER)
        self.c.cancel("claim-1")
        inv = self.inv()
        self.assertEqual((inv["available"], inv["held"]), (2, 0))
        self.assertEqual(self.claim()["status"], "CANCELLED")

    def test_cancel_fulfilled_reverts(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(SELLER)
        self.c.fulfill("claim-1")
        stub.set_sender(BUYER)
        with self.assertRaises(UserError):
            self.c.cancel("claim-1")

    def test_cancel_by_third_party_reverts(self):
        self.file()
        stub.set_sender(THIRD)
        with self.assertRaises(UserError):
            self.c.cancel("claim-1")

    def test_stats_and_conservation_after_full_flow(self):
        self.file(); self.adjudicate_eligible(); self.reserve()
        stub.set_sender(SELLER)
        self.c.fulfill("claim-1")
        stats = json.loads(self.c.get_stats())
        self.assertEqual(stats["claims_filed"], 1)
        self.assertEqual(stats["units_fulfilled"], 1)
        self.assertTrue(self.inv()["conserved"])


if __name__ == "__main__":
    unittest.main()
