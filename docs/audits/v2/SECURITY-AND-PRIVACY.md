# CISO / Security Engineer — non-destructive review

Date: 2026-12-14. Scope: repository/configuration inspection, dependency advisory lookup and local read-only browser observation. No production exploit attempts, submissions, account creation, database writes or destructive tests were performed. **This is not a penetration-test certificate.**

## Priority findings

See `risk-register.csv` for IDs, responsible specialist roles and acceptance criteria. Priorities are remediation ordering, not assertions of successful exploitation.

### Dependency advisory: R04

`npm audit --package-lock-only --json --prefix functions` reports one high-severity vulnerable transitive package, `websocket-driver`, covering two denial-of-service advisories:

- GHSA-mxfr-rg9v-vp3c: server crash on specially structured client data.
- GHSA-pgmr-8h6h-x8vv: memory exhaustion after a close frame.

The reported affected range is below 0.8.3 and the package manager reports a fix available. The actual function is a Firestore trigger, not an exposed custom WebSocket server; reachability and production dependency version must be investigated before claiming exploitable production exposure. No automated `npm audit fix`, lockfile update, install into the repo, or deploy was performed. Root lockfile advisory scan reported zero known findings at scan time; that is not proof of safety.

### Review abuse / authorization: R06

Positive controls in `firestore.rules`:

- Public clients cannot write `publishedReviews`, `toolReviewStats` or internal event records.
- Submissions require authentication, allowed fields, pending status, integer 1–5 rating, valid slug shape, length limits and a server timestamp.
- Public review reads require published status; review submissions cannot be read/updated/deleted by public clients.

Gaps:

- The browser signs in anonymously. Authentication does not establish purchaser identity, product usage or even a durable human identity.
- Submission documents do not store the submitter's UID, usage proof, conflict disclosure or revision lineage under the current allowed-field contract.
- Rule-level checks do not establish that a submitted slug is a real catalogue product; client-side allowlists can be bypassed.
- No server-side rate limit, duplicate suppression, fraud pipeline or moderation RBAC interface was demonstrated.
- Admin SDK operations bypass these client rules. Production IAM and privileged moderation access were not verified.

Next-stage tests should use Firebase emulators: unauthenticated writes, malformed data, unknown slug, spam/retry behavior, roles, published aggregate consistency, duplicate events, deletions and migration identity. Do not change production rules or publish reviews as part of an audit.

### Headers and third-party execution: R11

`vercel.json` provides nosniff, referrer, frame and permissions policies, but no CSP/HSTS entries. Ignored `_headers` has a different CSP with unsafe-inline/unsafe-eval and lacks Firebase endpoints that optional remote reviews require. Effective production headers and platform defaults remain unverified. Design a tested report-only CSP first; copying the alternate-host configuration could break functionality.

### Privacy and analytics: R10

Actual HTML includes direct GA4 initialization. `assets/measure.js` describes an inactive-by-default configuration and says no analytics ID ships, while `data/site.json` contains a real GA4 identifier. Analytics property IDs are public configuration, not secrets, but the documentation/behavior mismatch matters.

The event taxonomy includes raw query fields and the optional beacon payload includes referrer/page context. A privacy-reviewed event contract should prohibit sending review content, personal messages and sensitive free-text search content by default. Consent/lawful-basis behavior, retention, processor agreements, subject rights, localStorage retention and regional requirements have not been established by this inspection. This is a governance gap, not a legal compliance determination.

### CI and supply chain

- GitHub Actions include write-capable catalogue and content patch jobs. One job executes base64-encoded Python and pushes changes; its logic should be made reviewable and subjected to standard PR checks in an approved change.
- The Junie action accepts mention-triggered events and has write permissions. Upstream action authorization behavior and repository settings were not verified; do not claim any commenter can exploit it. Confirm trusted-actor gating and pin/review third-party actions.
- Direct workflow push paths should not substitute for editorial approval, artifact validation or protected releases.
- No repository secret values are reproduced in this audit. Presence of example Firebase config or a public analytics identifier is not itself secret exposure. A specialized full-history secret scan and credential-rotation inventory remain pending.

## Coverage and limits

| Surface | Checked | Remaining evidence required |
|---|---|---|
| Authentication | Firebase anonymous sign-in code | Actual providers, sessions, admin access and abuse settings |
| Authorization | Firestore rule text and admin trigger boundaries | Emulator adversarial tests, deployed rules/IAM parity |
| Injection / XSS | Dynamic HTML use and escaping patterns examined; no exploit attempted | Systematic taint analysis and malicious-input regression cases |
| CSRF | No custom cookie-auth HTTP API identified | Reassess when privileged web/admin endpoints exist |
| Upload safety | No public upload pipeline established | Storage rules, malware controls if uploads are introduced |
| Dependencies | Root/functions lockfile advisory scans | Installed/deployed tree, transitive reachability, ongoing monitoring |
| Session security | Anonymous auth/localStorage flow inspected | Admin session lifecycle and recovery model |
| Backups / recovery | No verifiable runbook or restore evidence supplied | Owner-provided policy, encrypted backup/restore exercise |
| Live network headers | Repository policies compared | Read-only effective response capture under approved scope |
| Private data | Not exported or included in artifacts | Data inventory, retention/deletion and permissions review |

## Release security gate

No broad “secure” claim is warranted. Before a major release: triage the known advisory; prove Firebase rule/IAM behavior in a safe environment; verify deployment configuration and effective headers; establish attributable moderation and abuse controls before marketing verified reviews; review privacy/event behavior; document recovery and accountable ownership. Critical newly discovered issues must stop release rather than be hidden by aggregate test counts.
