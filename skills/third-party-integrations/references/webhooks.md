# Webhooks and Order State

Detail of the webhook section of [`third-party-integrations`](../SKILL.md). Read it when implementing or reviewing a webhook, an order transition, a ledger or an expiry sweep.

## Transitions return one of three states
Writing `UPDATE orders SET status = 'paid' WHERE id = ? AND status = 'pending'` and treating "0 rows" as "already paid" hides the case where the order was in an unexpected state (e.g. `expired` by the sweep) — the money comes in and access never goes out.
- **Rule:** every transition returns one of three results: `transitioned` (grant), `already_paid` (benign idempotency, answer success) and `not_transitionable` (unexpected state: **alert and manual review queue**, never swallowed).

## Idempotency has two layers, and each needs its own test
| Layer | Catches | Does not catch |
|---|---|---|
| Primary key on the event id | the provider resending the **same** event | a second granting event with a **different** id |
| `UPDATE ... WHERE status = <expected>` | two concurrent granting events | — |

Testing only the first layer gives false coverage. The second is tested by firing both transitions in parallel **against the real database** and checking that exactly one wins; a test double proves nothing, because the guarantee comes from the database.

## The ledger entry describes the order, not the event received
Writing the raw webhook name (`payment_confirmed`, `payment_received`) into the ledger makes reports filtered by one label miss the sales that arrived through the other. The label belongs to the order (`order_paid`); the source event goes into metadata.

## Close by your own deadline, never by a provider event
- No webhook is the only way to close an order: expiry events can be late or never arrive. An application sweep closes open orders.
- The sweep window is **each order's** deadline (`expires_at < now()`), never a global age (`created_at > now() - N days`), which excludes long-term payment methods.
- The index follows the filtered column: a partial index on `created_at` stops helping when the filter moves to `expires_at`, and the degradation is silent — the sweep stays correct, just slow.
- An expired order can still be confirmed: a payment that clears after the deadline is a legitimate sale.

## Webhooks behind deployment protection
Previews or staging environments protected by a login wall answer **302** to the login page on every route, including `POST`. The provider counts 302 as a failure and, after N failures, pauses the queue.
- **Rule:** keep the webhook route outside session middleware; on a protected preview, use the hosting provider's bypass mechanism (usually a secret query parameter, since providers rarely allow custom headers). Treat that secret as a credential.

## Capturing real payloads
Without a captured fixture there is no honest schema, and documentation examples omit fields.
1. **Local tunnel, not a deploy** (a tunneling tool pointed at the dev server). Check **first** that the server is listening (`ss -ltn | grep :<port>`): a tunnel to a dead server returns 502 silently.
2. **Disposable capture route**, outside the real routes directory: reads the raw body, writes `.ndjson` **with the headers**, answers success.
3. **Your own webhook at the provider**, separate from the team's, subscribed to every event at once.
4. **Check for PII while the payload is still in memory**, before writing. Never write first and clean later.
5. **No public collectors** (request-bin style sites): the unseen payload may carry the buyer's personal data.
6. **Tear down at the end:** delete the webhook, remove the route, stop the tunnel and the server — killing the port owner **by PID**, not by process name.

---

### Related Documentation

- [SKILL.md](../SKILL.md) - Integration principles and rules

---

**Documentation updated on: 26/11/2026**
