# CANONICAL CHAIN INDEX

The single index for the whole evidence chain.

`EVIDENCE-CHAIN-CANONICAL.json` lives at the vault root
(`/home/sah/.config/sah-vault/EVIDENCE-CHAIN-CANONICAL.json`) and on GitHub at
`Baronki2/KISWARM-PRESS-RELEASES/EVIDENCE-CHAIN-CANONICAL.json`.

It lists every file in this directory with the SHA-256 of the file **as it exists
on disk**. Re-computing the hash must reproduce the value.

This index is deliberately NOT stored inside this directory: an index that
contains its own hash cannot be verified against itself.

The two older views remain as historical records:
- `MANIFEST.md` — the running table, appended by hand and by the mail extractor
- `EVIDENCE-BYTES-MANIFEST.md` — the content-addressed view used by the
  remote re-fetch check

Both are subsets of the canonical index. Where they disagree with it, the
canonical index is right.

Sacred hash: f5af425c
