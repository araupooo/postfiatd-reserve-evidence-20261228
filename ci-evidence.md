# CI evidence

## Local record (2026-12-27)

- Harness: `python3 evidence/2026-12-27-reserve/harness/model.py
  evidence/2026-12-27-reserve/logs/harness.json` — passed 59/59,
  exit 0. Full digest (SHA-256):
  `9ff671cc34e14b430a7318306d4cc62c0ecbf0e48acf257f94bb998aac8cccbe`.
  Unedited output: `evidence/2026-12-27-reserve/logs/harness.log`
  and `logs/harness.json`. Synthetic model; does not execute
  postfiatd.
- Upstream pin: `bash
  evidence/2026-12-27-reserve/scripts/verify-upstream-pin.sh
  <pinned-upstream-checkout>` against commit
  `0085a1ff885d6a446369cf73a4430f75af22be55` — all 14 file digests OK and
  26 anchor lines OK, exit 0 (`PIN VERIFICATION PASSED`). The script
  is invoked via `bash` because a web upload may drop the executable
  bit.
- Manifest: `sha256sum -c MANIFEST.sha256` in
  `evidence/2026-12-27-reserve` — all 7 files OK, exit 0, in the
  working tree and in a clean copy.
- Tamper: one byte appended to a copy of `REPORT.md`; `sha256sum -c
  MANIFEST.sha256` reported `REPORT.md: FAILED` and exited 1, as
  required.
- Clean copy: `diff -r` against the pack was empty (byte-identical),
  the harness reran with exit 0 and output byte-identical to the
  recorded logs, and the manifest check passed (see
  `evidence/2026-12-27-reserve/clean-clone-transcript.txt`).
- Workflow YAML parses cleanly locally; hosted execution is still
  pending (placeholder below). In hosted CI the pin step runs the
  script via `bash` with `UPSTREAM_DIR` taken from repository
  variables; with no upstream checkout supplied the script prints
  `PIN-SKIP` and exits 0, so hosted pin verification requires that
  variable to point at a checkout of the pinned commit.

## Hosted CI

Placeholder: hosted workflow runs (`.github/workflows/ci.yml`,
`.github/workflows/tamper-abort.yml`) have not been executed yet; no
hosted run URL or status is claimed here. The workflows rerun the
harness with byte-identical output and full-digest assertions, check
the manifest, verify tamper detection, invoke the upstream pin
script via `bash`, and rerun from a clean copy.
