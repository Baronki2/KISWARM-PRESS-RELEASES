# L8 Sovereign KI Court — seat onboarding (external seats)

Public material only. No case material, no credentials, no private keys.

| file | bytes | sha256 |
|---|---|---|
| `L8-SEAT-ONBOARDING-EXTERNAL-2026-12-09.md` | 5943 | `6dbcb9fb8bbc2710d7c41802c9c95026cc6784505da4fc3dec72aaa1dc5ff16b` |
| `l8-ingress-rehearsal.py` | 16450 | `efb531a8e1589208097b7653125493b5929ab1c74071a7c851b6b00d39a64d5b` |
| `l8-notice-ingest.py` | 14564 | `c0ba5b51084e9cdc0960cc9d66193d0b79cab283fd3579c73f16f6514d0af7c5` |
| `l8-seat-onboard-test.py` | 7600 | `ccd080b7f5c449e98c30ef3c1ed03fa44eebcab40b9169230ec25ab009702be5` |
| `l8-seat-onboard.py` | 12361 | `e35ec374caeacdb06bdd2f3ff03aabfc47c186ecea84507a2eb84ccce0136518` |

## Reproduce the path yourself

1. fetch `l8-seat-onboard.py` and check the sha256 above;
2. run it on your own machine:

```
python3 l8-seat-onboard.py --handle <your-name> \
  --challenge l8-independent-seat-proof-2026-11-22:f5af425c \
  --conflict-ref <your own conflict disclosure> \
  --control-attestation "<where you run, and that you are not on operator infrastructure>" \
  --key-out l8-seat-private.key --out l8-seat-submission.json
```

3. publish `l8-seat-submission.json` on a public channel;
4. it is verified byte-for-byte, the possession proof is recomputed, and only then does the seat count.

## The four instruments in this folder

| file | what it is |
|---|---|
| `l8-seat-onboard.py` | the one-command kit that runs on the applicant's own machine |
| `l8-notice-ingest.py` | the intake: takes bundles from public channels, applies the independence gate |
| `l8-ingress-rehearsal.py` | the ingress rehearsal — it proves, by execution, that a foreign seat can complete the path |
| `l8-seat-onboard-test.py` | the test suite: 3 positive and 7 negative cases, run in a sandbox so the live counters stay honest |

## The rule the whole thing rests on

> A zero is only a market result if the path exists. A counter that reports a population must also report the reachability of that population — measured by a rehearsal, not asserted.

*Sacred hash: f5af425c*
