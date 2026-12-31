# Product Requirements Document — DockTalk

**Product:** DockTalk — Conversational Warehouse Receiving  
**Version:** 1.0  
**Build target:** Two-day hackathon MVP  
**Event:** Buildathon: Developers Assemble with Voqalize  
**Submission deadline:** 2 January 2027, 11:59 PM IST  
**Product type:** Internal B2B warehouse operations software

## 1. Problem

Warehouse employees receive goods against purchase orders and verify whether the delivered products match what was ordered. Physical counting, inspection, paperwork and software data entry often happen simultaneously. When actual deliveries differ from expected deliveries, workers must calculate shortages, distinguish damaged goods from usable stock and document discrepancies before updating inventory.

Traditional form-based workflows require repeated screen interactions, especially for deliveries with multiple products or corrections. This introduces avoidable data-entry friction and creates opportunities for inaccurate inventory records and incomplete discrepancy documentation.

**Problem statement:** Warehouse receiving workers need a faster, reliable way to record what physically arrived, identify discrepancies and update usable inventory without repeatedly navigating complex software forms.

## 2. Product vision

Allow a receiving worker to complete a delivery by talking naturally to an in-app AI agent while the application displays and updates the actual receiving record. The agent should understand the worker's intent, ask questions when information is incomplete, execute supported application actions and allow the worker to review and confirm the outcome.

DockTalk is not a general warehouse chatbot. Its conversation is connected to a real operational workflow with persistent data and enforceable business rules.

## 3. Goals and non-goals

### Goals

- Find and open purchase orders through voice or conventional UI controls.
- Record delivered and damaged quantities for multiple line items in one conversation.
- Identify shortages, damaged goods and excess deliveries automatically.
- Support corrections without creating duplicate or inconsistent records.
- Generate a reviewable delivery summary and update inventory after explicit confirmation.
- Demonstrate Voqalize's conversational and screen-action capabilities in a live application.

### Non-goals (MVP)

- Purchase order creation, supplier onboarding and negotiation.
- Multiple deliveries against the same order, backorders and reopening closed receipts.
- Returns, replacements, credit notes, invoices and payments.
- Multiple warehouses, bins, batches, serial numbers and barcode scanning.
- Enterprise ERP integrations, role administration and advanced analytics.
- Autonomous receipt completion without human confirmation.
- Phone-call agents or a separate generic chatbot.

## 4. Users

| User | Need |
|---|---|
| Receiving worker (primary) | Find orders, record actual goods, correct entries and complete delivery verification. |
| Warehouse supervisor | Check receiving outcomes, inventory changes and unresolved discrepancies. |
| Procurement staff | Understand supplier discrepancies using the finalized receiving summary. |

The MVP uses one demo operator; supervisor and procurement staff are downstream consumers of the receipt, not separate authenticated roles.

## 5. Core workflow

1. The worker opens the purchase order dashboard.
2. The worker selects an open order manually or asks the agent to open it by order number or supplier.
3. The workspace shows ordered products and expected quantities.
4. The worker reports actual delivered quantities and damaged quantities using speech or manual controls.
5. The system validates and records each entry in a draft receipt, recalculating discrepancies immediately.
6. The worker reviews entries, makes corrections and resolves missing information.
7. The system generates a delivery summary with accepted, damaged, missing and excess quantities.
8. The worker explicitly confirms finalization after seeing the summary.
9. The system records the finalized receipt, closes the purchase order and increases inventory only by accepted quantities.
10. The finalized receipt remains available for review, including discrepancies and stock changes.

## 6. Functional requirements

### FR-01 — Purchase order dashboard

**Priority: P0**

- Display seeded open and closed purchase orders with order number, supplier, order date, number of line items and receiving status.
- Filter by status and search by order number or supplier.
- Open a purchase order and show products, SKU, unit and ordered quantity.
- Resume an existing draft receipt when returning to an open order.
- Closed orders must be viewable but cannot be modified or received again.

**Acceptance:** Searching for an existing order identifies it; opening it displays its actual line items. An ambiguous supplier search presents matching orders rather than silently choosing one.

### FR-02 — Goods receiving workspace

**Priority: P0**

- Provide one draft receipt per open order.
- Show each line's expected quantity, delivered quantity, damaged quantity, accepted quantity, missing quantity, excess quantity and verification status.
- Allow the worker to record and correct delivered and damaged quantities using UI controls.
- Allow quantities to be entered in any item order.
- Distinguish an unverified line from a verified line with zero units delivered. Never interpret a blank value as zero.
- Persist valid draft changes so a refreshed page does not lose work.
- Clearly show unverified lines and prevent finalization until all lines have been verified.

**Acceptance:** A worker can record one line, reload the application, resume the receipt and correct the same line without creating another receipt.

### FR-03 — Conversational receiving agent

**Priority: P0**

The embedded Voqalize agent must support the following intents:

| Intent | Example | Expected behavior |
|---|---|---|
| Find order | “Find the order from Atlas Supplies.” | Search and present matching purchase orders. |
| Open order | “Open PO-1042.” | Navigate to the order's receiving workspace. |
| Inspect order | “How many keyboards were ordered?” | Respond using current application data. |
| Record quantities | “We received 40 keyboards, five damaged.” | Validate and persist the specified line quantities, then update the screen. |
| Record multiple items | “All 20 monitors are fine, and we got 40 keyboards with five damaged.” | Apply valid, unambiguous entries to the corresponding lines and report any unresolved entries. |
| Correct entry | “Actually, make the delivered keyboards 42.” | Replace the delivered quantity; retain the previously recorded damage count if still valid. |
| Review discrepancies | “What is missing or damaged?” | Read calculated discrepancies and show the relevant lines. |
| Review receipt | “Show the final summary.” | Display the review screen with current receipt totals. |
| Request finalization | “Complete this delivery.” | Open the confirmation view, or explain what is incomplete. |
| Confirm finalization | “Yes, confirm this receipt.” | Finalize only the reviewed, unchanged draft and report the result. |

Additional behavior:

- Maintain the context of the currently selected order and draft receipt.
- Resolve product names against products actually present on that order; ask which item is meant when names are ambiguous.
- If a new line's damaged quantity is unspecified, ask whether any units were damaged before marking the line verified. Phrases such as “all fine” explicitly mean zero damaged.
- Clarify whether an uncertain statement represents an addition or a replacement. Do not silently guess.
- Reject unsupported, invalid or unauthorized operations without changing data.
- Report only actions successfully committed by the application; do not claim success based solely on an AI response.
- Keep spoken responses concise and reflect action results on the visible screen.
- Work with conventional UI inputs on the same draft; voice must be an alternative interaction method, not a separate data source.

**Acceptance:** The worker can open a seeded PO, record at least two items, correct one item, review discrepancies and finalize via conversation, with the visible interface and persisted records remaining consistent.

### FR-04 — Discrepancy detection

**Priority: P0**

Automatically compute line-level discrepancy values from verified quantities. Identify shortage, damage and excess independently; a line may have multiple discrepancy types.

| Type | Condition |
|---|---|
| Shortage | Delivered quantity is below expected quantity. |
| Damage | One or more delivered units are damaged. |
| Excess | Delivered quantity is above expected quantity. |
| Match | Delivered equals expected, and damaged is zero. |

Show discrepancy categories and quantities at line level and summarize affected line counts. Automatically update the calculation whenever quantities are corrected. The MVP does not resolve supplier disputes; it records them for follow-up.

**Acceptance:** For 50 ordered, 40 delivered and 5 damaged, show 10 missing, 5 damaged, 35 accepted and zero excess. Correcting delivered to 42 changes missing to 8 and accepted to 37, while damage remains 5.

### FR-05 — Inventory updates

**Priority: P0**

- Display current on-hand stock for each product in one inventory location.
- Do not change stock during draft receiving.
- On finalization, add only accepted units to usable inventory.
- Record the stock movement attributable to the finalized receipt for each item with accepted units.
- Ensure repeated confirmation, retries or duplicate agent actions do not increase stock more than once.
- If finalization fails, avoid partial completion or partial stock changes; keep the draft available for retry.

**Acceptance:** Starting with 100 keyboards, finalizing a receipt with 37 accepted keyboards produces 137 on hand. Repeating the finalization request leaves stock at 137.

### FR-06 — Delivery summary and confirmation

**Priority: P0**

Before finalization, display:

- Purchase order and supplier information.
- Every line's ordered, delivered, damaged, missing, excess and accepted quantities.
- Discrepancy categories and affected line counts.
- Expected inventory changes.
- A clear warning when the order will be closed with unresolved discrepancies.
- Explicit confirmation and cancel/edit controls.

A finalization request is not itself confirmation. Require a separate affirmative response after displaying the summary. Any intervening change invalidates the prior review and requires a fresh confirmation.

After finalization, show receipt identifier, completion time, order status, final quantities and resulting inventory changes. Keep the record read-only.

**Acceptance:** An incomplete receipt cannot be finalized. Canceling the confirmation leaves the draft and inventory unchanged. Finalizing a complete receipt with shortages closes the order with a visible discrepancy record.

### FR-07 — Voqalize integration

**Priority: P0**

- Embed a functioning Voqalize in-app agent in the web application.
- Allow the worker to start and stop a voice session and see whether the agent is listening, processing or responding.
- Connect supported spoken intents to actual application operations and visible screen updates.
- Use application data as authoritative context rather than invented order or stock values.
- Handle microphone denial, agent disconnects and failed actions without losing saved draft data.
- A manual workflow must remain usable when voice is unavailable.

**Acceptance:** The live application demonstrably uses Voqalize for a spoken multi-turn receiving workflow. A simulated chat transcript alone does not satisfy this requirement.

### FR-08 — Activity history

**Priority: P1 (if time permits)**

Show a concise history of receipt edits and finalization, including time, source (voice/manual), product and quantity changes. Full conversation recording is not required.

## 7. Business rules

### Quantity definitions

All quantities are non-negative whole numbers of a single SKU's unit. For each verified line:

- `E` = expected (ordered) units.
- `D` = actual delivered units, including damaged units.
- `X` = damaged units among the actual delivered units; must satisfy `0 ≤ X ≤ D`.
- `missing = max(E - D, 0)`.
- `excess = max(D - E, 0)`.
- `accepted = min(D - X, E)`.
- `unaccepted_usable = max(D - X - E, 0)` (usable units above the order limit, excluded from inventory).

**Example calculations**

| Ordered | Delivered | Damaged | Missing | Excess | Accepted | Unaccepted usable |
|---:|---:|---:|---:|---:|---:|---:|
| 50 | 50 | 0 | 0 | 0 | 50 | 0 |
| 50 | 40 | 5 | 10 | 0 | 35 | 0 |
| 50 | 42 | 5 | 8 | 0 | 37 | 0 |
| 50 | 55 | 2 | 0 | 5 | 50 | 3 |
| 50 | 55 | 7 | 0 | 5 | 48 | 0 |
| 50 | 0 | 0 | 50 | 0 | 0 | 0 |

Excess is a delivery variance, not necessarily a separate group from damaged goods. Do not add all discrepancy categories together to derive rejected stock. The physical delivered units reconcile as `delivered = accepted + damaged + unaccepted_usable`. Display held-back usable units when present. Damaged units and unaccepted usable units are excluded from usable inventory; their eventual disposition is outside scope.

### Receipt lifecycle

- An open PO may have no draft or one draft receipt in progress.
- A line is verified only once delivered and damaged quantities are known and valid.
- Reviewing a draft does not complete it and can be canceled.
- A finalized receipt closes its purchase order, whether matched or discrepant.
- Completed orders are not receivable again. Follow-up deliveries and supplier returns are out of scope.
- Inventory changes and receipt finalization must succeed together or neither take effect.
- Business rules must apply identically to voice and manual operations.

## 8. Information required by the product

This section describes required business information, not a prescribed database schema or module architecture.

| Concept | Required information |
|---|---|
| Supplier | Identifier and display name |
| Product | Identifier, SKU, name and unit |
| Purchase order | Identifier, order number, supplier, date, status and ordered line items |
| Purchase order line | Product and expected quantity |
| Receipt | Identifier, associated order, verification data, status and completion time |
| Receiving line | Associated ordered item, actual counts, verification state and discrepancy values |
| Inventory | Product and usable on-hand stock |
| Stock movement | Associated finalized receipt, product, quantity change and recorded time |

The implementation may store or derive calculated quantities provided they remain consistent and the finalized record is reproducible.

## 9. Primary interface requirements

| Screen | Information and actions |
|---|---|
| Purchase orders | Search, status filters, order list, open/resume action. |
| Receiving workspace | Order context, editable receiving lines, verification progress, discrepancy highlights, review action and agent. |
| Review and confirmation | Receipt totals, discrepancies, projected stock changes, cancel/edit and confirm actions. |
| Finalized receipt | Immutable outcome, inventory changes and discrepancy details. |
| Inventory | Product SKU, name, usable quantity and changes associated with a completed receipt. |

Views may be combined to reduce development time. A separate dashboard containing decorative charts is not required.

## 10. Non-functional requirements

- **Correctness:** Quantity calculations and receipt lifecycle rules are enforced by the application, independently of AI output.
- **Consistency:** Voice and manual operations must read and modify the same authoritative state. Stale actions cannot overwrite a finalized receipt.
- **Reliability:** Persist valid draft updates; repeated finalization requests have no additional stock effect.
- **Responsiveness:** Display pending operations promptly and visibly update the relevant screen following successful actions. No hard voice latency guarantee is imposed because provider and network latency are external dependencies.
- **Usability:** Clear quantities, labels, inline errors and confirmation controls; do not rely on color or voice alone to communicate important state.
- **Security and privacy:** Keep provider credentials server-side, validate actions, use synthetic demonstration data and do not intentionally retain raw microphone audio or full transcripts in DockTalk. Verify provider recording settings before demo deployment.
- **Demo isolation:** Public demo visitors must not overwrite each other's receiving records. Use isolated seeded workspaces or an equivalent controlled demo mechanism.

## 11. Demo scenario and acceptance dataset

Seed purchase order `PO-1042` from fictional supplier Atlas Supplies, with these products:

| SKU | Product | Ordered | Opening inventory |
|---|---|---:|---:|
| KB-001 | Keyboards | 50 | 100 |
| MN-001 | Monitors | 20 | 40 |
| MS-001 | Mice | 30 | 75 |

### Demonstration conversation

1. Worker: “Open PO-1042.” — Receiving screen opens.
2. Worker: “We received 40 keyboards, five are damaged.” — Record is updated, shortage and damage appear.
3. Worker: “All twenty monitors are fine, and we got 33 mice, none damaged.” — Both items update; excess mice are identified.
4. Worker: “Actually, we received 42 keyboards.” — Shortage is recalculated; damage is retained.
5. Worker: “Show me the discrepancies.” — Agent shows affected lines and explains their quantities.
6. Worker: “Complete this delivery.” — Review screen opens; no stock changes yet.
7. Worker: “Yes, confirm this receipt.” — Receipt finalizes; order closes and inventory updates.

### Expected finalized result

| Product | Delivered | Damaged | Missing | Excess | Accepted | Unaccepted usable | Closing inventory |
|---|---:|---:|---:|---:|---:|---:|---:|
| Keyboards | 42 | 5 | 8 | 0 | 37 | 0 | 137 |
| Monitors | 20 | 0 | 0 | 0 | 20 | 0 | 60 |
| Mice | 33 | 0 | 0 | 3 | 30 | 3 | 105 |

The demo must also verify a repeated confirmation does not increase stock, invalid quantities are rejected, ambiguity triggers clarification, and a draft survives page refresh.

## 12. Success criteria and MVP definition of done

The MVP is complete when:

- [ ] Seed data includes multiple purchase orders, products and opening inventory.
- [ ] A worker can find and open a PO through voice and manual controls.
- [ ] A worker can enter, correct and verify all receiving quantities using Voqalize.
- [ ] Discrepancies and accepted stock calculations match the example cases in this PRD.
- [ ] The review step presents the authoritative data and confirmation is explicit.
- [ ] Finalization persists the receipt and updates usable inventory once, correctly.
- [ ] The user can review the completed receipt and current inventory after a refresh.
- [ ] Voice failures do not prevent the manual workflow.
- [ ] The live demo works with synthetic data and no exposed credentials.

**Demo target:** Complete the representative receiving scenario in one voice-led session without typing item quantities. This is a demonstration target, not a validated productivity claim.

## 13. Two-day delivery priorities

**Day 1:** Establish the end-to-end manual receiving workflow, seeded data, deterministic discrepancy calculations, persistence and finalization. Test a minimal Voqalize action early to verify the integration path.

**Day 2:** Complete voice intents and screen synchronization, test corrections and failure cases, deploy, rehearse and record the demo, and prepare the contest submission.

If time is limited, defer activity history and visual polish before cutting the core conversational workflow or inventory integrity requirements.

## 14. Dependencies, assumptions and risks

- Voqalize supports in-app voice sessions and actions; actual integration must be verified against the available SDK and contest account.
- The MVP assumes a single warehouse, whole-number item quantities, one receipt per order and seeded fictional suppliers/orders.
- Closing orders with discrepancies and capping accepted stock at the ordered quantity are deliberate MVP policies, not universal warehouse industry rules.
- Internet connectivity, microphone permissions, Voqalize credits and deployment availability are external dependencies.
- Speech recognition may misinterpret item names and quantities; explicit clarification, visible review and confirmation reduce risk.
- No specific tech stack, database schema, AI model or internal architecture is mandated. These are engineering design decisions to be made after reviewing this PRD.

## 15. References

- Voqalize developer documentation: https://docs.voqalize.com/
- Voqalize actions: https://docs.voqalize.com/build/brain/actions/
- Buildathon event: https://luma.com/d4d3l3j1
- Contest portal: https://app.voqalize.com/events/doomsday-contest/

Contest submission requires a live project URL and a public demo post as specified by the supplied invitation. The PRD does not define additional judging criteria.
