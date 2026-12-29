# Index — reserve and owner count (2026-12-27)

Pinned upstream commit: `0085a1ff885d6a446369cf73a4430f75af22be55`.

| File | Contents |
| --- | --- |
| `REPORT.md` | Reserve schedule, owner-count funnel and clamping, `xrpLiquid`, sandbox maxima, fee-object loading, strict vs grace creation checks; limitations. |
| `harness/model.py` | Synthetic standard-library model, 59 cases. Does not execute postfiatd. |
| `logs/harness.log` | Unedited harness stdout: 59 PASS lines, `passed 59/59`, full digest. |
| `logs/harness.json` | Unedited harness JSON summary with per-case actual/expected. |
| `scripts/verify-upstream-pin.sh` | SHA-256 digests of 14 cited upstream files + 26 anchor-line checks. Invoke via `bash`. |
| `clean-clone-transcript.txt` | Clean-copy rerun: byte-identical logs, manifest OK, tamper exit 1. |
| `MANIFEST.sha256` | Digests of the other 7 files in this directory. |

Harness result: passed 59/59, digest (SHA-256)
`9ff671cc34e14b430a7318306d4cc62c0ecbf0e48acf257f94bb998aac8cccbe`.

Key upstream anchors: `Fees.h:49` (`accountReserve`), `Config.h:72`
/ `:75` (defaults), `View.cpp:659` (`confineOwnerCount`), `:697`
(`xrpLiquid`), `:1111` (`adjustOwnerCount`), `:1494` / `:1589`
(strict / grace checks), `PaymentSandbox.cpp:88` / `:222`,
`Ledger.cpp:639` / `:692`, `SetTrust.cpp:404`,
`CreateTicket.cpp:86`, `SetSignerList.cpp:369`, `Payment.cpp:642`.
