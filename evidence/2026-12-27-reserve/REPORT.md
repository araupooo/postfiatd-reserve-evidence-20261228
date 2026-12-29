# Reserve and owner count in postfiatd

Pinned upstream commit: `0085a1ff885d6a446369cf73a4430f75af22be55`.
All `file:line` citations are into that tree, verified by
`scripts/verify-upstream-pin.sh` (14 file digests, 26 anchor lines).
The harness in `harness/model.py` is a synthetic standard-library model;
it does not execute postfiatd. Amounts below are integer drops
(1 XRP = 1,000,000 drops).

## 1. Reserve schedule

`Fees` (`include/xrpl/protocol/Fees.h:32-52`) holds three drop amounts
for a ledger: `base` (reference tx cost), `reserve` (reserve base) and
`increment` (reserve increment). The whole schedule is one line:

```cpp
accountReserve(ownerCount) = reserve + ownerCount * increment   // Fees.h:49-52
```

So an account owning no reserve-bearing objects still locks the base;
each owned object adds exactly one increment, with no tiers, caps or
discounts in this function. Startup/voting defaults in `FeeSetup`
(`src/xrpld/core/Config.h:66-79`) are `account_reserve` = 10 XRP
(`Config.h:72`) and `owner_reserve` = 2 XRP (`Config.h:75`), giving
10 / 12 / 14 / 20 / 30 XRP at owner counts 0 / 1 / 2 / 5 / 10. Those
defaults are only a starting schedule: the live values come from the
ledger fee object (section 5) and can be voted to other values, so the
harness treats base and increment as parameters and also checks
degenerate schedules (zero increment, zero base).

The owner count itself is the `sfOwnerCount` UINT32 field on the
account root (`include/xrpl/protocol/detail/sfields.macro:79`).

## 2. Owner-count increments

Every creation/deletion of a reserve-bearing object adjusts the count
through one funnel, `adjustOwnerCount`
(`src/libxrpl/ledger/View.cpp:1111-1126`): a null SLE is a no-op, the
amount must be nonzero (assert), the new value is
`confineOwnerCount(current, amount, id, j)`, the sandbox hook is
notified with `(id, current, adjusted)`, then `sfOwnerCount` is stored
and the SLE marked updated. Typical deltas are +1/-1 (checks, trust
lines, credentials, escrows, MPToken issuance/holding), but multi-item
operations pass larger deltas through the same path: ticket batches
(`CreateTicket.cpp:138`, delta = ticket count), signer lists
(`SetSignerList.cpp:398`, delta = added owner count), and paired
objects at +/-2 (vault / loan-broker create and delete).

`confineOwnerCount` (`View.cpp:659-695`) prevents uint32 wrap under
error conditions instead of wrapping: a positive adjustment that would
overflow clamps to `uint32` max, a negative adjustment below zero
clamps to 0 (with a fatal log when an account id is supplied). The
harness checks both clamps, including `max-1 + 2`, plus the zero
adjustment that the funnel asserts against but the helper itself
passes through unchanged.

## 3. Liquid balance: xrpLiquid

`xrpLiquid` (`include/xrpl/ledger/View.h:395-406`,
`View.cpp:697-733`) returns spendable XRP: missing account -> 0;
otherwise `balance - accountReserve(ownerCount)`, floored at 0 when
the balance is below the reserve (never negative). Two details:

- Pseudo-accounts have no reserve requirement (`View.cpp:711-714`):
  their full balance is liquid regardless of owner count.
- The caller may pass `ownerCountAdj` to preview a pending creation
  (+1 raises the reserve before the object exists) or deletion (-1
  frees one increment); the adjusted count still goes through
  `confineOwnerCount` and the sandbox `ownerCountHook`.

## 4. Sandbox owner counts never shrink mid-payment

`PaymentSandbox` records owner-count changes in `DeferredCredits`
(`src/libxrpl/ledger/PaymentSandbox.cpp:88-110`): recording stores
`max(cur, next)`, re-recording keeps the maximum, merging layers
(`apply`, `PaymentSandbox.cpp:157-166`) also takes the maximum, and
`ownerCountHook` (`PaymentSandbox.cpp:222-233`) returns the maximum of
the ledger count and every sandbox layer. Consequence: deleting an
object inside a payment sandbox does not free its increment for later
reserve checks in the same sandbox — the count seen by checks is
monotone non-decreasing. `adjustOwnerCountHook`
(`PaymentSandbox.cpp:245-251`) is the write side called by the funnel
in section 2. The harness models record/merge/hook maxima directly.

## 5. Where the schedule comes from

Genesis writes the fee object from config
(`src/xrpld/app/ledger/Ledger.cpp:222-245`): with `featureXRPFees`,
amount fields `sfReserveBaseDrops` / `sfReserveIncrementDrops`
(`sfields.macro:276-277`); otherwise legacy UINT32
`sfReserveBase` / `sfReserveIncrement` (`sfields.macro:99-100`).
Loading a ledger (`Ledger.cpp:635-676`) reads both generations but
rejects a fee object mixing old and new fields, rejects new fields
before the amendment is enabled, and rejects non-native amounts in
the new fields. `defaultFees` (`Ledger.cpp:692-703`) then fills any
still-zero reserve/increment from config, leaving nonzero ledger
values untouched. Note the asymmetry: a ledger value of exactly zero
is indistinguishable from absent and gets replaced by the config
default, so a voted zero reserve cannot survive this path.

## 6. Reserve checks at creation

The dominant pattern is a strict pre-check against the post-creation
count: `priorBalance < accountReserve(ownerCount + 1)` fails, so
equality passes and one drop short fails. Examples: trust-line
creation via payment (`View.cpp:1492-1495`,
`tecNO_LINE_INSUF_RESERVE`), checks, escrows, DIDs, credentials,
deposit preauth, MPToken issuance, offers, payment channels and
permissioned domains (all `tecINSUFFICIENT_RESERVE`,
`src/libxrpl/protocol/TER.cpp:82`). Multi-item variants check
`accountReserve(ownerCount + added)` against the prior (pre-fee)
balance: tickets (`CreateTicket.cpp:83-90`) and signer lists
(`SetSignerList.cpp:369-376`), both explicitly allowing the fee itself
to dip into the reserve.

The exception is the "<2 grace": trust-line creation
(`SetTrust.cpp:386-406`), MPToken authorization
(`View.cpp:1583-1594`) and AMM-withdraw trust-line creation
(`AMMWithdraw.cpp:588-603`) set `reserveCreate = 0` while
`ownerCount < 2`, enforcing `accountReserve(ownerCount + 1)` only
from the third owned item on. The object still increments the owner
count, so the grace defers enforcement, it does not waive the
increment: an account can reach owner count 2 with a balance below
`accountReserve(2)`, after which `xrpLiquid` is 0 until funded.

Payments use the current count, not +1 (`Payment.cpp:638-654`): the
sender must cover `dstAmount + max(reserve, fee)` from the prior
balance, so a fee larger than the whole reserve replaces the reserve
term rather than adding to it.

## 7. Harness

`harness/model.py` (standard library only, synthetic, does not
execute postfiatd) checks 59 hand-derived cases: schedule values
including degenerate base/increment, confine clamps, `xrpLiquid`
(pseudo, missing, floored, adjusted), the adjust funnel (null SLE,
batch, pair, clamp), sandbox maxima, strict vs grace creation at the
exact boundary and one drop short, ticket/signer/payment gates, and
fee-object loading/defaults. Unedited output in `logs/harness.log`
and `logs/harness.json`: passed 59/59, SHA-256 digest
`9ff671cc34e14b430a7318306d4cc62c0ecbf0e48acf257f94bb998aac8cccbe`.

## 8. Limitations

- Synthetic model only: no postfiatd binary was built or run, and
  ledger-object creation paths are represented by their reserve
  arithmetic and branching, not by full transaction application.
- `balanceHook` is modelled as identity; deferred-credit balance
  adjustments interacting with reserve checks are out of scope here.
- Amendment gating beyond the fee-field generation check, and the
  fee-voting process that changes the schedule, are not modelled.
- Overflow of `reserve + ownerCount * increment` itself (drop-amount
  arithmetic) is not modelled; only owner-count wrap is clamped in
  the cited code.
