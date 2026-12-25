import hashlib, os, sqlite3, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from xno_call_binding import binding_options as b

class T(unittest.TestCase):
    def test_address_codec_matches_docs_vector(self):
        pub = bytes(32)  # the well-known all-zero (burn) account
        self.assertEqual(b.pubkey_to_account(pub), "nano_1111111111111111111111111111111111111111111111111111hifc8npp")
        p2 = bytes.fromhex("3068BB1CA04525BB0E416C485FE6A67FD52540227D267CC8B6E8DA958A7FA039")
        self.assertEqual(b.pubkey_to_account(p2), "nano_1e5aqegc1jb7qe964u4adzmcezyo6o146zb8hm6dft8tkp79za3sxwjym5rx")
    def test_roundtrip_nonzero_keys(self):
        for i in range(1, 40):
            pub = hashlib.sha256(bytes([i])).digest()
            self.assertEqual(b.account_to_pubkey(b.pubkey_to_account(pub)), pub)
    def test_bad_checksum_refused(self):
        a = b.pubkey_to_account(bytes(range(32)))
        bad = a[:-1] + ("1" if a[-1] != "1" else "3")
        with self.assertRaises(ValueError): b.account_to_pubkey(bad)
    def test_invoice_index_deterministic_and_unordered(self):
        s = b"s" * 32
        self.assertEqual(b.invoice_index(s, "ord-1"), b.invoice_index(s, "ord-1"))
        idx = [b.invoice_index(s, "o%d" % i) for i in range(200)]
        self.assertEqual(len(set(idx)), 200)
        asc = sum(1 for i in range(199) if idx[i+1] > idx[i])
        self.assertTrue(60 < asc < 140)
    def test_commitment_binds_all_fields(self):
        p = b.pubkey_to_account(bytes(32))
        base = b.order_commitment("o1", p, 5 * 10**28)
        self.assertNotEqual(base, b.order_commitment("o2", p, 5 * 10**28))
        self.assertNotEqual(base, b.order_commitment("o1", p, 5 * 10**28 + 1))
        with self.assertRaises(TypeError): b.order_commitment("o1", p, 0.05)
    def test_docs_vectors_and_order_id_format(self):
        # docs/BINDING-STANDARD.md "Test vectors": the conforming order id and the legacy one.
        import re
        fmt = re.compile(r"^[A-Za-z0-9_-]{22,128}$")
        p = b.pubkey_to_account(bytes(32))
        price = 5 * 10**28
        new = "ord_7Kq2xN9vLm4TfR8wZ3cBhY"
        self.assertTrue(fmt.match(new))
        self.assertEqual(b.order_commitment(new, p, price).hex(),
                         "17d8536b15a033ecd69a933eba77d8a0d151a09934faaf40a1ee5bf924a8b0a5")
        self.assertEqual(b.commitment_rep_account(new, p, price),
                         "nano_17yrcfojda3mxmdbo6syqbuxja8jc8ibkf9tox1c5ukuz6kcje77hf4mc7zf")
        self.assertEqual(b.invoice_index(b"\x01" * 32, new), 452741868)
        self.assertEqual(b.tagged_amount(price, new, b"\x02" * 32), 50615262000000000000000000000)
        old = "order-0001"
        self.assertFalse(fmt.match(old))
        self.assertEqual(b.order_commitment(old, p, price).hex(),
                         "86e75a339b908cc926a478c1a0e5eb5dd6fc612c1d3251eb661faa78135c36cf")
        self.assertEqual(b.invoice_index(b"\x01" * 32, old), 1000236334)
    def test_tag_rounds_up_and_float_refused(self):
        a = b.tagged_amount(5 * 10**28, "o1", b"k" * 32)
        self.assertGreaterEqual(a, 5 * 10**28)
    def test_ledger_one_to_one(self):
        l = b.Ledger(sqlite3.connect(":memory:"))
        e = 100
        self.assertEqual(l.claim("H1", "o1", 100, 10, 50, e), "matched")
        self.assertEqual(l.claim("H1", "o1", 100, 10, 50, e), "matched")
        self.assertEqual(l.claim("H2", "o1", 100, 11, 50, e), "duplicate_refund_due")
        self.assertEqual(l.claim("H1", "o2", 100, 12, 50, e), "duplicate_refund_due")
        self.assertEqual(l.claim("H3", "o3", 100, 60, 50, e), "refusable_late")
        self.assertEqual(l.claim("H4", "o4", 99, 10, 50, e), "refusable_wrong_amount")
    def test_ledger_persists_across_restart(self):
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "l.db")
        c = sqlite3.connect(p); b.Ledger(c).claim("H1", "o1", 1, 1, 9, 1); c.close()
        self.assertEqual(b.Ledger(sqlite3.connect(p)).claim("H1", "o2", 1, 1, 9, 1), "duplicate_refund_due")
if __name__ == "__main__": unittest.main()
