# ESIR to PFR protocol and failure handling

**TASK-0005-002. Status: draft, for review.** Read 2026-12-23. Specification only; nothing was sent to any system.

What a developer must not get wrong:

1. **`RequestId` does not protect against duplicates.** Official text only shows that it can be used to look a receipt up. One vendor signs a second receipt when it is repeated, another rejects it. Never send the same request twice.
2. Save the intent, the frozen request and the `RequestId` to disk **before** sending. After a lost reply, the state is `UNKNOWN`: look up, never reissue.
3. **An empty lookup does not prove that nothing was signed.** Compare the PFR's last receipt number with the number read before sending. Without proof, a person decides.
4. One request at a time per security element, for all tills together. Otherwise the comparison in point 3 is worthless.
5. Save the complete response before printing. A printer fault never leads back to the PFR.

## 1. How far to trust this document

- Source marks: **Z** official, **T** publisher's text, **S** secondary (vendor, or the same TaxCore platform in another country). `[n]` is the source list.
- **The official protocol pages could not be read.** A web search still lists Create Invoice, POS-to-SDC and a protocol PDF on the Serbian help site [4], but they returned errors on 2026-12-23. An older copy of the menu (3.6.0.0) lists them; the current one (3.6.13.0) does not, so they may have been moved or withdrawn. Other help pages returned menus without text.
- Therefore endpoint paths and some codes are official [1][2], while **most field tables, limits and code meanings are `REPORTED`** from a Serbian L-PFR vendor [5] and a TaxCore-compatible vendor [6]. A person must compare sections 4 to 7 with the official pages in a browser before anyone codes from them.
- Everything went through WebFetch, which answers through a small model. `VERIFIED` means that the tool reported it from an official text.

Not repeated here: receipt rules, buyer codes and advances in [RULES.md](RULES.md); card, PIN, limit and readout in [SECURITY-ELEMENT.md](SECURITY-ELEMENT.md). Decision background: [ADR-0009](../../adr/0009-isolated-regulatory-adapters.md).

TaxCore names: POS = ESIR, SDC = PFR, E-SDC = L-PFR, V-SDC = V-PFR, SE = security element, UID = JID.

## 2. Roles and topologies

| Component | Does | Does not |
|---|---|---|
| ERP | Owns the sale, prices, customer, reconciliation | Sign, compute the binding tax, touch the card |
| ESIR (approved) | Builds the request, prints or delivers the receipt, keeps a searchable list for at least 30 days ([1] ESIR 10.16) | Issue anything without PFR data, or change PFR data ([1] ESIR 9.1 to 9.3) |
| PFR (approved) | Checks labels, computes tax, has the element sign, returns the receipt, sends data to SUF | |
| SUF | The Tax Administration's system: rates, commands, readout, verification | |

| Topology | Allowed | Source | Label |
|---|---|---|---|
| ESIR and L-PFR on one computer | Yes | [3] pp. 4-6 | VERIFIED (2021 guide) |
| Several ESIRs, one L-PFR on the LAN | Yes: one device is one PFR with one or more ESIRs | [3] pp. 4-6 | VERIFIED (2021 guide) |
| The same, technical advice | An older TaxCore manual says that several POS per E-SDC "shall be avoided"; a Serbian vendor supports it on wired LAN, not Wi-Fi | [8] p. 14, [5], S | REPORTED, conflicting |
| ESIR to V-PFR | Yes, but only with a constant internet connection | [3] pp. 4-8 | VERIFIED |
| Shops with V-PFR only | No. Each premises needs a local processor, unless the seller trades only online | RULES.md FR-07 | VERIFIED there |
| One L-PFR for several shops over VPN | No, same rule; a VPN fault would also stop sales | RULES.md FR-07 | PROPOSED reading, lawyer |
| ESIR using L-PFR and V-PFR at once | The Tax Administration's own app uses one at a time | [9] T | VERIFIED for that app only |

**Offline.** The L-PFR keeps issuing without internet and sends when it returns ([1] L-PFR 10.1, [3] pp. 9-10, VERIFIED). Four things end offline work, whichever comes first:

| Limit | Value | Label |
|---|---|---|
| Legal | 5 days after each receipt (RULES.md section 10) | VERIFIED there |
| Card | Amount limit; the element refuses further signing ([2] pp. 7-8) | VERIFIED, amount UNKNOWN |
| Clock | Time sync is required at least every 48 hours ([1] L-PFR 11). **One product stops issuing after 48 hours without a time check, code 1999** [7] | Rule VERIFIED, stop REPORTED |
| Storage | Product-specific; the documentation must state it ([1] L-PFR 10.6) | VERIFIED |

So a shop may stop after two days, not five. Ask this before buying a product, and use it for U-14.

**PROPOSED for a shop:** one L-PFR per till is simplest, because no till can disturb another. If tills share one L-PFR, a single local *issuing service* is the only client of that L-PFR and serialises all requests. A spare device is still needed.

## 3. Transport and authentication

| | L-PFR | V-PFR |
|---|---|---|
| Protocol | HTTP ([1] ESIR 10.14), VERIFIED | HTTPS ([1] ESIR 10.15), VERIFIED |
| Base address | Product-specific, for example `http://127.0.0.1:<port>/api/v3`. Ports differ between vendors [5][10], REPORTED | Taken from the certificate in the Tax Administration's app [9]; exact URL UNKNOWN |
| Who signs | Card in the L-PFR | Element held by SUF |
| Client proves itself with | PIN, entered once after start or card insertion | Client certificate (mutual TLS) and PAC [9][10][11] |
| Where the PAC goes | Not applicable | Header named `PAC`: HYPOTHESIS, settled by [4] |
| Internet | Not needed to sign | Needed for each receipt |

- The PIN must not be stored outside RAM and must be entered again after a restart ([1] L-PFR 18.4, VERIFIED). No unattended restart is possible.
- ESIR and PFR must authenticate each other at start ([1] ESIR 10.2, VERIFIED). How this works over plain HTTP is UNKNOWN. PROPOSED minimum: compare the `uid` in the status with the element registered for the till, and stop on a difference.
- The L-PFR interface has no other login [6] (REPORTED). Anyone who reaches the port can issue receipts once the PIN is entered, and the PIN travels unencrypted. PROPOSED: bind to localhost; on a LAN, a firewall rule that admits only the issuing service.

**Client rules (PROPOSED):**

- Turn off every automatic retry, redirect and proxy, including those inside the HTTP library, resilience packages and gateways. Prove it by counting requests at the mock.
- One new connection per `POST /invoices`; do not reuse pooled connections.
- Reply timeout configurable, start with 30 s. An old TaxCore manual used 10 s ([12] S). A timeout means `UNKNOWN`, not failure.
- Never cancel a sent request because the user closes the window.

## 4. Endpoints

Paths are relative to the server. Five paths are official for the L-PFR ([2] TEST5 to TEST8, VERIFIED). `attention` is an official command ([2] TEST4) whose path comes from [5][6]. Request and reply details are from [2], [5] and [6].

| Call | Request | Reply | Use |
|---|---|---|---|
| `GET /api/v3/attention` | none | 200, empty body | Is the service running? Says nothing about the card |
| `GET /api/v3/status` | none | 200 with status object, also when the card is missing | Readiness, last receipt number, rates |
| `GET /api/v3/environment-parameters` | none | Authority data, time server, languages. 400 with 1300 without a card | At start |
| `POST /api/v3/pin` | Four ASCII digits as the raw body [5] | Code as `text/plain`: 0100, 1300, 2100 | Once per start. Never automatic |
| `POST /api/v3/invoices` | JSON, section 5 | 200 with the signed receipt, or an error | Issue one receipt |
| `GET /api/v3/invoices/{requestId}` | none | The receipt signed for this `RequestId`, or empty | Recovery after a lost reply |

| Header | Rule | Label |
|---|---|---|
| `RequestId` | Optional in the protocol, created by the caller, at most 32 characters [6][10]. **We always send it:** 32 hexadecimal characters, new for each attempt | REPORTED; use PROPOSED |
| `Accept-Language` | Language of the journal. Send exactly one: `sr-Cyrl-RS`, `sr-Latn-RS` or `en-US` [7]. Unsupported value: 406 [5][7] | REPORTED |
| `Content-Type` | `application/json` for requests; PFR codes come back as `text/plain; charset=utf-8` ([2]) | VERIFIED for codes |
| `Accept` | `application/json` [5] | REPORTED |

**HTTP status is not consistent.** A wrong PIN gives 423 in the official test instruction ([2] TEST7), but 200 with code 2100 in [6]. Always read both the status and the body.

### What is known about `RequestId`

| Statement | Source | Label |
|---|---|---|
| A receipt can be issued with any request identifier, and "Get last signed invoice" with that identifier returns it | [2] p. 13, Z | VERIFIED, read twice |
| The lookup exists for the case where the POS got no reply | [13] S, title description only | REPORTED |
| Whether a repeated POST with the same identifier returns, rejects or signs again | No official text found | **UNKNOWN** |
| Product A: "Re-sending a create request with the same RequestId signs a second fiscal invoice" | [6] S | REPORTED |
| Product B: rejected with 2899 if the content differs or the first attempt ended unclear | [7] S | REPORTED |
| Product B: an empty lookup means that the signing outcome is **not established** | [7] S | REPORTED |
| How many receipts can be looked up: five most recent per certificate in product A | [6] S | REPORTED |
| Not found is reported as 204 [6] or `null` [5]; other forms are possible | S | REPORTED |
| V-PFR supports the same lookup | One ESIR vendor relies on it [11] S | REPORTED |

Consequences: look up immediately, before any other receipt pushes the wanted one out, and never build on the behaviour of a repeated POST. ADR-0009 quotes a SEF rule that a repeated call returns the first answer. **That rule must not be carried over to the PFR.**

## 5. Request: `POST /api/v3/invoices`

Limits are from [5] and [6], REPORTED, unless marked. Required: Y yes, C conditional, N no.

| Field | Type and limit | Req. | Notes |
|---|---|---|---|
| `dateAndTimeOfIssue` | ISO 8601 | N | "ESIR time". Used when the advance was paid on another day (RULES.md section 6). Otherwise omit |
| `cashier` | Text, 50 | N | Cashier identification must be on the receipt ([1] ESIR 16.3), so always send it |
| `buyerId` | ASCII, 20 | C | Codes in RULES.md section 5. Do not send an empty string (2805 in [6]) |
| `buyerCostCenterId` | Text, 50 | C | Optional buyer field; only with `buyerId` |
| `invoiceType` | 0 Normal, 1 Proforma, 2 Copy, 3 Training, 4 Advance | Y | Normal = Промет |
| `transactionType` | 0 Sale, 1 Refund | Y | |
| `payment[]` | At least one | Y | `amount` decimal, `paymentType` below |
| `invoiceNumber` | Text, 60 | N | [6] calls it the caller's reference. Relation to the printed ESIR number (approval mark and version, [1] ESIR 16.5) is UNKNOWN |
| `referentDocumentNumber` | Text, 50, `requestedBy-signedBy-number` | C | Copy, refund, and sales after an advance or proforma ([1] ESIR 10.12, 10.13, VERIFIED) |
| `referentDocumentDT` | ISO 8601 | N | Selects the tax date of the referenced receipt; without it the current rates apply [5]. Important after a rate change |
| `items[]` | At least one; 250 must be supported, 500 recommended [5] | Y | |
| `options` | `omitQRCodeGen`, `omitTextualRepresentation`: `"0"` or `"1"` | N | Leave the journal on; the QR may be omitted only if we draw it from the URL |

| `items[]` | Type and limit | Req. |
|---|---|---|
| `name` | Text, 1 to 2048 | Y |
| `gtin` | 8 to 14 characters | N |
| `quantity` | Decimal(14,3), at least 0.001 | Y |
| `unitPrice` | Decimal(14,2), gross, not used for tax | Y |
| `totalAmount` | Decimal(14,2), gross line value, used for tax | Y |
| `labels` | At least one, no duplicates; must exist in the active rates (2310) | Y |

`paymentType`: 0 Other, 1 Cash, 2 Card, 3 Check, 4 WireTransfer, 5 Voucher, 6 MobileMoney [5]. That MobileMoney is the Serbian "instant payment" is a HYPOTHESIS. Whether all products accept numbers and names is UNKNOWN; send the form that the chosen product documents.

Invented example:

```json
{
  "cashier": "Test Kasir",
  "invoiceType": 0,
  "transactionType": 0,
  "payment": [{ "amount": 1200.00, "paymentType": 1 }],
  "items": [{ "name": "Test stolica (kom)", "quantity": 1.000, "unitPrice": 1200.00,
              "totalAmount": 1200.00, "labels": ["Ђ"] }]
}
```

**Checks before saving the intent (PROPOSED):** every limit above; label in the current rates; `totalAmount` = quantity x price after discount, rounded to 2 decimals; sum of payments against the total (how change is shown must be read in [4]); reference present where required. Serialise decimals as numbers with a dot and never through binary floating point.

### Rounding

The PFR rounds sums to **four decimals, half up** ([1] L-PFR 16.4, VERIFIED). Receipt text shows two decimals ([8] p. 38, REPORTED). For a gross amount `T` and rate `r`, tax = `T x r / (100 + r)`; HYPOTHESIS for the exact order of summing and rounding.

| Gross | Rate | Tax |
|---|---|---|
| 120000.00 | 20 | 20000.0000 |
| 10.00 | 20 | 1.6667 |
| 99.99 | 10 | 9.0900 |
| 0.01 | 20 | 0.0017 |

The ERP recalculates as a check only. The amounts in `taxItems` are the ones on the receipt. If totals differ, the receipt stays valid and signed; raise an alert.

## 6. Response

From [5] and [6], REPORTED. Store all of it, unchanged.

| Field | Meaning |
|---|---|
| `requestedBy`, `signedBy` | JID of the requesting and of the signing element |
| `sdcDateTime` | PFR time, the time of the receipt. Local in [5], UTC in [6]: keep the raw text with its offset |
| `invoiceNumber` | `requestedBy-signedBy-totalCounter`, the PFR number |
| `invoiceCounter`, `invoiceCounterExtension` | `transactionTypeCounter/totalCounter`, plus the type mark. Do not parse |
| `totalCounter` | All receipts signed by this element, **including** copies, training and proforma |
| `transactionTypeCounter` | Receipts of this type |
| `totalAmount`, `taxItems[]` | Total; per label `label`, `categoryName`, `categoryType` (0 on net, 1 on total, 2 per quantity), `rate`, `amount` |
| `taxGroupRevision` | Which set of rates was used |
| `verificationUrl`, `verificationQRCode` | Link, and image in Base64 (GIF in [5], PNG in [6]: detect it) |
| `journal` | Finished text of the receipt |
| `encryptedInternalData`, `signature` | Base64, opaque |
| `businessName`, `tin`, `locationName`, `address`, `district`, `mrc` | Seller data from the element, and the device mark |
| `messages` | Text to show or print |

**Journal and QR.** Print PFR data without omitting or changing anything ([1] ESIR 9.2, 9.3). Advertising goes only below the end line ([1] ESIR 16.14). Copy, proforma and training carry the "not a fiscal receipt" text at least twice as large ([1] ESIR 16.10). QR size 40 x 40 to 50 x 50 mm ([1] ESIR 16.12). All VERIFIED. Treat `verificationUrl` as opaque: encode exactly that text, never build or shorten it. A wrong QR can bring a one-year ban (RULES.md section 11).

**Error body** [6], REPORTED:

```json
{ "message": "Bad Request",
  "modelState": [{ "property": "items[0].labels", "errors": ["2310"] }] }
```

Several errors can come together. Codes may also arrive as plain text.

### Status object

| Field | Use |
|---|---|
| `isPinRequired`, `auditRequired` | PIN needed; readout needed (75% of the card limit) |
| `uid` | Element in use. Compare with the register |
| `lastInvoiceNumber` | **Baseline for recovery** |
| `sdcDateTime` | Compare with the till's clock |
| `gsc[]`, `mssc[]` | Codes from section 7 |
| `currentTaxRates`, `allTaxRates` | Groups with `validFrom`, `groupId`, `taxCategories[]` (`name`, `categoryType`, `orderId`, `taxRates[]` with `rate` and `label`) |
| `supportedLanguages`, `protocolVersion`, `softwareVersion`, `hardwareVersion`, `secureElementVersion`, `deviceSerialNumber`, `make`, `model`, `taxCoreApi` | Diagnostics; record on change |

Whether every product fills `lastInvoiceNumber` straight after signing, and keeps it after a restart, is **UNKNOWN** and part of the product test in section 13.

## 7. Codes and ESIR reaction

An L-PFR may return only codes from the defined list ([1] L-PFR 18.1, VERIFIED), yet vendors add their own (2410, 2820, 2899 in [7]). An unlisted code on `POST /invoices` always means `UNKNOWN`.

"On POST" says what the code means as a reply to `POST /invoices`. **Rejected** = refused before signing, still confirmed by one lookup. **Unknown** = go to section 9.

| Code | Meaning | On POST | ESIR reaction (PROPOSED) |
|---|---|---|---|
| 0000 | All OK | Only with a receipt body | None |
| 0100 | PIN correct (Z) | n/a | Continue |
| 0210 / 0220 | Internet available (Z) / not available | n/a | 0220: show the age of the oldest unsent receipt |
| 1100 | Storage 90% full | Read the body | Continue, alert, readout |
| 1300 | No card (Z) | **Unknown**: card may have been pulled during signing | Insert the card, PIN, then section 9 |
| 1400 | 75% of the card limit | Read the body | Continue, alert, readout |
| 1500 | PIN required (Z) | Rejected | Ask for the PIN |
| 1999 | Undefined warning; vendors link it to the clock | **Unknown** | Block; check the clock, vendor |
| 2100 | Wrong PIN (Z) | Rejected | No automatic retry |
| 2110 | Card locked by PIN | Rejected | Block; spare card |
| 2210 | Element locked until readout | Rejected | Block; readout |
| 2220 | No communication with the card | **Unknown** | Check the reader, then section 9 |
| 2230 | Protocol version not supported | Rejected | Block; vendor |
| 2300 | Bad request [7] | Rejected | Defect: alert support |
| 2310 | Tax label not valid | Rejected | Reload rates, correct the product, new attempt |
| 2400 | PFR not configured | Rejected | Block; vendor |
| 2410 | Vendor licence inactive [7] | Rejected | Block; vendor |
| 2800 | Required field missing | Rejected | Correct data, new attempt |
| 2801 / 2802 / 2803 | Too long / too short / wrong length | Rejected | As 2800 |
| 2804 | Out of range | Rejected | As 2800 |
| 2805 / 2806 | Invalid value / wrong format | Rejected | As 2800 |
| 2807 / 2808 | List too short / too long | Rejected | As 2800. Splitting a sale needs the cashier |
| 2809 | Certificate expired [6][7] | Rejected | Block; other element |
| 2820 | Processing timeout [7] | **Unknown** | Section 9. Do not repeat, although that vendor allows it |
| 2899 | `RequestId` conflict or unclear outcome [7] | **Unknown** | Section 9 |
| Other | Not documented | **Unknown** | Block, escalate |

Codes 2000 to 2011 exist in [6] for readout, licence and advance-chain errors of that product; they fall under "Other" until the product is chosen. Operator messages for card states are in SECURITY-ELEMENT.md section 8.

| HTTP on `POST /invoices` | Treat as |
|---|---|
| 200 with a complete, matching receipt | Signed |
| 200 with an incomplete or unreadable body | Unknown |
| 4xx where **every** code in the body is "Rejected" above | Rejected |
| 406 | Rejected: language header, our defect |
| 4xx without a known code, 404, 408, 409, 429 | Unknown |
| 5xx, timeout, connection lost after opening | Unknown |
| Connection never opened (refused, no route), and the client proves it | Not sent: the attempt stays at `INTENT_SAVED` |

## 8. Tax rates

- Rates come only from the PFR or SUF configuration; no others may be used ([1] ESIR 12.1, 12.6). The L-PFR receives them by command at initialization or on change, **with an effective date and time** ([1] L-PFR 10.17), and refuses inactive ones ([1] L-PFR 18.2). VERIFIED.
- If two groups have the same date, the one with the higher `groupId` applies ([8] p. 31, REPORTED).
- PROPOSED: read `status` at start, before each receipt (it is also the baseline) and store each new `groupId` with its dates. `allTaxRates` shows future rates: warn the office when a new one appears.
- The ERP maps product to tax category to label. A label without a mapping blocks the sale; there is no default.
- If the rate changes while a cart is open, recalculate and show the new price before saving the intent. After signing, compare `taxGroupRevision` and `taxItems` with the expectation.
- An L-PFR that was offline may not have the new rates. Before the effective date, confirm that each L-PFR lists them.
- Refund or advance closing **after** a change: `referentDocumentDT` seems to select the old rates [5]. The accountant confirms the rule, the vendor confirms the behaviour.

## 9. State machine for one receipt

One **operation** is one legally required receipt: for example "sale 123, final receipt". Its key is unique in the database. An operation has one or more **attempts**; each attempt has its own `RequestId` and a request that is never changed. **At most one attempt may be open, and at most one may ever be signed.** Advance closing is two operations in a fixed order (RULES.md section 6).

The store must be local to the shop and durable (write reaches the disk before the call returns), because the shop issues without the VPN.

```mermaid
stateDiagram-v2
  [*] --> INTENT_SAVED: request frozen, RequestId, baseline
  INTENT_SAVED --> SENDING: committed before the first byte
  SENDING --> INTENT_SAVED: proven that no connection opened
  SENDING --> SIGNED: complete, matching response saved
  SENDING --> CHECK_REJECT: listed pre-signing code
  SENDING --> UNKNOWN: anything else, or program restart
  CHECK_REJECT --> REJECTED: lookup empty
  CHECK_REJECT --> SIGNED: lookup returns the receipt
  CHECK_REJECT --> UNKNOWN: lookup fails or returns another receipt
  UNKNOWN --> SIGNED: lookup returns the matching receipt
  UNKNOWN --> NOT_SIGNED: proof by counter
  UNKNOWN --> SIGNED_NOT_RECOVERED: counter moved, lookup empty
  UNKNOWN --> HUMAN_REVIEW: no proof possible
  HUMAN_REVIEW --> SIGNED: receipt found and imported
  HUMAN_REVIEW --> SIGNED_NOT_RECOVERED: exists, data incomplete
  HUMAN_REVIEW --> NOT_SIGNED: manager records the evidence
  SIGNED_NOT_RECOVERED --> SIGNED: full data obtained
  SIGNED_NOT_RECOVERED --> HUMAN_REVIEW: the number belongs to another sale
  REJECTED --> [*]: corrected data means a new attempt
  NOT_SIGNED --> [*]: a new attempt is allowed
  SIGNED --> [*]: then printing, section 10
```

| State | Lock on the element | What happens next |
|---|---|---|
| `INTENT_SAVED` | Held | Send, or cancel if the customer leaves (allowed only here: nothing was sent) |
| `SENDING` | Held | Wait. After a program restart it becomes `UNKNOWN`, without exception |
| `CHECK_REJECT` | Held | One lookup |
| `UNKNOWN` | Held | Recovery steps below |
| `HUMAN_REVIEW` | Held | Manager. This till or element issues nothing else until decided |
| `SIGNED_NOT_RECOVERED` | Released | **The operation is closed for issuing.** Get the data from the ESIR or L-PFR journal, or ESF. It stays an open task, and the sale is not completed, until the data is here. If the number turns out to belong to another sale: `HUMAN_REVIEW`, so that this sale is not left without a receipt |
| `SIGNED` | Released | Print; the sale may be completed |
| `REJECTED`, `NOT_SIGNED` | Released | Correct and create a new attempt with a new `RequestId` |

### Issuing

1. Take the lock for the security element. The lock survives a restart: it is the row of the open attempt.
2. `GET status`. Stop unless the card is ready, `uid` is the expected one, the clock is within tolerance and the rates are known.
3. In one transaction save: operation key, attempt, `RequestId`, exact request bytes and their hash, `uid`, `lastInvoiceNumber` as baseline, time. State `INTENT_SAVED`.
4. Save `SENDING`, then `POST` once.
5. Save the raw response and `SIGNED` in one transaction. Release the lock. Only then print.

A response matches when type, transaction, total, `signedBy` and `referentDocumentNumber` (if the journal shows it) agree with the request, and `totalCounter` is higher than the baseline. **It must be exactly baseline + 1.** A larger step means that the element signed a receipt we do not know: keep this one as `SIGNED`, block the element and look for the missing number at once.

### Recovery from `UNKNOWN`

| Step | Do | Result and next step |
|---|---|---|
| R1 | Wait until `attention` answers. Then `status`; ask for the card or PIN if needed | Not available: stay in `UNKNOWN`, show it, try again. Other `uid`: `HUMAN_REVIEW` |
| R2 | `GET /invoices/{requestId}` | Matching receipt: `SIGNED`. Different receipt: `HUMAN_REVIEW`. Error: back to R1. Empty: R3 |
| R3 | Wait for the settling time, which is longer than the product's documented maximum processing time. Repeat R2 once, then read `status` twice | Number higher than baseline: `SIGNED_NOT_RECOVERED`. Lower or missing: `HUMAN_REVIEW`. Unchanged both times: R4 |
| R4 | Is **counter proof** approved for this product (section 13), and was the lock held without a break? | Yes: `NOT_SIGNED`. No: `HUMAN_REVIEW` |

Counter proof is **off by default**. It holds only if the issuing service is the sole client of the element and the product updates the number at once and keeps it after power loss.

**`HUMAN_REVIEW`:** the manager looks in the L-PFR or ESIR journal and then in ESF. **Absence from ESF proves nothing** while the L-PFR has unsent receipts. The evidence, name and time are recorded. The same sale must not be issued on another till, by V-PFR or by hand in the ESIR while it is open. What the customer may take away in the meantime is a question for the lawyer; the default is that the sale is not completed.

## 10. Printing and delivery

A separate state on the signed receipt: `PENDING`, `SENT_TO_PRINTER`, `CONFIRMED`, `FAILED`.

- Printing uses only stored data. It never calls the PFR.
- A printer can report success without paper. After a doubtful print the cashier answers "Did the receipt come out complete?".
- No: print the stored original again and record it. One Serbian ESIR works this way [10].
- Yes, and the customer wants another: that is a **Copy**, a new operation with a reference.
- Whether a second print of an original that was only partly printed is acceptable: accountant or Tax Administration.

## 11. Failure matrix

Each row has one next step (PROPOSED). "R" means recovery from section 9.

### Power loss or crash, by moment

| ID | Moment | State after restart | Next step |
|---|---|---|---|
| P-1 | Before the intent is saved | Cart only | Start again; nothing was sent |
| P-2 | Intent saved, `SENDING` not saved | `INTENT_SAVED` | Read a new baseline, then send or cancel |
| P-3 | `SENDING` saved, request perhaps not sent | `UNKNOWN` | R |
| P-4 | Request sent, L-PFR loses power before signing | `UNKNOWN` | R, after the L-PFR has its PIN again |
| P-5 | Signed, L-PFR loses power before replying | `UNKNOWN` | R. The L-PFR must store the data before it replies ([1] L-PFR 13.7) and keep it without power (10.15); that this covers the `RequestId` lookup is UNKNOWN |
| P-6 | Reply received, not saved | `UNKNOWN` | R |
| P-7 | Reply saved, not printed | `SIGNED`, `PENDING` | Print the stored receipt |
| P-8 | During printing | `SIGNED`, `SENT_TO_PRINTER` | Ask the cashier, section 10 |
| P-9 | Printed, not yet copied to the centre | `SIGNED` | Send to the centre again; the centre ignores a known PFR number |
| P-10 | After Advance-Refund, before the final Sale | First operation `SIGNED`, second open | Continue with the second only |

### Other failures

| ID | Failure | Detected by | Next step |
|---|---|---|---|
| F-01 | L-PFR not reachable before sending | Refused connection | Stay at `INTENT_SAVED`; start the L-PFR |
| F-02 | Connection lost or timeout after sending | Client | R |
| F-03 | Internet lost, L-PFR | 0220 | Keep issuing; watch the four limits in section 2 |
| F-04 | Internet lost, V-PFR | Client | Nothing sent: wait. Sent: R. Do not switch to the L-PFR for this operation before R ends |
| F-05 | VPN to the centre lost | ERP | Keep issuing from the local store; synchronise later |
| F-06 | L-PFR restarted, nothing open | 1500 | PIN, then `status` |
| F-07 | L-PFR restarted with an open attempt | Connection lost | R. Never repeat the POST |
| F-08 | Card removed, nothing open | 1300. The L-PFR must stop working ([2] TEST1) | Insert, PIN (required again, TEST2), check `uid` |
| F-09 | Card removed during a request | 1300, 2220 or timeout | R with the **same** card |
| F-10 | Card dead or replaced with an open attempt | Other `uid` | `HUMAN_REVIEW`: data from the L-PFR storage or ESF |
| F-11 | Card limit reached | 2210 | `REJECTED`; readout, then a new attempt |
| F-12 | Till clock wrong | Differs from `sdcDateTime` by more than 2 min | Block before the intent; correct the till. PFR time counts |
| F-13 | PFR clock wrong | 1999, or it differs from two other clocks | Block; administrator. Never set the L-PFR clock back by hand |
| F-14 | Rates changed before sending | New `groupId` or 2310 | Recalculate, customer accepts the price, new attempt |
| F-15 | Rates changed between saving and signing | `taxGroupRevision` differs after signing | Receipt is valid. Alert; accountant decides whether to cancel it |
| F-16 | Two tills, one L-PFR | Shared lock | Second till waits its turn. If the first is `UNKNOWN`, the second waits too; use another L-PFR for other sales |
| F-17 | Another program uses the same L-PFR | Number moved outside the lock | Block and alert. Counter proof is invalid; open attempts go to `HUMAN_REVIEW` |
| F-18 | Printer failure | Printer or cashier | Stay `SIGNED`; repair, print the stored receipt |
| F-19 | Cashier presses "issue" twice, or the ERP sends twice | Unique operation key | Return the existing operation and its state |
| F-20 | Reply belongs to another sale | Match check fails | `HUMAN_REVIEW`; block the element |
| F-21 | Local store lost or restored from backup | Start check: last number in the store differs from `status` | Block; import missing receipts from the L-PFR, ESIR or ESF; then release |
| F-22 | Local disk full or read-only | Save of the intent fails | Do not send |
| F-23 | Reply saved, but the database reports an error | Commit result unclear | Read the row again; if not `SIGNED`: R |
| F-24 | L-PFR itself dies with an open attempt | No reply | `HUMAN_REVIEW`. The sale stays with this operation; other sales go to another device |
| F-25 | Wrong receipt was signed correctly | Cashier | Cancel by refund (RULES.md section 7). Not a technical retry |

**Why no second receipt can pass unnoticed.** The operation key stops a second operation. The state machine allows a new attempt only after `REJECTED` or `NOT_SIGNED`. If a product nevertheless signed the first attempt late, the counter shows a number that the ERP does not know: at the next receipt (baseline + 1 check), at the next baseline read (F-17), at the next start (F-21), or at the latest in the daily check. The duplicate is then cancelled by a refund. This rests on `lastInvoiceNumber` being reliable, hence the product test.

## 12. Daily reconciliation (PROPOSED)

Per element (`signedBy`) and day, automatic, before the office closes the shop's day:

| # | Check | If it fails |
|---|---|---|
| 1 | `totalCounter` runs without gaps from yesterday's last number to `lastInvoiceNumber`. Include copies, training, proforma and every ESIR on that element | Missing number: look it up in the journal or ESF; treat it as a possible duplicate |
| 2 | Every sale and advance has exactly the receipts it needs, all `SIGNED` | Open operation: manager's task, same day |
| 3 | No operation has two signed attempts, and no two receipts have the same till, total, items and buyer within 15 minutes | Person checks; duplicate is cancelled by refund |
| 4 | Totals by receipt type, payment method and tax label: ERP = sum of responses, at four decimals | Difference list for the accountant |
| 5 | Every receipt has reached SUF; age of the oldest unsent | Alerts from SECURITY-ELEMENT.md section 9 |
| 6 | Same receipts and totals in ESF, once sent | Difference: accountant and administrator |
| 7 | Every Advance-Refund for a delivery has its final receipt | Finish the second operation |

ESF offers receipt search, details and a daily report, and the verification service has a page about a JSON reply (titles seen in the help menu [4]; content unread). Whether ESF has an export or interface that software may use is UNKNOWN. Until then check 6 is manual.

## 13. What the ERP stores, and the product test

| Record | Content |
|---|---|
| Operation | Unique key, sale or advance, kind, order, state, shop, till, cashier |
| Attempt | `RequestId`, exact request bytes, hash, baseline number, `uid`, times, HTTP status, raw reply also for errors, state changes with user |
| Receipt | Raw response unchanged; separately the searchable fields: PFR number, `signedBy`, `totalCounter`, PFR time, type, total, `taxItems`, URL, reference |
| Print | Each print: time, printer, result, original or copy |
| Rates | Every group seen, per L-PFR, with dates |
| Evidence | Decisions from `HUMAN_REVIEW` |

Records are append-only. Unique constraints: operation key; `RequestId`; (`signedBy`, `totalCounter`); one open attempt per element; one signed attempt per operation. No PIN or PAC anywhere. Retention: accountant (U-26).

**Legacy (VERIFIED from the DDL export):** `RM_ZAGLAVLJE_VEZA_PU` has columns for most response fields, the journal and the sent content, but **no column named for a `RequestId`**. How ACIS handles a lost reply is therefore UNKNOWN; ask Art Computer. Import the existing rows as history, with counters, so that check 1 has a starting point.

**Product test before counter proof is switched on** (on the vendor's test setup, never on a production card):

1. Same `RequestId` sent twice, same and different content: what happens?
2. Lookup after sign, after 1, 5, 10 and 100 more receipts, after a restart, after card removal.
3. Kill the L-PFR at random moments, 500 times: does `lastInvoiceNumber` always equal the last receipt signed **by the card**, also when the L-PFR died before storing it? The next receipt's `totalCounter` shows it.
4. Form of "not found". Maximum processing time.
5. 48 hours without internet: does it still issue?

### Mock PFR: required behaviour

Real HTTP server, endpoints of section 4, JSON of sections 5 and 6, clearly invented JIDs, unusable verification URL. It keeps its own list of signed receipts as the truth for the tests.

| Setting | Values |
|---|---|
| Repeated `RequestId` | signs again / returns the first / rejects with 2899 |
| Lookup | keeps N (default 5) / lost at restart / always empty |
| Not found | 204 / 200 `null` / 200 empty / 404 |
| Fault point | before reading, before signing, after signing before reply, half a reply, reply after the client's timeout |
| `lastInvoiceNumber` | correct / delayed / missing |
| Card, PIN, limit, clock, rates | each code of section 7; second rate group with a future `validFrom` |
| Wrong PIN | HTTP 423 / HTTP 200, both with 2100 |

**Acceptance:** for every combination of repeated-`RequestId`, lookup, not-found and fault setting, and every moment P-1 to P-10, the mock's list holds at most one signed receipt per operation, and every signed receipt is known to the ERP or shown as open. With `lastInvoiceNumber` set to delayed, counter proof must be off; the same run with it on must be caught by daily check 1.

## 14. Feed an approved ESIR, or build our own

| | A. ERP feeds an approved ESIR | B. Own ESIR |
|---|---|---|
| Approval | Vendor's | Ours: application, samples, technical and administrative review. Own-use, non-transferable approval exists ([1] 7.2.2, class 4, VERIFIED) |
| Each change of function or receipt look | Vendor's work | New review ([1] 7.9, VERIFIED) |
| Resale of NexORIS to others | Not affected | Needs a transferable approval |
| PFR protocol, printing, 30-day journal | Vendor | We build and maintain all of [1] section 7.4.2 |
| Control over failure handling | Only what the vendor's interface offers. A second place for lost replies: ERP to ESIR | Full |
| Main risk | Vendor interface cannot answer "was operation X issued?" | Time, approval effort, permanent responsibility |

**Recommendation (PROPOSED, owner decides by ADR): A**, in line with the regulatory baseline. Do not develop an L-PFR in either case.

**To clarify first.** ESIR is defined as the element in which the taxpayer enters sale data and from which the receipt is issued. "ERP module" is a listed ESIR type, import of transactions from a file is a listed optional function, and the type **"middleware" was removed in version 1.10** ([1], VERIFIED). So it is not certain that an ERP which prepares the whole receipt and passes it to an approved ESIR stays outside approval. Ask the Tax Administration in writing.

### Contract boundary

The same port in both designs. No PFR or vendor names cross it.

| Operation | Result |
|---|---|
| `Issue(operationKey, document)` | `Signed(receipt)`, `Rejected(reasons)` or `Unknown`. Same key with the same content returns the current state; other content is an error |
| `Find(operationKey)` | `Signed`, `NotSigned(proof)` or `Unknown`. Empty is never translated to `NotSigned` |
| `GetReadiness()` | Ready or reason, element, last number, rates, unsent count and age |
| `ListIssued(element, from, to)` | All receipts, for reconciliation |
| `Print(receipt)` | Print state; never issues |

In A the ESIR owns sections 4 to 9 and our adapter keeps the operation record and the same states towards the ESIR. In B we own everything.

An ESIR vendor's interface is **UNKNOWN until the product is chosen (U-18)**. Interfaces differ: one has the caller return the earlier `invoiceResponse` to print again without issuing [10]. Minimum conditions for purchase:

1. Accepts our operation key and refuses a second receipt for it, permanently, also after restart.
2. Answers by that key, and distinguishes "not issued" from "not known".
3. States in writing how it treats a lost PFR reply and a repeated `RequestId`.
4. Lists all receipts for a period with the full PFR response, including copies and training.
5. Prints again without issuing.
6. Issues without internet and without our centre; states for how long (48-hour question).
7. Reports PFR codes unchanged.

## 15. Open questions

| # | Question | Who |
|---|---|---|
| 1 | What must a PFR do with a repeated `RequestId`? How long must the lookup work? Does it work on the V-PFR? | Tax Administration |
| 2 | Compare sections 4 to 7 with the official pages [4] in a browser and save them with version and date | Administrator or owner, 30 minutes |
| 3 | Does an ERP that feeds an approved ESIR need approval itself? | Tax Administration, lawyer |
| 4 | Product, version, interface, number of tills per L-PFR (U-18) | Owner |
| 5 | Product test answers from section 13, including 48 hours offline | ESIR and L-PFR vendor |
| 6 | Is one L-PFR for several tills acceptable today? | Tax Administration, vendor |
| 7 | May the goods leave while the receipt is `UNKNOWN`? | Lawyer |
| 8 | Printing an original again after a failed print | Tax Administration, accountant |
| 9 | Refund and advance closing after a rate change | Accountant |
| 10 | Export or interface for ESF data; use of the JSON verification reply | Tax Administration |
| 11 | How does ACIS react to a lost reply, and does it store the `RequestId`? | Art Computer |
| 12 | Meaning of `invoiceNumber` and the ESIR number; instant payment code; numbers or names for enumerations | Vendor, [4] |

## 16. Not checked

- Bodies of the official protocol pages, status codes, scenarios with stable and unstable internet, QR, verification URL and development L-PFR.
- The text of the ESIR manual test instruction: the page has only a title. The Technical Guide was read in its June 2021 version; the current version has no visible file.
- Section 9 examples at the end of [1] (last 16,300 characters).
- The V-PFR address, its headers, errors and lookup, from any official source.
- Vendors' statements were not tested. [6] is written for other countries.
- Only the endpoint list, the lookup test [2] and the questionnaire [1] were read more than once.
- The hourly WebFetch budget ran out several times; a planned second reading of the L-PFR items in [1] was not made.

## 17. Sources

All read 2026-12-23. "Copy" is the date of the stored copy where the tool gave one.

1. [Technical instruction for the review of ESIR and L-PFR, version 1.17, 9.8.2024](https://purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf) (Z). Copy 2026-12-23. "ESIR n.m" and "L-PFR n.m" are items of the self-assessment lists in 7.4.2 and 7.4.3
2. [Technical instruction for manual testing of L-PFR, version 1.0, dated 12/02/2021](https://www.purs.gov.rs/upload/media/2025/2/4/374556/RucnoTestiranjeLPFR-a_v10.pdf) (Z). Copy 2026-12-15
3. [Technical Guide, June 2021](https://purs.gov.rs/sw4i/download/files/box/_id_28455/Tehnicki%20vodic.pdf) (Z), possibly superseded. Copy, date unknown
4. Official help (Z), menus only: [help tree](https://tap.suf.purs.gov.rs/Help/view), [menu that lists the protocol pages](https://tap.suf.purs.gov.rs/Help/view/505069671/UID/en-US). Not readable, server error: [Create Invoice](https://tap.suf.purs.gov.rs/Help/view/1672078854/Create-Invoice/en-US), [sandbox copy](https://tap.sandbox.suf.purs.gov.rs/Help/view/1672078854/Create-Invoice/en-US), [POS to SDC protocol, sandbox](https://tap.sandbox.suf.purs.gov.rs/help/view/1174511688/POS-to-SDC-Protocol/en-US), [protocols as PDF](https://tap.suf.purs.gov.rs/help/Home/ExportToPdf?hash=858550583&all=true&file=Protocols)
5. [Infodata L-PFR manual](http://infosu.co.rs/infodata/download/Lpfr/LPFR_Cir_Dokum.pdf) (S, Serbian vendor), no version or date
6. [FiscoBridge SDC API reference](https://help.fiscobridge.com/docs/sdc/api-reference) (S, same protocol in other countries). Copy 2026-12-22
7. [BokaLPFR manual 1.2, October 2026, software 1.5.1](https://www.bokalpfr.rs/docs/BokaLPFR-Windows-Korisnicko-uputstvo.pdf) (S, Serbian vendor)
8. [TaxCore instructions for E-SDC developers, v2.6](https://www.link247.com.au/LinkCustomerSupport/Framework/AttachmentView.aspx?AttachmentID=390594D0-4548-4D84-BF8B-0A7F1F3ECF00) (S, not Serbia; first 100,000 characters)
9. [Manual of the Tax Administration's ESIR app](https://www.neobilten.com/wp-content/uploads/2022/01/ESIR-Poreska-uprava-RS.pdf) (T, January 2022 by path). Copy 2026-12-22
10. [Teron ESIR API](https://api.teron.rs/) (S, Serbian vendor). Copy 2026-12-23
11. [NG eFiscal manual](https://ngcommerce.io/efiscal/dokumentacija/korisnicko-uputstvo.pdf) (S, Serbian web ESIR with V-PFR)
12. [TaxCore instructions for POS developers, Fiji, v2.3](https://www.frcs.org.fj/wp-content/uploads/2018/04/TaxCore-Technical-Instructions-for-POS-and-cash-Register-Developers-v.2.3.pdf) (S, older protocol). Copy 2026-12-23
13. [TaxCore help, Get Last Signed Invoice](https://tap.sandbox.taxcore.online/help/view/148373445/Get-Last-Signed-Invoice/en-US) (S, description only). Copy 2026-12-23
