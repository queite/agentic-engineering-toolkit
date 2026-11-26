# Checklist of the 6 Categories

What to look for in each category of the [`security-auditor`](../SKILL.md), adapted to the stack detected in step 0.

## 1. Unlocked database (tenant / owner isolation)
- **Backend-as-a-service or databases with row-level security:** tables without row-level policies enabled, or permissive policies (`USING (true)`) granting public read/write on customer data.
- **APIs over a traditional database:** list, search, aggregation, report and export queries that do not filter by the authenticated user or by the organization/workspace/tenant they belong to.
- **Action:** first identify **which** isolation mechanism the project uses (row-level policies, tenant middleware, manual `user_id` / `tenant_id` filter) and point out where it is missing, forgotten or broken.

## 2. Permission defined in the browser (client-side enforcement)
- Privileged operations (admin panel, settings, user management, critical writes) where the frontend hides buttons or pages by role (`isAdmin`, `canEdit`, `role`) but the backend does **not** run the equivalent check in the handler.
- **Action:** match every frontend role gate with its endpoint and confirm the backend validates permission and role on every sensitive route.

## 3. IDOR (insecure direct object references)
- Routes that fetch, update or delete an object by its ID (path parameter, query string or JSON body) without checking that the resource belongs to the calling user or organization.
- **Action:** go systematically through **every** backend route handler (controllers, server actions, serverless functions, REST/GraphQL routes), not a sample.

## 4. Exposed keys and hardcoded secrets
- API keys, service tokens, database passwords, signing secrets (JWT secrets, webhook signing keys), private keys and default credentials embedded in source, configs, `docker-compose`, charts, CI, scripts and docs.
- **Defaults deserve special attention:** public defaults that become real secrets in production when the environment variable is missing (e.g. `${JWT_SECRET:-secret123}`), and no startup validation that refuses to boot with the default.
- **Action:** also check the git history for committed secrets, and the bundles/variables exposed to the client (public env prefixes leaking service credentials).

## 5. Untreated input (XSS, injection and SSRF)
- **Frontend:** unsafe `innerHTML` and its framework equivalents (`dangerouslySetInnerHTML`, `v-html`, `[innerHTML]`), rendering third-party Markdown/HTML without a sanitizer, user-controlled URLs in `href` or `src` (`javascript:`), and `eval()` or `new Function()`.
- **Backend (XSS and templates):** user input interpolated into transactional email HTML, server-rendered templates or responses without contextual escaping.
- **Backend (query and command injection):** user input concatenated or interpolated into raw SQL (`db.query("... " + id)`, unsafe raw-query helpers, f-strings in cursors), into NoSQL filters (operators such as `$where`, `$ne` coming from the body), into shell commands (`exec`, `child_process`, `os.system`) or file paths (`../` traversal). **All external input reaches the database through parameterized queries or the ORM — never through string concatenation.**
- **Backend (input validation):** endpoints that consume `body`, `query` or `params` without schema validation (Zod, Yup, Pydantic, class-validator...) before use — including mass assignment, where the whole payload goes into a `create`/`update` and the client can write privileged fields (`role`, `is_admin`, `tenant_id`, `price`).
- **Backend (SSRF):** outgoing HTTP calls whose URL/endpoint comes from external input (user-provided webhooks, image/link preview proxies, URL-based integrations) without a strict domain allowlist or without blocking loopback (`127.0.0.1`, `localhost`), private ranges (RFC 1918) and cloud metadata services (`169.254.169.254`).
- **Action:** check that a trusted sanitizer is present and used at rendering sinks, trace every query/command sink back to its data source to confirm parameterization, and confirm that outgoing requests with user-controlled parameters validate scheme (HTTPS only), resolve DNS while blocking private/metadata addresses, and use a destination allowlist.

## 6. Authentication, session and insecure configuration
- **Token validation:** JWTs decoded without verifying the signature (`decode` instead of `verify`), accepting `alg: none` or an algorithm taken from the token itself, and no check of expiry (`exp`), issuer (`iss`) or audience (`aud`).
- **Credentials stored in the client:** session tokens, refresh tokens or sensitive data in `localStorage`/`sessionStorage` (readable by any XSS) instead of `httpOnly` + `Secure` + `SameSite` cookies.
- **Cryptographic failures:** passwords hashed weakly or without salt (MD5, SHA-1, plain SHA-256 instead of bcrypt/argon2/scrypt), secret comparison without a constant-time function, sensitive data stored in clear text and traffic without mandatory TLS.
- **No rate limiting:** login, password reset, OTP/email sending, expensive search endpoints and webhooks without per-IP/per-user limits — enabling brute force and account enumeration (responses that distinguish "user does not exist" from "wrong password").
- **Webhook integrity:** endpoints receiving third-party callbacks (payment providers, source hosting, gateways) without verifying the payload's HMAC signature, relying only on the URL being unknown.
- **Exposed configuration:** CORS with `origin: *` or automatic origin reflection on authenticated routes, debug mode/stack traces in production, storage buckets public by default, introspection endpoints (GraphQL introspection, `/metrics`, `/debug`) without authentication.
- **Unsafe logging:** tokens, passwords, keys, PII or full payloads written to logs, the console or observability services.
- **Action:** find the authentication middleware and the central point that issues/validates sessions, and check every item above there. Where there is no central point, flag the dispersion as a structural risk.

---

### Related Documentation

- [SKILL.md](../SKILL.md) - security-auditor protocol
- [report-template.md](./report-template.md) - Report format

---

**Documentation updated on: 26/11/2026**
