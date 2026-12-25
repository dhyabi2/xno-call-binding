# Changelog

## Unreleased

- `docs/BINDING-STANDARD.md`: an order id is 22 to 128 characters of `A-Z a-z 0-9 _ -`,
  matched exactly. New test vectors use a conforming order id (`ord_7Kq2xN9vLm4TfR8wZ3cBhY`);
  the `order-0001` vectors stay as hash vectors and are marked as not conforming.
  `tests/test_options.py::test_docs_vectors_and_order_id_format` pins both.

## 0.2.1

Version bumped to 0.2.1 (`pyproject.toml`, `xno_call_binding.__version__`): the README's
`python -m xno_call_binding.check` line needs this release, which 0.2.0 does not carry.

- `tests/test_check.py::InstalledWheel` also builds the wheel with the venv's base interpreter
  and its setuptools when the tests run in a venv holding only pytest and no setuptools>=70.1
  wheel is on the machine (offline, non-root); it still fails if no way builds the wheel.

- `tests/golden/delivery_fails.out` pins the check's 8940 output bytes; `tests/test_check.py`
  compares the packaged module's output with it, so a changed price or case goes red.

- Added `examples/delivery_fails.py` and `tests/test_delivery_fails.py`: settlement and delivery
  judged separately (payment matches but content fails its sha256, no content, content matches,
  duplicate payment), each field labelled with its provenance. No library change.
- Moved that check into the package (`xno_call_binding/delivery_fails.py`) and added
  `python3 -m xno_call_binding.check delivery-fails` (and `--list`), so the installed wheel runs it
  with no checkout; `examples/delivery_fails.py` now runs the packaged module and prints the same
  bytes. `tests/test_check.py` runs it from an empty directory with only the package on the path.

## 0.2.0

First PyPI release: `pip install xno-call-binding==0.2.0`.

### Changed (breaking: import path)

- The eight top-level modules (`binding_options`, `call_binding`, `four_check`, `presigned_send`,
  `quote_service`, `usd_quote`, `finality_facts`, `ap2_nano_mandate`) moved into one package,
  `xno_call_binding`. `import call_binding` is now `from xno_call_binding import call_binding`
  (or `from xno_call_binding.call_binding import QuoteLedger, derive_quote_id`); the same holds for
  every other module. No top-level shim modules are installed.
- The command-line helpers run as `python3 -m xno_call_binding.<module>` (for example
  `python3 -m xno_call_binding.finality_facts HASH`).
- `xno_call_binding.__version__` is `"0.2.0"`; the package re-exports `QuoteLedger`,
  `derive_quote_id`, `bound_amount`, `amount_tail`, `tail_of_amount`, `BindingError`,
  `check_presigned`, `verify_signature`, `QuoteService` and `usd_quote_id`.
- The sdist carries `tests/`, `docs/`, `examples/` and `e2e_check.py`, so the tests run inside it.
- Behaviour is unchanged: everything under 0.1.0 below ships as-is.

## 0.1.0 (never published to PyPI)

Every change below refuses more than before or makes a documented feature work; none credits a
payment that was refused before, except the two named under "Now works".

### Security

- A payment could be credited twice: a `raw=false` receive was keyed by its own hash, so after its
  quote's tail was released a later quote holding the same tail (a buyer can grind a quote_id for
  any tail) could be credited with the buyer's send of the same payment. A receive is now keyed by
  the send it pockets and must name it (its `link`, or `source_hash=`); a receive that names no
  send is `inconclusive`. Every credited payment stays remembered for the life of the ledger.
- No lower bound on block time: a block dated before its quote existed was credited.
  `QuoteLedger.open_quote` stores `opened_at` (default: the ledger's `clock`, `time.time`;
  `QuoteService` passes `quoted_at`) and a block dated earlier is the new verdict
  `refusable_early`, never credited.
- A replay of someone else's payment returned `matched` carrying the victim's quote_id.
  `QuoteLedger.credit` and `QuoteService.settle` take `quote_id=`; a block that belongs, or would be
  attributed, to another quote returns the new verdict `refusable_other_quote` (without naming
  that quote).

### Now works

- `credit(source=)` with a real `block_info` reply (which has no `hash` key): pass
  `source_hash=` the send's hash. A hashless source without `source_hash=` stays `inconclusive`.
- `four_check.ledger` / `signature_check` and `finality_facts.facts` treat the legacy `xrb_`
  prefix as the same account as `nano_` (it was a wrong `fail`, never a false pass).

### Docs

- `BINDING-STANDARD.md` no longer says the claim "survives a restart": `QuoteLedger` is in memory
  and its replay protection holds only for the life of the object unless the caller persists it.
  The "same block claimed for another order" row now says `refusable_other_quote`.
- README and `QUOTE-SERVICE.md` describe `opened_at`, `source_hash=`, `quote_id=` and the two new
  verdicts.

### Tests

- `tests/test_attack_regressions.py`: the review-1114 attack scenarios (pre-quote payment, ground
  tail after release, replay for another quote, `source=` from real `block_info`), all now failing
  closed. Every node reply in the suite is mocked; nothing is signed or sent.
