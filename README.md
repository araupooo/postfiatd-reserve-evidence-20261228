# postfiatd reserve and owner count

Technical notes and a synthetic model of the account reserve in
postfiatd at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`:

- **Reserve schedule**: `accountReserve(ownerCount) = reserve +
  ownerCount * increment` (`Fees.h:49-52`); defaults 10 XRP base +
  2 XRP per owned object, live values from the ledger fee object.
- **Owner count**: every reserve-bearing creation/deletion adjusts
  `sfOwnerCount` through `adjustOwnerCount`, clamped against uint32
  wrap by `confineOwnerCount`; sandbox counts are monotone maxima.
- **Reserve checks**: strict `reserve(ownerCount + 1)` pre-checks for
  most creations, a "<2 grace" (no enforcement) for trust lines and
  MPTokens, multi-item checks for tickets/signer lists, and the
  payment gate `dst + max(reserve, fee)`.

Contents:

- `evidence/2026-12-27-reserve/REPORT.md` — mechanism walk-through
  with `file:line` citations into the pinned upstream tree.
- `evidence/2026-12-27-reserve/harness/model.py` —
  standard-library-only synthetic model, 59 cases. It does not
  execute postfiatd.
- `evidence/2026-12-27-reserve/logs/` — unedited harness output
  (`harness.log`, `harness.json`). Result: passed 59/59, SHA-256
  digest `9ff671cc34e14b430a7318306d4cc62c0ecbf0e48acf257f94bb998aac8cccbe`.
- `evidence/2026-12-27-reserve/scripts/verify-upstream-pin.sh` —
  verifies 14 cited upstream files by SHA-256 and 26 anchor lines
  against a checkout of the pinned commit. Invoke it via `bash`
  (a web upload may drop the executable bit):
  `bash evidence/2026-12-27-reserve/scripts/verify-upstream-pin.sh <upstream-dir>`
- `evidence/2026-12-27-reserve/MANIFEST.sha256` — digests of the 7
  other evidence files; `sha256sum -c MANIFEST.sha256` inside that
  directory.
- `evidence/2026-12-27-reserve/clean-clone-transcript.txt` —
  clean-copy rerun record with byte-identical output.
- `ci-evidence.md` — local verification record and hosted-CI status.
