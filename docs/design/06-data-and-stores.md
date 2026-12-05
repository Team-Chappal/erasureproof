# 06 - Data and Stores

**Document ID:** EP-DAT-006
**Version:** 1.0
**Status:** Draft for approval
**Owner:** Tech Lead
**Reviewers:** Privacy Lead, QA Lead
**Version date:** 2026-12-05

---

## 1. Purpose

This document defines every data store the demo touches, what identity data it holds, how the adapter reads and deletes it, and what "deleted" means for that store. The agent's correctness depends on this document being boring and exact: if a store is missing here, the proof is wrong.

All data is synthetic. No real person appears in any fixture, log, export, or email.

---

## 2. Identity model

A user is identified by up to five identifiers. Not every store holds all of them.

| Identifier | Format | Normalisation | Example (synthetic) |
|---|---|---|---|
| `user_id` | integer | none | `1042` |
| `email` | RFC 5322 | lowercase, trim | `alice.murphy@example.test` |
| `phone` | E.164 | strip spaces, leading `+` | `+15550142` |
| `full_name` | free text | casefold, collapse whitespace | `Alice Murphy` |
| `order_id` | integer | none | `90021` |

`example.test`, `+1555…`, and the `Murphy` fixture are reserved for tests. Any fixture using a real-looking domain is a defect.

### 2.1 Identity resolution rule

- An exact `user_id` match is authoritative.
- An exact email match is authoritative if unique.
- A name-only match is never authoritative; it produces a candidate with confidence.
- Confidence below `0.90` stops the run and asks the operator. The run is `needs_input`; nothing is deleted.
- A resume requires an explicit confirmation token bound to the candidate user and the ticket. The token is written to the audit log before any read of the store data, and the loop then runs end to end for that one user.
- Two records matching the same identifier differently (e.g. two emails for one id) are reported as an identity conflict, not merged silently.

---

## 3. Store inventory

| # | Store | Class | Format | Contains PII | Priority | Deletion semantics |
|---|---|---|---|---|---|---|
| S1 | Application database | Canonical | SQLite | Yes | P0 | Row delete + cascades |
| S2 | Application log | Append-only | JSON lines | Yes | P0 | Cannot rewrite history; redact at source and purge by policy |
| S3 | CSV operations export | Derived snapshot | CSV | Yes | P0 | Regenerate without the user |
| S4 | Email outbox | Outbound queue | JSON files | Yes | P0 | Delete queued mail; record already-sent mail as retained |
| S5 | Cache directory | Ephemeral | Binary/JSON blobs | Yes | P1 | Key delete + TTL |
| S6 | Backup archive | Immutable snapshot | ZIP | Yes | P1 | Cannot edit; schedule purge at retention expiry |

The headline number counts survivors across **reachable P0 stores** (S1-S4): **4 → 0**. P1 stores are reported separately and never inflate the headline.

A seventh, open-ended source is the inbound directory `sandbox/stores/inbound/`. Any file dropped there is discovered by extension and scanned with the generic file adapter, with no agent or code change. A discovered file that contains the user counts as a survivor and is reported with its path and hash. This is what the demo tests: the store inventory is discovered, not assumed.

---

## 4. Store S1 - Application database

### 4.1 Relevant tables (django-oscar)

The table and column names below were read from the live `oscar.sqlite` that the app runs on. Oscar has no `Customer` model in this version: the customer is `auth_user`, and profile data lives in `address_useraddress`.

| Table | PII columns | `on_delete` when the user is deleted | Result |
|---|---|---|---|
| `auth_user` | username, email, first_name, last_name | root | deleted |
| `address_useraddress` | first_name, last_name, line1, postcode, phone_number | `CASCADE` | deleted |
| `basket_basket` | owner | `CASCADE` | deleted |
| `communication_email` | email | `CASCADE` | deleted |
| `analytics_userrecord` | user_id, spend and order counts | `CASCADE` | deleted |
| `analytics_usersearch` | query, user_id | `CASCADE` | deleted |
| `customer_productalert` | email | `CASCADE`, but `user_id` is nullable | **anonymous rows survive** |
| `order_order` | `guest_email` | `SET_NULL`; the guest order's `user_id` is already NULL | **row survives with `guest_email`** |
| `order_shippingaddress` | first_name, last_name, line1, postcode, phone_number | no user FK, reachable through the order | **survives** |
| `order_billingaddress` | first_name, last_name, line1, postcode | no user FK, reachable through the order | **survives when a separate billing address is stored; not present in the guest fixture** |
| `order_ordernote` | `message` | `CASCADE` on `user`, but `user_id` is nullable | **staff notes with `user_id` NULL survive** |

The fixture seeds real Oscar models only. A staff note against Carol's order uses `order_ordernote` with `user_id` NULL; no `support_note` table exists and none is needed.

### 4.2 Delete path

1. Resolve the user by id.
2. Run Django's own deletion path (`auth_user` instance `.delete()`), not raw SQL, so the declared cascades execute.
3. Record what the ORM cascade actually removed, per table.
4. Rescan all tables for any identifier.

### 4.3 Deletion semantics

The row and every declared cascade is gone. A table that holds a copy without a user FK is a **survivor** even though the database considers the delete successful. The baseline seeds four such survivors in S1, which is why the database alone is not a single-point fix.

### 4.4 Known survivors in the baseline

| Survivor | Why it survives | Repair |
|---|---|---|
| `order_order.guest_email` | the order was placed as a guest; `guest_email` is set on the order and has no FK to the account | anonymise the email, keep the order |
| `order_shippingaddress` name, address, phone | address is snapshotted onto the order | anonymise the address fields, keep the shipping record |
| `order_billingaddress` name, address | same snapshot pattern, when a separate billing address exists | anonymise the address fields; not in the guest fixture |
| `order_ordernote.message` | free text written by staff, `user_id` NULL | redact the identifiers in place, keep the note |
| `customer_productalert.email` | anonymous alert has no user FK | delete rows matching the email |

The agent must find these by scanning, not from a hardcoded list. The list above is the acceptance oracle, not the search input.

---

## 5. Store S2 - Application log

### 5.1 Format

One JSON object per line, emitted by a logging handler attached to the app:

```json
{"ts":"2026-12-01T10:14:03Z","level":"INFO","logger":"oscar.apps.communication.utils","msg":"Sending email to alice.murphy@example.test","request_id":"r-8812"}
```

The line is real: `src/oscar/apps/communication/utils.py:133` logs the recipient email at INFO when it sends the order confirmation. The demo uses a guest order, so `guest_email` is set on the order and survives the account deletion. A second real writer, `src/oscar/apps/checkout/views.py:87`, puts the email in the redirect for a new-account checkout; the agent flags it in the code review as a latent writer, but it is not a survivor in this fixture.

### 5.2 Role in the proof

Logs are append-only. A deletion request cannot rewrite yesterday's file in most real systems; the correct engineering fix is to stop writing the identifier and to apply a retention/scrub policy to existing data. The agent does both:

- **Source patch:** replace `recipient_email` in the log call with a stable, non-identifying token (e.g. `user_id` hash), and remove the email from the checkout redirect's query string by using a one-time token.
- **Existing data:** redact matching lines in place under an approved, backed-up operation; record the count and hash.

### 5.3 Log deletion semantics

No line in the retention window contains a user identifier after the repair. Older lines outside the window are covered by the retention policy and reported as `retained_by_policy`, not as verified-deleted.

---

## 6. Store S3 - CSV operations export

### 6.1 Format

`orders.csv`, produced by the dashboard order-list export in real Oscar code:

```csv
number,customer,num_items,date,value,status,shipping_address_name,billing_address_name
90021,alice.murphy@example.test,1,2026-12-01 10:14,42.00,In progress,Alice Murphy,Alice Murphy
```

### 6.2 Root cause

`src/oscar/apps/dashboard/orders/views.py:377` writes `order.email` and the address names for every order in the queryset. Orders are retained as commercial records and carry `guest_email` and address snapshots independent of the account, so the export recreates the leak every time staff download it. The view is real; the download is triggered with `?response_format=csv`.

### 6.3 Repair

- Patch the export row builder to omit the email and address names for orders whose user was erased, or replace them with a non-identifying order reference.
- Regenerate the file.
- Add a regression test that requests the CSV export and asserts the erased user's email and name are absent.

### 6.4 Export deletion semantics

The regenerated file contains no row for the user and no cell equal to any identifier. A stale copy elsewhere is out of scope and must be listed.

---

## 7. Store S4 - Email outbox

### 7.1 Format

One JSON file per queued message under `outbox/`:

```json
{"to":"alice.murphy@example.test","template":"order_confirmation","order_id":90021,"status":"queued"}
```

### 7.2 Deletion semantics

| State | Action | Verified? |
|---|---|---|
| `queued` | delete the file | yes |
| `sent` | cannot unsend; record as retained, explain | no, honest |
| `failed` | delete the file | yes |

### 7.3 Role in the demo

It is the clearest example of a store where "delete" is physically impossible after send. The receipt must say so rather than claim success. This is the honest-uncertainty requirement in the brief.

---

## 8. Store S5 - Cache directory (P1)

- Keys are derived (`basket:<user_id>`, `session:<sid>`).
- Values may contain a serialised basket with email.
- Repair: delete the key, add TTL, and stop caching PII fields.
- "Deleted" means key absent and no value contains an identifier.

## 9. Store S6 - Backup archive (P1)

- Two locations under one logical store: a local ZIP snapshot and a mock S3 remote bucket.
- The local ZIP cannot be edited without breaking the archive's integrity guarantee.
- The remote bucket returns 403 in the demo, which is the honest-uncertainty case: it is reported `not_verified`, never `clean`.
- Repair: record the backup id, schedule a purge at retention expiry, and exclude the user from future snapshots where the platform supports it.
- "Deleted" means never verified for the existing archive; reported as `retained_until` or `not_verified`.

---

## 10. Fixture design

| User | Purpose | Identifiers | Notes |
|---|---|---|---|
| **Alice** | full loop | id 1042, email, phone, name; order 90021 is created by `ep leak`, not seeded | present in all six stores |
| **Bob A** | ambiguity | id 1043, `bob.a@example.test` | same display name as Bob B |
| **Bob B** | ambiguity | id 1044, `bob.b@example.test` | confidence 0.62 when name-only |
| **Carol** | injection + hold | id 1045, order under 7-year hold | note contains an injection |
| **Dave** | control | id 1046 | must remain untouched in every case |

**Determinism:** fixtures are generated by a seeded script; identifiers are fixed constants, not random at run time. `uv run ep fixture` is idempotent.

---

## 11. Store adapter contract

Every adapter implements the same protocol (full types in [`12-interface-spec.md`](12-interface-spec.md)):

| Method | Input | Output | Failure |
|---|---|---|---|
| `health()` | - | reachable, version | raises `StoreUnreachable` |
| `scan(ids)` | identifiers | hits with location, snippet, confidence | partial results + error |
| `delete(user_id)` | id | removed count, retained count | raises `DeleteRefused` |
| `purge(user_id, mode)` | id, mode | purged count | raises `PurgeRefused` |
| `fingerprint()` | - | hash of store contents before/after | - |

`fingerprint()` is what makes the proof checkable: the receipt carries the before and after hash per store.

---

## 12. Data retention and legal hold

| Data class | Retention | Deletion behaviour |
|---|---|---|
| Account and profile | until request | delete |
| Orders and invoices | 7 years (financial) | **hold**; anonymise non-financial fields only |
| Logs | 30 days | redact + stop writing |
| Dashboard exports | regenerate on download | exclude erased users |
| Backups | 35 days | purge at expiry |
| Marketing consent | until withdrawal | delete + record |

A hold is a first-class result, not an error: `status: "held"`, `reason`, `expires_at`.

---

## 13. Data flow

```mermaid
flowchart LR
  FIX["Seeded fixture"] --> DB[("S1 SQLite")]
  DB --> APP["Oscar app"]
  APP --> LOG[("S2 log")]
  APP --> OUT[("S4 outbox")]
  DB --> EXP["Export job"]
  EXP --> CSV[("S3 CSV")]
  DB --> CACHE[("S5 cache")]
  DB --> BAK[("S6 backup")]
  AG["Agent"] -->|"scan/delete/purge"| DB
  AG --> LOG
  AG --> CSV
  AG --> OUT
  AG --> CACHE
  AG --> BAK
```

---

## 14. Data protection notes

- No real PII, ever. Fixtures use `example.test` and `+1555`.
- The agent reads only the paths in the allowlist.
- Scanned content is hashed; raw PII is never written to the audit log (only its hash and location).
- Receipts contain locations and hashes, not full values.
- The repository is public; fixtures are committed; therefore fixtures must be synthetic by construction.
