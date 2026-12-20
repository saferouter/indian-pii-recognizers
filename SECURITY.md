# Security policy

## Reporting

Email **contact@saferouter.in** with a description, reproduction steps and the
affected version. Please do not open a public issue.

We aim to acknowledge within 3 business days and to ship a fix or mitigation
within 30 days for confirmed issues.

## Design commitments

- Detection is local and stateless: no match, text or derived value is stored.
- Shape-only classes have no check digit; over-matching is deliberate.
- The Presidio integration is optional and runs in your own environment.
