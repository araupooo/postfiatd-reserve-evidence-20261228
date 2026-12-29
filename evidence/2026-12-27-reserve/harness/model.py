#!/usr/bin/env python3
"""Synthetic model of postfiatd reserve and owner count.

Standard library only. This harness does NOT execute postfiatd; it
re-implements, in miniature, the arithmetic and branching read from the
pinned upstream sources cited in ../REPORT.md, and checks hand-derived
expectations against that model. Amounts are integer drops.
"""
import hashlib
import json
import sys

U32_MAX = 2**32 - 1
BASE = 10_000_000       # Config.h:72 account_reserve default, drops
INC = 2_000_000         # Config.h:75 owner_reserve default, drops


def account_reserve(base, increment, owner_count):
    """Fees.h:49-52: reserve + ownerCount * increment."""
    return base + owner_count * increment


def confine_owner_count(current, adjustment):
    """View.cpp:659-695: clamp instead of wrapping uint32."""
    if adjustment > 0:
        if current + adjustment > U32_MAX:
            return U32_MAX
        return current + adjustment
    if adjustment < 0 and -adjustment > current:
        return 0
    return current + adjustment


def xrp_liquid(balance, owner_count, adj=0, pseudo=False, exists=True,
               base=BASE, increment=INC):
    """View.cpp:697-733 xrpLiquid (balanceHook identity here)."""
    if not exists:
        return 0
    count = confine_owner_count(owner_count, adj)
    reserve = 0 if pseudo else account_reserve(base, increment, count)
    return 0 if balance < reserve else balance - reserve


def adjust_owner_count(current, amount):
    """View.cpp:1111-1126; None models a null SLE (early return)."""
    if current is None:
        return None
    return confine_owner_count(current, amount)


class Deferred:
    """PaymentSandbox.cpp:88-110,157-166,222-251 owner-count table."""

    def __init__(self):
        self.counts = {}

    def record(self, cur, nxt):
        v = max(cur, nxt)
        self.counts["a"] = max(v, self.counts.get("a", v))

    def hook(self, count, layers=()):
        result = count
        for layer in (self,) + tuple(layers):
            if "a" in layer.counts:
                result = max(result, layer.counts["a"])
        return result

    def apply_to(self, other):
        for v in self.counts.values():
            other.counts["a"] = max(v, other.counts.get("a", v))


def deferred_case(records, hook_count):
    d = Deferred()
    for cur, nxt in records:
        d.record(cur, nxt)
    return d.hook(hook_count)


def deferred_merge(existing, incoming, hook_count):
    dst, src = Deferred(), Deferred()
    dst.record(existing, existing)
    src.record(incoming, incoming)
    src.apply_to(dst)
    return dst.hook(hook_count)


def strict_create(prior, owner_count, base=BASE, increment=INC):
    """e.g. View.cpp:1493-1495: prior < reserve(owner+1) fails."""
    return prior >= account_reserve(base, increment, owner_count + 1)


def grace_create(prior, owner_count, base=BASE, increment=INC):
    """SetTrust.cpp:404-406 / View.cpp:1589-1594 / AMMWithdraw.cpp:598-603:
    reserveCreate is zero while ownerCount < 2."""
    required = 0 if owner_count < 2 else account_reserve(
        base, increment, owner_count + 1)
    return prior >= required


def multi_create(prior, owner_count, added, base=BASE, increment=INC):
    """CreateTicket.cpp:86-90 / SetSignerList.cpp:369-376."""
    return prior >= account_reserve(base, increment, owner_count + added)


def payment_gate(prior, dst, fee, owner_count, base=BASE, increment=INC):
    """Payment.cpp:642-654: prior < dst + max(reserve, fee) fails."""
    reserve = account_reserve(base, increment, owner_count)
    return prior >= dst + max(reserve, fee)


def load_fees(old, new, xrp_fees_enabled):
    """Ledger.cpp:635-676: old/new fee fields are mutually exclusive;
    new fields require featureXRPFees. Returns (reserve, increment, ok)."""
    reserve = increment = 0
    ok = True
    if old is not None:
        reserve, increment = old
    if new is not None:
        reserve, increment = new
    if old is not None and new is not None:
        ok = False
    if new is not None and not xrp_fees_enabled:
        ok = False
    return (reserve, increment, ok)


def default_fees(reserve, increment, cfg_reserve=BASE, cfg_increment=INC):
    """Ledger.cpp:692-703: config fills only zero fields."""
    return (reserve or cfg_reserve, increment or cfg_increment)


CASES = [
    # Reserve schedule: Fees.h:49-52, defaults Config.h:72,75
    ("reserve_owner0_is_base", account_reserve(BASE, INC, 0), 10_000_000),
    ("reserve_owner1", account_reserve(BASE, INC, 1), 12_000_000),
    ("reserve_owner2", account_reserve(BASE, INC, 2), 14_000_000),
    ("reserve_owner5", account_reserve(BASE, INC, 5), 20_000_000),
    ("reserve_owner10", account_reserve(BASE, INC, 10), 30_000_000),
    ("reserve_zero_increment", account_reserve(1, 0, 9), 1),
    ("reserve_zero_base", account_reserve(0, 5, 3), 15),
    ("reserve_owner1000", account_reserve(BASE, INC, 1000), 2_010_000_000),
    # confineOwnerCount: View.cpp:659-695
    ("confine_plus1", confine_owner_count(5, 1), 6),
    ("confine_minus1", confine_owner_count(5, -1), 4),
    ("confine_underflow_to_zero", confine_owner_count(0, -1), 0),
    ("confine_large_negative_to_zero", confine_owner_count(2, -5), 0),
    ("confine_overflow_clamps_max", confine_owner_count(U32_MAX, 1), U32_MAX),
    ("confine_near_max_plus2_clamps", confine_owner_count(U32_MAX - 1, 2), U32_MAX),
    ("confine_zero_adjustment", confine_owner_count(5, 0), 5),
    ("confine_zero_zero", confine_owner_count(0, 0), 0),
    # xrpLiquid: View.cpp:697-733, balance 25 XRP unless noted
    ("liquid_owner0", xrp_liquid(25_000_000, 0), 15_000_000),
    ("liquid_owner5", xrp_liquid(25_000_000, 5), 5_000_000),
    ("liquid_below_reserve_is_zero", xrp_liquid(25_000_000, 10), 0),
    ("liquid_exactly_reserve_is_zero", xrp_liquid(14_000_000, 2), 0),
    ("liquid_pseudo_no_reserve", xrp_liquid(25_000_000, 5, pseudo=True), 25_000_000),
    ("liquid_missing_account_zero", xrp_liquid(25_000_000, 0, exists=False), 0),
    ("liquid_adj_plus1", xrp_liquid(25_000_000, 0, adj=1), 13_000_000),
    ("liquid_adj_minus1_frees", xrp_liquid(25_000_000, 1, adj=-1), 15_000_000),
    # adjustOwnerCount: View.cpp:1111-1126
    ("adjust_null_sle_noop", adjust_owner_count(None, 1), None),
    ("adjust_create_plus1", adjust_owner_count(0, 1), 1),
    ("adjust_delete_minus1", adjust_owner_count(1, -1), 0),
    ("adjust_ticket_batch_plus10", adjust_owner_count(3, 10), 13),
    ("adjust_pair_minus2", adjust_owner_count(5, -2), 3),
    ("adjust_overflow_clamps", adjust_owner_count(U32_MAX, 1), U32_MAX),
    # DeferredCredits / PaymentSandbox hooks
    ("sandbox_record_raise", deferred_case([(3, 4)], 3), 4),
    ("sandbox_record_delete_keeps_max", deferred_case([(4, 3)], 3), 4),
    ("sandbox_records_keep_max", deferred_case([(3, 7), (7, 4)], 4), 7),
    ("sandbox_hook_above_records", deferred_case([(2, 2)], 6), 6),
    ("sandbox_no_record_identity", deferred_case([], 6), 6),
    ("sandbox_apply_merge_max", deferred_merge(9, 5, 5), 9),
    # Strict vs grace (<2) creation checks
    ("strict_create_one_drop_short", strict_create(11_999_999, 0), False),
    ("strict_create_exact_reserve_passes", strict_create(12_000_000, 0), True),
    ("strict_create_owner1_short", strict_create(12_000_000, 1), False),
    ("grace_trustline_owner0_no_reserve", grace_create(0, 0), True),
    ("grace_trustline_owner1_no_reserve", grace_create(0, 1), True),
    ("grace_trustline_owner2_enforced_short", grace_create(15_999_999, 2), False),
    ("grace_trustline_owner2_exact_passes", grace_create(16_000_000, 2), True),
    ("grace_owner3_exact_passes", grace_create(18_000_000, 3), True),
    ("grace_mptoken_owner1_no_reserve", grace_create(0, 1), True),
    ("grace_mptoken_owner2_enforced", grace_create(10_000_000, 2), False),
    # Multi-item creation and payment gate
    ("ticket_batch_exact_passes", multi_create(20_000_000, 2, 3), True),
    ("ticket_batch_one_drop_short", multi_create(19_999_999, 2, 3), False),
    ("signer_list_one_exact_passes", multi_create(20_000_000, 4, 1), True),
    ("signer_list_three_short", multi_create(23_000_000, 4, 3), False),
    ("payment_gate_exact_passes", payment_gate(19_000_000, 5_000_000, 10, 2), True),
    ("payment_gate_one_drop_short", payment_gate(18_999_999, 5_000_000, 10, 2), False),
    ("payment_gate_fee_above_reserve", payment_gate(21_000_000, 1_000_000, 20_000_000, 2), True),
    # Fee-schedule loading and defaults: Ledger.cpp:635-703
    ("load_old_fields_only", load_fees((BASE, INC), None, False), (BASE, INC, True)),
    ("load_new_fields_with_amendment", load_fees(None, (1_000_000, 200_000), True), (1_000_000, 200_000, True)),
    ("load_old_and_new_rejected", load_fees((BASE, INC), (1, 2), True), (1, 2, False)),
    ("load_new_without_amendment_rejected", load_fees(None, (1, 2), False), (1, 2, False)),
    ("default_fees_fill_zero", default_fees(0, 0), (BASE, INC)),
    ("default_fees_keep_nonzero", default_fees(3, 4), (3, 4)),
]


def main():
    results = []
    for name, actual, expected in CASES:
        ok = actual == expected
        results.append({"name": name, "actual": actual,
                        "expected": expected, "pass": ok})
        print(f"{'PASS' if ok else 'FAIL'} {name} actual={actual!r} expected={expected!r}")
    passed = sum(1 for r in results if r["pass"])
    canonical = json.dumps(results, sort_keys=True, separators=(",", ":"),
                           default=str).encode()
    digest = hashlib.sha256(canonical).hexdigest()
    summary = {
        "model": "synthetic; does not execute postfiatd",
        "passed": passed,
        "total": len(results),
        "digest_sha256": digest,
        "cases": results,
    }
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2, sort_keys=True, default=str)
            fh.write("\n")
    print(f"passed {passed}/{len(results)}")
    print(f"digest_sha256 {digest}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
