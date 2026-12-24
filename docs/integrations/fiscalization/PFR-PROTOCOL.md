# ESIR to PFR protocol and failure handling

**TASK-0005-002. Status: draft, revised against the originals, for review.** Read 2026-12-23. Specification only; nothing was sent to any system.

What a developer must not get wrong:

1. **`RequestId` does not protect against duplicates.** Official text only shows that a receipt can be looked up by it. One vendor signs a second receipt when it is repeated, another rejects it. Never send the same request twice.
2. Save the intent, the frozen request and the `RequestId` to disk **before** sending. After a lost reply, the state is `UNKNOWN`: look up, never reissue.
3. **An empty lookup does not prove that nothing was signed.** Compare the PFR's last receipt number with the number read before sending. Without proof, a person decides.
4. One request at a time per security element, for all tills together. Otherwise the comparison in point 3 is worthless.
5. Save the complete response before printing. A printer fault never leads back to the PFR.
6. After an advance the final receipt shows the full value, but its payments hold only the rest (section 5). Check **both** documents of a closing before the Advance-Refund is sent.

## 1. How far to trust this document

- Source marks: **Z** official, **T** publisher's text, **S** secondary (vendor, or the same TaxCore platform in another country). `[n]` is the source list. `VERIFIED` rows were read in the original text; the pictures of [2] were viewed as rendered pages.
- **The official protocol pages are withdrawn from the public help.** The current menu (version 3.6.13.0, 227 articles) does not contain Create Invoice, POS-to-SDC, Get Status or the code list. [2] and the help article for vendors still link to them; the server answers with an error.
- **Step for the owner or the vendor:** get the current protocol through the developer portal, where a registered supplier receives the "technical specification" ([1] 7.1; [4] Resources). Compare sections 4 to 7 with it before anyone codes from them. Registration is a legal act of a company, so no agent does it.
- What remains official is the test instruction for L-PFR [2] with paths, codes, two requests and one full response, and the questionnaires in [1]. Its examples date from 2020 and 2021. Limits, most code meanings and the status fields stay `REPORTED` from vendors [5][6][7].

Official texts that disagree:

| Subject | One text | Another text | We do |
|---|---|---|---|
| Error format | Codes come as `text/plain` ([2] p. 20) | ESIRs built on the development L-PFR expect JSON (same page) | Read both |
| ESIR's searchable receipt list | Mandatory, 30 days ([1] ESIR 10.16) | Marked optional ([4] ESIR test) | Mandatory |
| ESIR time | Off for everything except Advance-Sale ([4] ESIR test) | Optional elsewhere ([4] ESIR time) | Send only on Advance-Sale |
| Optional buyer field | A frequent mistake outside Sale-Sale ([4] ESIR test) | Code `60:` is prescribed on a Sale-Refund ([1] 9.4, 9.8) | Follow [1] |

Not repeated here: receipt rules, buyer codes and advances in [RULES.md](RULES.md); card, PIN, limit and readout in [SECURITY-ELEMENT.md](SECURITY-ELEMENT.md). Decision background: [ADR-0009](../../adr/0009-isolated-regulatory-adapters.md).

TaxCore names: POS = ESIR, SDC = PFR, E-SDC = L-PFR, V-SDC = V-PFR, SE = security element, UID = JID ([4] vendor article).

## 2. Roles and topologies

| Component | Does | Does not |
|---|---|---|
| ERP | Owns the sale, prices, customer, reconciliation | Sign, compute the binding tax, touch the card |
| ESIR (approved) | Builds the request, prints or delivers the receipt, keeps a searchable list for at least 30 days ([1] ESIR 10.16) | Issue anything without PFR data, or change PFR data ([1] ESIR 9.1 to 9.3) |
| PFR (approved) | Checks labels, computes tax, has the element sign, returns the receipt, sends data to SUF | |
| SUF | The Tax Administration's system: rates, commands, readout, verification | |

| Topology | Allowed | Source | Label |
|---|---|---|---|
| ESIR and L-PFR on one computer, or in one product | Yes | [1] ESIR 5.4, L-PFR 3.3 | VERIFIED |
| Several ESIRs, one L-PFR on the LAN | Yes: a device is one PFR with one or more ESIRs. ESIR must support Wi-Fi, other links are optional | [1] 1.1, ESIR 6 | VERIFIED |
| The same, technical advice | An older TaxCore manual says that several POS per E-SDC "shall be avoided"; a Serbian vendor supports it on wired LAN, not Wi-Fi | [8] p. 14, [5] | REPORTED, conflicting |
| ESIR to V-PFR | Yes, only with a constant internet connection | [15] Art. 6(3) | VERIFIED |
| Shops with V-PFR only | No. Each premises needs a local processor, unless the seller trades only online. The V-PFR may be an additional path | [15] Art. 6(4), [14] | VERIFIED |
| One L-PFR for several shops over VPN | No, same rule; a VPN fault would also stop sales | [15] Art. 6(4) | PROPOSED reading, lawyer |
| ESIR using L-PFR and V-PFR at once | The Tax Administration's own app uses one at a time | [9] | VERIFIED for that app only |

**Offline.** The L-PFR keeps issuing without internet and sends when it returns, oldest first ([1] L-PFR 10.1, 15.2; [4], VERIFIED). Four things end offline work, whichever comes first:

| Limit | Value | Label |
|---|---|---|
| Legal | 5 days after each receipt ([15] Art. 8) | VERIFIED |
| Card | Amount limit. The receipt that crosses it is still signed, the next one is refused until readout ([2] pp. 5-8) | VERIFIED, amount UNKNOWN |
| Clock | Correction over NTP is required at least every 48 hours ([1] L-PFR 11). **One product stops issuing after 48 hours without a time check, code 1999** [7] | Rule VERIFIED, stop REPORTED |
| Storage | Product-specific; the documentation must state it ([1] L-PFR 10.6) | VERIFIED |

So a shop may stop after two days, not five (U-14). Ask before buying a product.

**PROPOSED for a shop:** one L-PFR per till is simplest, because no till can disturb another. One local *issuing service* per shop is the only client of all its L-PFRs, serialises the requests per element, and holds **the one operation store of the shop**. Separate stores per till could not see the same sale issued twice. A till that is cut off from the service cannot issue, so the service needs its own recovery plan. A spare device is still needed.

## 3. Transport and authentication

| | L-PFR | V-PFR |
|---|---|---|
| Protocol | HTTP with JSON ([1] ESIR 10.14; [4]), VERIFIED | HTTPS with JSON ([1] ESIR 10.15; [4]), VERIFIED |
| Base address | IP address and port from the product's manual ([9]), VERIFIED. Example `http://127.0.0.1:<port>/api/v3` | Configured automatically from the certificate ([9]). The sandbox address is published ([4] VSDC submitter); the production address is UNKNOWN |
| Who signs | The taxpayer's card in the L-PFR | An element built into the V-PFR ([4] PFR number) |
| Client proves itself with | PIN, once until the card is taken out or the L-PFR restarts ([4] PIN; [1] L-PFR 18.4) | Client certificate, checked by both sides, and PAC: 6 characters, capitals and digits ([4]) |
| Where the PAC goes | Not applicable | Header named `PAC`: HYPOTHESIS, settled by the current protocol |
| Internet | Not needed to sign | Needed for each receipt |

- The PIN must not be stored outside RAM and must be entered again after a restart ([1] L-PFR 18.4, VERIFIED). No unattended restart is possible.
- ESIR and PFR must authenticate each other at start ([1] ESIR 10.2). For the L-PFR the official test does this by connecting and entering the PIN ([4] ESIR test, VERIFIED); nothing else is described. PROPOSED in addition: stop if the `uid` in the status is not the element registered for the till.
- No other login is described in [2]. Anyone who reaches the port can issue receipts once the PIN is entered, the PIN travels unencrypted, and five wrong PINs lock the card (SECURITY-ELEMENT.md section 5). **Localhost is not enough:** every program on the machine reaches the port, and perhaps a web page opened there (HYPOTHESIS; settled by the vendor's answer or a test). PROPOSED:
  - Bind to localhost. On a LAN, a firewall rule admits only the issuing service.
  - Enter the PIN only on the machine that runs the L-PFR, never over the LAN.
  - No general web browsing and no foreign programs on that machine.
  - Ask the vendor: can the port be bound, can callers be restricted, and is the `Origin` header checked?
  - Never log the body of `/pin` or the `PAC` header, also not in a proxy or trace.
- **PIN count (PROPOSED).** The ERP counts an attempt before it sends it, so a crash or a lost reply counts too. `0100` resets the count; `1300` (no card) does not count. After two failures a manager has one attempt, after that nobody: spare card. `0100` resets only this count of the ERP. Whether it also resets the count on the card is UNKNOWN (SECURITY-ELEMENT.md section 13, question 7), so the failures may add up to the five that lock the card. A second count therefore runs from the registration of the card and is never reset; every wrong PIN alerts the manager with that total.

**Client rules (PROPOSED):**

- Turn off every automatic retry, redirect and proxy, including those inside the HTTP library, resilience packages and gateways. Prove it by counting requests at the mock.
- One new connection per `POST /invoices`; do not reuse pooled connections.
- Reply timeout configurable, start with 30 s. An old TaxCore manual used 10 s ([12] S). A timeout means `UNKNOWN`, not failure.
- Never cancel a sent request because the user closes the window.

## 4. Endpoints

Paths are relative to the server. Paths and codes marked Z are from [2] TEST3 to TEST8, VERIFIED; the rest is REPORTED from [5] and [6].

| Call | Request | Reply | Use |
|---|---|---|---|
| `GET /api/v3/attention` | none | 200 (Z; the path is from [5][6]) | Is the service running? Says nothing about the card |
| `GET /api/v3/status` | none | 200 (Z) also without a card. `gsc` holds 1300, 1500, 0210 without a card; 1500, 0210 before the PIN; 0100 when ready | Readiness, last receipt number, rates |
| `GET /api/v3/environment-parameters` | none | Authority data, time server, languages. Without a card 400 with 1300 (Z) | At start |
| `POST /api/v3/pin` | Four ASCII digits as the raw body [5] | Z: 0100 with 200; wrong PIN 2100 with **423**; no card 1300 with **200** | Once per start. Never automatic |
| `POST /api/v3/invoices` | JSON, section 5 | 200 with the signed receipt. Without a card 400 with 1300; before the PIN 1500 (Z) | Issue one receipt |
| `GET /api/v3/invoices/{requestId}` | none | The receipt signed for this `RequestId`. Without a card 400 with 1300 (Z), so **recovery needs the card** | Recovery after a lost reply |

| Header | Rule | Label |
|---|---|---|
| `RequestId` | Optional, created by the ESIR ([4] VSDC submitter). At most 32 characters [6][10]. **We always send it:** 32 hexadecimal characters, new for each attempt | Optional VERIFIED; length REPORTED; use PROPOSED |
| `Accept-Language` | Language of the journal. Send exactly one: `sr-Cyrl-RS`, `sr-Latn-RS` or `en-US` [7]. Unsupported value: 406 [5][7]. We send `sr-Cyrl-RS`, because the official type marks are Cyrillic (section 6) | Values REPORTED; choice PROPOSED |
| `Content-Type` | `application/json` for requests; codes come back as `text/plain; charset=utf-8` or as JSON ([2] p. 20) | VERIFIED |
| `Accept` | `application/json` [5] | REPORTED |

**Always read both the HTTP status and the body:** 1300 arrives with 200 on one path and 400 on another.

### What is known about `RequestId`

| Statement | Source | Label |
|---|---|---|
| A receipt can be issued with any request identifier, and "Get last signed invoice" with that identifier must return it | [2] p. 13, Z | VERIFIED |
| Whether a repeated POST with the same identifier returns, rejects or signs again; how long and after what events the lookup works | Not in [1], [2] or any help article | **UNKNOWN** |
| Product A: "Re-sending a create request with the same RequestId signs a second fiscal invoice" | [6] S | REPORTED |
| Product B: rejected with 2899 if the content differs or the first attempt ended unclear | [7] S | REPORTED |
| Product B: an empty lookup means that the signing outcome is **not established** | [7] S | REPORTED |
| How many receipts can be looked up: five most recent per certificate in product A | [6] S | REPORTED |
| Not found is reported as 204 [6] or `null` [5]; other forms are possible | S | REPORTED |
| V-PFR takes the `RequestId` | [4] VSDC submitter, Z | VERIFIED |
| V-PFR supports the same lookup | One ESIR vendor relies on it [11] S | REPORTED |
| The receipt itself does not contain the `RequestId` | [2] p. 23 | VERIFIED |

Consequences: look up immediately, before any other receipt pushes the wanted one out, and never build on the behaviour of a repeated POST. ADR-0009 quotes a SEF rule that a repeated call returns the first answer. **That rule must not be carried over to the PFR.**

## 5. Request: `POST /api/v3/invoices`

Names are VERIFIED from the requests in [2] pp. 22-24 and [1] section 9. Limits are from [5] and [6], REPORTED, unless marked. Required: Y yes, C conditional, N no.

| Field | Type and limit | Req. | Notes |
|---|---|---|---|
| `dateAndTimeOfIssue` | ISO 8601 | C | "ESIR time". Only on an Advance-Sale whose money arrived on an earlier day ([1] ESIR 16.5, 9.2). Otherwise omit |
| `cashier` | Text, 50 | N | Cashier identification must be on the receipt ([1] ESIR 16.3), so always send it |
| `buyerId` | ASCII, 20 | C | Codes in [1] 9.8 and RULES.md section 5. Do not send an empty string (2805 in [6]) |
| `buyerCostCenterId` | Text, 50 | C | Optional buyer field; only with `buyerId` ([1] ESIR 16.4) |
| `invoiceType` | 0 Normal, 1 Proforma, 2 Copy, 3 Training, 4 Advance | Y | Z: [4] JSON reply. Normal = Промет |
| `transactionType` | 0 Sale, 1 Refund | Y | Z. In a refund all amounts are sent **positive** ([1] 9.3, 9.6) |
| `payment[]` | At least one | Y | `amount` decimal, `paymentType` below |
| `invoiceNumber` | Text, 60 | Y for us | **The ESIR number: approval number and software version, for example `123/1.0`, and no other value** ([1] ESIR 16.5; [4] ESIR test). **Never our sale number** |
| `referentDocumentNumber` | Text, 50, `requestedBy-signedBy-number` | C | Copy, refund, and sales after an advance or proforma ([1] ESIR 10.12, 10.13, 16.6, VERIFIED) |
| `referentDocumentDT` | ISO 8601 | C | PFR time of the referenced receipt, only together with the number. **Refund and copy: always. Sale (AP, PP): rule below** |
| `items[]` | At least one; 250 must be supported, 500 recommended [5] | Y | |
| `options` | `omitQRCodeGen`, `omitTextualRepresentation`: `"0"` or `"1"` (Z) | N | Leave the journal on: section 9 needs it. The QR may be omitted only if we draw it from the URL |

- **`invoiceNumber`.** That this field is the printed ESIR number follows from [2], where the request sends `null` (p. 24) and the journal shows an empty "ЕСИР број" (p. 27); vendor [7] says it directly. Consequence: **no field of a receipt carries our sale key.** The link between sale and receipt exists only in our store, through the `RequestId`.
- **`referentDocumentDT` selects the tax rates.** Without it the PFR uses its current time and today's rates, which breaks a refund of an old receipt after a rate change ([4] ESIR test). The L-PFR refuses a label that was not active when the referenced document was issued ([1] L-PFR 18.2). VERIFIED.
- **When to send it (PROPOSED).** The help page "Референтно време" names only refunds and copies, but the official advance examples show the time on AP and PP too ([1] 9.1.2, 9.1.3, VERIFIED). On a new sale it could select old rates.

| Receipt | `referentDocumentDT` | Labels are checked against |
|---|---|---|
| Refund, copy | Always. Without it the ERP refuses to send | The group valid at that time. If neither the status nor our stored groups contain it, the PFR decides (2310) |
| AP or PP with a reference | Sent, as long as no newer rate group has become valid since that time. Otherwise **stop, nothing is sent**, until the Tax Administration has answered (section 15) | The current group |

| `items[]` | Type and limit | Req. |
|---|---|---|
| `name` | Text, 1 to 2048. The unit belongs in the name ([1] ESIR 16.8) | Y |
| `gtin` | 8 to 14 characters. ESIR must support it ([1] ESIR 10.11); omit it when there is none | C |
| `quantity` | Decimal(14,3), at least 0.001 | Y |
| `unitPrice` | Decimal(14,2), gross, **after discount** ([4] issuing in ESF), not used for tax | Y |
| `totalAmount` | Decimal(14,2), gross line value, used for tax ([1] L-PFR 10.16) | Y |
| `labels` | At least one, no duplicates; must exist in the rates that apply to this receipt (2310) | Y |

`paymentType`: 0 other cashless, 1 cash, 2 card, 3 cheque, 4 transfer, 5 voucher, 6 instant payment ([1] ESIR 10.7; [4] JSON reply, VERIFIED). Several entries, also of the same type, are allowed. The official examples use numbers and names side by side (`"invoiceType": 0, "transactionType": "Sale"`); send numbers unless the product says otherwise.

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

**Checks before saving the intent (PROPOSED):** every limit above; label in the rates that apply; `totalAmount` = quantity x price after discount, rounded half up to 2 decimals (official cases: 0.123 x 9.90 = 1.22; 0.123 x 9.95 = 1.22 [4]); reference and its time as above; payments as below. Serialise decimals as numbers with a dot and never through binary floating point.

**The PFR does not check payments:** in [2] pp. 24-25 a receipt over 21.10 with 20.00 paid was signed. So the ERP must (PROPOSED):

- `due = total - A`. `A` is the total of the signed Advance-Refund that this PP refers to, **read from the store, never typed**. For every other receipt and reference `A = 0`. `A` must lie between 0 and the total.
- **The Advance-Refund must be the closing of this order:** saved together with the PP as one task, before it was sent. An AR that returned money, or that cancels a receipt, lowers no amount due.
- **One Advance-Refund serves one PP.** Another PP that refers to it is refused, whatever the state of the first, unless the first is `CANCELLED` or was cancelled by a refund. That refund is itself stopped below until question 13 is answered, so for now there is no second PP.
- **An AR may not exceed the open balance of its chain:** all AP minus all AR already issued. The chain is everything linked by references in either direction, because several refunds may refer to the same AP ([1] p. 43; its text names PR, probably AR is meant, RULES.md section 6). A receipt cancelled as in RULES.md section 7, and the receipt that cancels it, are both left out; only a whole receipt can be cancelled, and only once. **An AR that a PP refers to, also a planned one, cannot be cancelled alone: stop, accountant.** Otherwise the advance is open again while the PP still uses it. Example: order 120,000, AP 50,000, AR 20,000 returned. The closing AR is 30,000; 50,000 would credit 20,000 twice.
- Advances from before our records belong to the balance too ([1] 9.1.3: 30,000 in old documents and 25,000 in AP are closed with one AR over 55,000, VERIFIED). Their amount is entered once as history, with evidence. Without it, stop.

| Receipt | Rule for the sum of `payment[]` |
|---|---|
| Sale | At least `due`. The excess is change and may not be higher than the cash part. Official example: 400.00 for 349.90, change 50.10 ([1] ESIR 16.9) |
| Refund (PR, AR) | Exactly the total. No change |
| PP with an advance and `due` = 0 | **Stop:** [1] 9.1.2 shows "за уплату 0", but which payment line to send is UNKNOWN (section 15) |
| Refund or copy of a PP that had an advance | **Stop:** its payments are lower than its total, and what to send is an open question (section 15) |

Example: wardrobe 120,000.00, advances 80,000.00. The PP carries 120,000.00 in items and 40,000.00 in payments; 39,999.99 is refused.

**Closing an advance:** the AR takes the open balance, or less at a partial delivery (RULES.md section 6). Both documents pass all these checks, and the labels of the PP are in the current rates, before the Advance-Refund is sent. Afterwards an error in the PP would leave the advance closed without a final receipt.

### Rounding

The PFR rounds sums to **four decimals, half up** ([1] L-PFR 16.4, VERIFIED). Receipt text shows two ([2] p. 23). For a gross amount `T` and rate `r`, tax = `T x r / (100 + r)`: the official response has 68.46 at 9 % and 5.6527, which fits. The order of summing and rounding over several lines is a HYPOTHESIS.

| Gross | Rate | Tax |
|---|---|---|
| 120000.00 | 20 | 20000.0000 |
| 10.00 | 20 | 1.6667 |
| 99.99 | 10 | 9.0900 |
| 0.01 | 20 | 0.0017 |

The ERP recalculates as a check only. The amounts in `taxItems` are the ones on the receipt. If only the **tax amounts** differ, the receipt stays valid and signed; raise an alert. Another `totalAmount` means that the reply may not be ours: `HUMAN_REVIEW` (section 9).

## 6. Response

Field names are VERIFIED from the full response in [2] p. 23, except `district`, which that example prints as a second `address`. Store all of it, unchanged.

| Field | Meaning |
|---|---|
| `requestedBy`, `signedBy` | JID of the requesting and of the signing element. **L-PFR: both are the same card. V-PFR: they differ** ([4] PFR number, VERIFIED) |
| `sdcDateTime` | PFR time, the official time of the receipt. Local time with offset and seven decimals in the example: keep the raw text |
| `invoiceNumber` | `requestedBy-signedBy-totalCounter`, the PFR number |
| `totalCounter` | All receipts of **this pair** of JIDs, of every type including copies, training and proforma; grows by 1 ([4] PFR number, counter, VERIFIED) |
| `transactionTypeCounter` | Receipts of this type for the same pair |
| `invoiceCounterExtension` | **Receipt type**, two letters, table below |
| `invoiceCounter` | `transactionTypeCounter/totalCounter` followed by the two letters, for example `6/16NS` |
| `totalAmount`, `taxItems[]` | Total; per label `label`, `categoryName`, `categoryType` (0 on net, 1 on total, 2 per quantity [5][6]), `rate`, `amount` |
| `taxGroupRevision` | Which set of rates was used |
| `verificationUrl`, `verificationQRCode` | Link, and image in Base64 (GIF in [5], PNG in [6]: detect it) or `null` |
| `journal` | Finished text of the receipt |
| `encryptedInternalData`, `signature` | Base64, opaque |
| `businessName`, `tin`, `locationName`, `address`, `district`, `mrc` | Seller data from the element, and the registration code of the L-PFR |
| `messages` | Text to show; `Success` in the example |

**The type has no field of its own; read it from `invoiceCounterExtension`.** Official marks ([4] receipt types), sale / refund:

| Normal | Advance | Training | Copy | Proforma |
|---|---|---|---|---|
| ПП / ПР | АП / АР | ОП / ОР | КП / КР | РП / РР |

English-language output shows other letters (`NS` in [2] and [4]; `CR`, `TS` in [5]). The product test records the ten marks for the language that we send. A mark outside that table does not match; section 9 says how a manager can still accept the receipt.

**Journal and QR.** Print PFR data without omitting or changing anything ([1] ESIR 9.2, 9.3). Advertising goes only outside the start and end lines ([1] ESIR 16) and in a smaller font ([13] Art. 12). Copy, proforma and training carry the "not a fiscal receipt" text at least twice as large ([1] ESIR 16.10). QR size 40 x 40 to 50 x 50 mm, without a picture or logo ([13] Art. 10); on an electronic receipt a link replaces it. All VERIFIED. Treat `verificationUrl` as opaque: encode exactly that text, never build or shorten it. Without it a receipt is not fiscal ([4]), and a wrong QR can bring a one-year ban (RULES.md section 11).

**Public check of a receipt** ([4] JSON reply, VERIFIED). `GET` on the `verificationUrl` with `Accept: application/json` needs no login and returns the request, the counters, the journal, `isValid` and `refundStatus`. It cannot recover a lost reply, because the URL is in the reply. **Do not call it for receipts that the L-PFR has not sent yet:** a scan delivers part of the data, and the official daily report is then incomplete until the readout ([4] daily report).

**Error body** [6], REPORTED:

```json
{ "message": "Bad Request",
  "modelState": [{ "property": "items[0].labels", "errors": ["2310"] }] }
```

Several errors can come together. Codes may also arrive as plain text.

### Status object

REPORTED [5][6]; [1] and [2] name the command and the codes but not the fields.

| Field | Use |
|---|---|
| `isPinRequired`, `auditRequired` | PIN needed; readout needed (75% of the card limit) |
| `uid` | Element in use. Compare with the register |
| `lastInvoiceNumber` | **Baseline for recovery**, rules below |
| `sdcDateTime` | Compare with the till's clock |
| `gsc[]`, `mssc[]` | Codes from section 7 |
| `currentTaxRates`, `allTaxRates` | Groups with `validFrom`, `groupId`, `taxCategories[]` (`name`, `categoryType`, `orderId`, `taxRates[]` with `rate` and `label`) |
| `supportedLanguages`, `protocolVersion`, `softwareVersion`, `hardwareVersion`, `secureElementVersion`, `deviceSerialNumber`, `make`, `model`, `taxCoreApi` | Diagnostics; record on change. `deviceSerialNumber` is saved in each attempt: no counter proof after a change of device |

**`lastInvoiceNumber`:**

| Case | Rule (PROPOSED) |
|---|---|
| Format | The PFR number, `UID-UID-n` (`CL4KBJCE-CL4KBJCE-1` in [5]). Both JIDs must be the expected `uid`; use the digits after the last hyphen. A bare number is accepted only if the product documents it. Anything else is "missing" |
| New card | Vendor [6] says "or empty". The administrator registers a new element with the start value 0 and the evidence for it. Only then does empty, `null`, absent or `0` count as 0, and only when issuing, **never during recovery**. The first receipt must be number 1 |
| Card with history | The start value is the last number from ESF or the old system. Empty is "missing" |
| Missing when issuing | Stop before the intent is saved. Nothing is sent |
| Lower than the ERP's last known number | Alert, also in the daily check; counter proof off for this product. Issuing may go on, with the known number as baseline |
| **Product without this field** | **Fails selection.** Without it, neither a lost nor a foreign receipt can be noticed |
| V-PFR | The status example in [5] does not contain it. So the V-PFR never has counter proof, and an empty lookup goes to `HUMAN_REVIEW` |

Whether a product updates the number straight after signing and keeps it after a restart is **UNKNOWN**: product test, section 13.

## 7. Codes and ESIR reaction

On an error the L-PFR sends nothing but the code. A code outside the official list is allowed only if the product's manual defines it ([1] L-PFR 18.1, VERIFIED), as 2410, 2820 and 2899 in [7]. The list itself is withdrawn; official text in hand names only the codes marked Z. An unlisted code on `POST /invoices` always means `UNKNOWN`.

"On POST" says what the code means as a reply to `POST /invoices`. **Rejected** = refused before signing, still confirmed by one lookup. **Unknown** = go to section 9.

| Code | Meaning | On POST | ESIR reaction (PROPOSED) |
|---|---|---|---|
| 0000 | All OK | Only with a receipt body | None |
| 0100 | PIN correct (Z); also the ready state in `gsc` | n/a | Continue |
| 0210 / 0220 | Internet available (number Z, meaning [5][6]) / not available | n/a | 0220: show the age of the oldest unsent receipt |
| 1100 | Storage 90% full | Read the body | Continue, alert, readout |
| 1300 | No card (Z) | **Unknown**: card may have been pulled during signing | Insert the card, PIN, then section 9 |
| 1400 | 75% of the card limit | Read the body | Continue, alert, readout |
| 1500 | PIN required (Z) | Rejected | Ask for the PIN |
| 1999 | Undefined warning; vendors link it to the clock | **Unknown** | Block; check the clock, vendor |
| 2100 | Wrong PIN (Z) | Rejected | No automatic retry |
| 2110 | Card locked by PIN | Rejected | Block; spare card |
| 2210 | Element locked until readout | Rejected | Block; readout, then a new attempt |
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

- Rates come only from the PFR or SUF configuration; no others may be used ([1] ESIR 12.1, 12.6). The L-PFR receives them by command at initialization or on change, **with an effective date and time** ([1] L-PFR 10.17), and refuses unknown or inactive ones ([1] L-PFR 18.2). An L-PFR without internet gets the command on a USB stick ([4] commands). VERIFIED.
- If two groups have the same date, the one with the higher `groupId` applies ([8] p. 31, REPORTED).
- PROPOSED: read `status` at start, before each receipt (it is also the baseline) and store each new `groupId` with its dates. `allTaxRates` shows future rates: warn the office when a new one appears.
- The ERP maps product to tax category to label. A label without a mapping blocks the sale; there is no default.
- If the rate changes while a cart is open, recalculate and show the new price before saving the intent. After signing, compare `taxGroupRevision` and `taxItems` with the expectation.
- An L-PFR that was offline may not have the new rates. Before the effective date, confirm that each L-PFR lists them.
- Refund **after** a change: `referentDocumentDT` selects the old rates (section 5). Closing an advance after a change: the Advance-Refund takes the old rates that way, the final Sale refers to today's Advance-Refund and so takes the new ones. Whether that is the right tax is for the accountant. If the change falls between the Advance-Refund and the final Sale, section 5 stops the final Sale: avoid closings over midnight on such a day.

## 9. State machine for one receipt

One **operation** is one legally required receipt: for example "sale 123, final receipt". Its key is unique in the database. An operation has one or more **attempts**; each attempt has its own `RequestId` and a request that is never changed. **At most one attempt may be open, and at most one may ever be signed.** An operation without an open or signed attempt is `PLANNED` (still owed), `REJECTED`, `NOT_SIGNED` or `CANCELLED`. Advance closing is two operations in a fixed order (RULES.md section 6), checked and saved together as `PLANNED` before the first is sent.

**Changing the content.** An operation that is `PLANNED` may get other content as a recorded change (user, time, old content): the customer pays by card instead of cash, or a rate has changed. Its key, its type and the operation it follows stay. After `REJECTED`, `NOT_SIGNED` or `CANCELLED`, a new attempt may carry the same or other content. In every other state other content is an error.

The store must be local to the shop and durable (write reaches the disk before the call returns), because the shop issues without the VPN.

```mermaid
stateDiagram-v2
  [*] --> INTENT_SAVED: request frozen, RequestId, baseline
  INTENT_SAVED --> SENDING: committed before the first byte
  INTENT_SAVED --> CANCELLED: customer leaves, nothing was sent
  SENDING --> INTENT_SAVED: proven that no connection opened
  SENDING --> SIGNED: complete, matching response saved
  SENDING --> CHECK_REJECT: listed pre-signing code
  SENDING --> UNKNOWN: anything else, or program restart
  CHECK_REJECT --> REJECTED: lookup empty, last number not moved
  CHECK_REJECT --> SIGNED: lookup returns the receipt
  CHECK_REJECT --> UNKNOWN: number moved or missing, lookup fails, another receipt, or restart
  UNKNOWN --> SIGNED: lookup returns the matching receipt
  UNKNOWN --> NOT_SIGNED: proof by counter
  UNKNOWN --> SIGNED_NOT_RECOVERED: number exactly +1, lookup empty
  UNKNOWN --> HUMAN_REVIEW: number more than +1, or no proof
  HUMAN_REVIEW --> SIGNED: receipt found and imported
  HUMAN_REVIEW --> SIGNED_NOT_RECOVERED: exists, data incomplete
  HUMAN_REVIEW --> NOT_SIGNED: manager records the evidence
  [*] --> HUMAN_REVIEW: receipt found for a sale that the store lost (F-21)
  SIGNED_NOT_RECOVERED --> SIGNED: full data obtained
  SIGNED_NOT_RECOVERED --> HUMAN_REVIEW: the number belongs to another sale
  REJECTED --> HUMAN_REVIEW: an unexplained number appears
  NOT_SIGNED --> HUMAN_REVIEW: an unexplained number appears
  REJECTED --> [*]: a new attempt, corrected if needed
  NOT_SIGNED --> [*]: a new attempt is allowed
  CANCELLED --> [*]: an owed operation returns to PLANNED
  SIGNED --> [*]: then printing, section 10
```

| State | Lock on the element | What happens next |
|---|---|---|
| `INTENT_SAVED` | Held | Send, or cancel |
| `SENDING` | Held | Wait. After a program restart it becomes `UNKNOWN`, without exception |
| `CHECK_REJECT` | Held | One lookup, then one status: is the last number still the baseline? After a restart also `UNKNOWN`: the saved code is evidence, not a decision |
| `UNKNOWN` | Held | Recovery steps below |
| `HUMAN_REVIEW` | Held | Manager. This till or element issues nothing else until decided |
| `SIGNED_NOT_RECOVERED` | Released | **The operation is closed for issuing.** Get the data from the ESIR or L-PFR journal, or ESF. It stays an open task, and the sale is not completed, until the data is here |
| `SIGNED` | Released | Print; the sale may be completed |
| `REJECTED`, `NOT_SIGNED` | Released | Correct if needed, and create a new attempt with a new `RequestId`. If an unexplained number above the baseline appears: back to `HUMAN_REVIEW` |
| `CANCELLED` | Released | Possible **only** from `INTENT_SAVED`. A plain sale is closed; if the customer returns, the same key gets a new attempt. The cancelled attempt was never sent, but an **earlier** attempt of the operation may have been: if it was `REJECTED` or `NOT_SIGNED` and an unexplained number appears, that attempt goes back to `HUMAN_REVIEW`, chosen by its `RequestId`. **An operation that is owed returns to `PLANNED` and stays on the open list:** after a signed Advance-Refund the final receipt must follow, whatever the cashier cancels. If the unsent Advance-Refund itself is cancelled, nothing fiscal has happened and the whole closing may be dropped |

**Return to `HUMAN_REVIEW`** happens in two cases: from `SIGNED_NOT_RECOVERED`, when a person finds that the assumed number belongs to another receipt; from `REJECTED` or `NOT_SIGNED`, when an unexplained number above the attempt's baseline appears, because it may be this receipt, signed late. This holds also when a later attempt was cancelled. If the operation has several attempts, choose the one whose `RequestId`, time and content fit. Then the found receipt is attached (`SIGNED`) instead of a second one being signed.

1. Wait until the element is free. If another attempt is open, finish that one first; meanwhile this operation stays closed for issuing.
2. In one transaction: take the lock again, mark the number as unexplained if it is not yet, block the element, set `HUMAN_REVIEW`. While such a number is open, the operation gets no new attempt, **also not on another element**.
3. `NOT_SIGNED` is possible only when **every** number above the attempt's baseline is assigned to another receipt or explained, with name and evidence, and the evidence table below is met.
4. Release the element. Then a new attempt may start, if there is still no receipt.

### Issuing

1. Take the lock for the security element. The lock survives a restart: it is the row of the open attempt.
2. `GET status`. Stop unless the card is ready, `uid` is the expected one, the clock is within tolerance, the rates are known and `lastInvoiceNumber` is readable. If it is **higher** than the last number the ERP knows, block: a receipt exists that we cannot explain.
3. In one transaction save: operation key, attempt, `RequestId`, exact request bytes and their hash, `uid`, device serial number, baseline number, time. State `INTENT_SAVED`.
4. Save `SENDING`, then `POST` once.
5. Save the raw response and `SIGNED` in one transaction. Release the lock. Only then print.

**A response matches when all of this holds.** Otherwise `HUMAN_REVIEW`, and the element is blocked.

| Check | Against |
|---|---|
| `requestedBy` = `signedBy` = expected `uid` (V-PFR: `requestedBy` = our certificate) | Attempt |
| `invoiceNumber` = `requestedBy-signedBy-totalCounter` | Itself |
| `invoiceCounterExtension` = mark for the requested type and transaction, and `invoiceCounter` is built from the same values | Table in section 6 |
| `totalAmount` = sum of `items[].totalAmount` | Frozen request |
| `referentDocumentNumber`, if sent, stands complete in the journal ("Реф. број"); no response field holds it | Frozen request |
| `totalCounter` is higher than the baseline | Attempt |

**Type mark, override (PROPOSED).** A genuine receipt with an unknown mark could otherwise never be stored. A manager may accept it with written evidence, for example the vendor's answer, but only if the mark is **none** of the ten: a mark that the table gives to another type is another receipt. JIDs, number, total, reference and baseline can never be overridden. A receipt whose number is already stored for another operation is refused.

**It must be exactly baseline + 1.** A larger step means that the element signed a receipt we do not know: keep this one as `SIGNED`, block the element and look for the missing number at once. With the V-PFR, count per pair of JIDs; whether its signing element can change between receipts is UNKNOWN.

### Recovery from `UNKNOWN`

| Step | Do | Result and next step |
|---|---|---|
| R1 | Wait until `attention` answers. Then `status`; ask for the card or PIN if needed | Not available: stay in `UNKNOWN`, show it, try again. Other `uid`: `HUMAN_REVIEW` |
| R2 | `GET /invoices/{requestId}` | Matching receipt: `SIGNED`. Different receipt: `HUMAN_REVIEW`. Error: back to R1. Empty: R3 |
| R3 | Wait for the settling time, which is longer than the product's documented maximum processing time. Repeat R2 once, then read `status` twice | **Exactly baseline + 1:** `SIGNED_NOT_RECOVERED`. **More than + 1:** `HUMAN_REVIEW`, all these numbers are unexplained and the element is blocked (F-17). Lower or missing: `HUMAN_REVIEW`. Unchanged both times: R4 |
| R4 | Is **counter proof** approved for this product (section 13), was the lock held without a break, and is the device serial number the one of the attempt? | Yes: `NOT_SIGNED`. No: `HUMAN_REVIEW` |

**Exactly + 1 is an assumption, not proof.** If our request was never signed and one foreign program issued one receipt, the picture is the same. The number counts as ours only after a person or a full record has confirmed it.

Counter proof is **off by default**. It holds only if the issuing service is the sole client of the element and the product updates the number at once and keeps it after power loss.

**An empty lookup is never permission to issue again.** This rule prevails over other documents; row C-04 (card removed while signing) of SECURITY-ELEMENT.md follows it. In `CHECK_REJECT` the listed code is the reason for `REJECTED`; the lookup and the last number are a second look. If a product gives a false code and shows the number late, the next status read finds it, blocks the element before a new attempt, and the operation returns to `HUMAN_REVIEW`.

**`HUMAN_REVIEW`:** the manager looks in the L-PFR or ESIR journal and then in ESF, which can search by PFR number, counter and cashier ([4] receipt search). The receipt does not name our sale, so compare number, time, cashier, items and total. **Absence from ESF proves nothing** while the L-PFR has unsent receipts. The evidence, name and time are recorded.

| Decision | Evidence needed (PROPOSED) |
|---|---|
| Signed, data complete | The full receipt, checked like a response, with a number that is not assigned to another operation |
| Signed, data missing | Its number and where it was seen: above the baseline, not assigned to another operation, and **not higher than the last number that the PFR shows**, so that a typing error cannot create a number. Without a readable last number, wait |
| Not signed | A last number read **from the same card, or from the journal of the device** that had the request. It must not be below the baseline, and every number above the baseline must be explained. **"Not in ESF" is refused as evidence** |

Rules for all three (PROPOSED):

- **Only through the element of the attempt.** Sending, recovery, cancelling and every decision are refused through any other element: the last number of another card proves nothing here.
- **An operation that the store does not know, only plans, or has cancelled (F-21)** may be decided as signed, with or without data. It then gets an attempt whose baseline is the start value of the register, and from there on follows this table like any other. If its content is known, a full receipt must match it.
- That needs a free element. **While an attempt is open on the element, no number is given to another operation:** it may be the receipt of the open one.
- **A decision that gives a number to an operation, or explains it, is shown in the next daily check to a second person.** A receipt attached to the wrong sale leaves the right sale free to be issued again, and no counter shows that.

A card in another L-PFR counts as "the same card" only if product test 5 (section 13) has shown that the device reads the number from the card and not from its own storage.

While the operation is open, the same sale must not be issued on another till, by V-PFR or by hand in the ESIR. What the customer may take away in the meantime is a question for the lawyer; the default is that the sale is not completed.

## 10. Printing and delivery

A separate state on the signed receipt: `PENDING`, `SENT_TO_PRINTER`, `FAILED`, and as end states `CONFIRMED`, `DELIVERED` (electronic) and `NOT_FOR_CUSTOMER`.

- **A receipt that is not in an end state is an open item** of the shop and of the daily check. Otherwise nobody notices a receipt that was signed, but never handed over (P-7, P-8, F-18).
- **Exception:** the Advance-Refund of a closing is not given to the customer ([1] 9.1.1, VERIFIED). It gets `NOT_FOR_CUSTOMER` and never enters the print queue. An Advance-Refund that returns money is a normal receipt for the customer.

- Printing uses only stored data. It never calls the PFR.
- **The receipt is issued to the customer in one copy** ([13] Art. 13). Printing the same receipt again after issue is done by issuing a **Copy** ([14], question on printing from an ERP). VERIFIED. So the ERP has no "print again" button for a receipt that came out complete.
- A printer can report success without paper. After a doubtful print the cashier answers "Did the receipt come out complete?".
- Yes, and another is wanted: a Copy, a new operation with a reference.
- No: the customer has nothing yet. PROPOSED: destroy the damaged paper, print the stored original and record it. One Serbian ESIR works this way [10], but the official answer has no exception for a failed print. **Confirm it with the Tax Administration before go-live.**
- An electronic copy of the receipt needs the customer's consent ([13] Art. 13).

## 11. Failure matrix

Each row has one next step (PROPOSED). "R" means recovery from section 9.

### Power loss or crash, by moment

| ID | Moment | State after restart | Next step |
|---|---|---|---|
| P-1 | Before the intent is saved | Cart only | Start again; nothing was sent |
| P-2 | Intent saved, `SENDING` not saved | `INTENT_SAVED` | Read a new baseline, then send or cancel (`CANCELLED`) |
| P-3 | `SENDING` saved, request perhaps not sent | `UNKNOWN` | R |
| P-4 | Request sent, L-PFR loses power before signing | `UNKNOWN` | R, after the L-PFR has its PIN again |
| P-5 | Signed, L-PFR loses power before replying | `UNKNOWN` | R. The L-PFR must store the audit data before it replies ([1] L-PFR 13.7), in memory that survives power loss (10.15; [4] persistent memory). That this covers the `RequestId` lookup is UNKNOWN |
| P-6 | Reply received, not saved | `UNKNOWN` | R |
| P-7 | Reply saved, not printed | `SIGNED`, `PENDING` | On the open list; print the stored receipt |
| P-8 | During printing | `SIGNED`, `SENT_TO_PRINTER` | Ask the cashier, section 10 |
| P-9 | Printed, not yet copied to the centre | `SIGNED` | Send to the centre again; the centre ignores a known PFR number |
| P-10 | After Advance-Refund, before the final Sale | First operation `SIGNED`, second `PLANNED` | Continue with the second only. It cannot be dropped |
| P-11 | Rejection received, lookup not finished | `UNKNOWN` | R |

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
| F-08 | Card removed, nothing open | 1300. The L-PFR must stop working ([2] TEST1) | Insert, PIN (required again, [2] TEST2), check `uid` |
| F-09 | Card removed during a request | 1300, 2220 or timeout | R with the **same** card; the lookup does not work without it. Empty is no permission to repeat |
| F-10 | Card dead or replaced with an open attempt | Other `uid` | `HUMAN_REVIEW`. A receipt found in the L-PFR storage or ESF proves `SIGNED`. `NOT_SIGNED` only with the last number from the same card or the device journal; card dead and journal unreadable: stays open, vendor |
| F-11 | Card limit reached | 2210 | In the status: nothing is sent. On POST: `REJECTED`. Readout, then a new attempt |
| F-12 | Till clock wrong | Differs from `sdcDateTime` by more than 2 min | Block before the intent; correct the till. PFR time counts |
| F-13 | PFR clock wrong | 1999, or it differs from two other clocks | Block; administrator. Never set the L-PFR clock back by hand |
| F-14 | Rates changed before sending | New `groupId` or 2310 | Recalculate, customer accepts the price. `PLANNED`: recorded change. After 2310: new attempt. Final Sale after a signed Advance-Refund: section 5 stops it |
| F-15 | Rates changed between saving and signing | `taxGroupRevision` differs after signing | Receipt is valid. Alert; accountant decides whether to cancel it |
| F-16 | Two tills, one L-PFR | Shared lock | Second till waits its turn. If the first is `UNKNOWN`, the second waits too; use another L-PFR for other sales |
| F-17 | Another program uses the same L-PFR | Number moved outside the lock, or by more than 1 during an attempt | Block and alert. Counter proof is invalid; an open attempt goes to `HUMAN_REVIEW`. One foreign receipt during an open attempt shows as + 1, see R3 |
| F-18 | Printer failure | Printer or cashier | Stay `SIGNED`, on the open list; repair, print the stored receipt |
| F-19 | Cashier presses "issue" twice, or the ERP sends twice | Unique operation key | Return the existing operation and its state |
| F-20 | Reply belongs to another sale | Match check fails | `HUMAN_REVIEW`; block the element |
| F-21 | Local store lost or restored from backup | Start check: `status` is higher than the last number in the store | Block, and finish an open attempt first. **If the sale of a missing receipt is known, record it as signed under the key of that sale**, also when the old copy still plans it or has cancelled it: with the full data from the L-PFR or ESIR, or with number and evidence if only ESF shows it (`SIGNED_NOT_RECOVERED`, because ESF gives no full response). Never explain such a number: the sale would stay owed and be signed again. Explain only receipts of no sale of ours. For a lost closing, plan it again first, then record its AR. Ask whether the customer has the paper. If the open attempt was not signed and such a number blocks that decision, there is one exception to "never explain": explain it as "sale X, still to be recorded", decide `NOT_SIGNED`, then record it under X **before the release**. Then release |
| F-22 | Local disk full or read-only | Save of the intent fails | Do not send |
| F-23 | Reply saved, but the database reports an error | Commit result unclear | Read the row again; if not `SIGNED`: R |
| F-24 | L-PFR itself dies with an open attempt | No reply | `HUMAN_REVIEW`. The sale stays with this operation. The official advice is to put the **same** card into the spare device ([14]); the lookup there will be empty and proves nothing, and the other serial number rules out counter proof. For `NOT_SIGNED` see the evidence table in section 9. Unsent receipts stay in the dead device: vendor |
| F-25 | Wrong receipt was signed correctly | Cashier | Cancel by refund (RULES.md section 7). Not a technical retry |
| F-26 | Last number missing or unreadable | Status before the intent | Nothing is sent; block, vendor |

**Which second receipts are noticed.** Two different cases:

- **Same operation.** The key stops a second operation, and a new attempt exists only after `REJECTED`, `NOT_SIGNED` or `CANCELLED`. If a product nevertheless signed the first attempt late, the counter shows a number that the ERP does not know: at the next receipt (baseline + 1 check), at the next baseline read (F-17), at the next start (F-21), or at the latest in daily check 1. Before a new attempt the found receipt is attached; after one, the duplicate is cancelled by a refund. This rests on `lastInvoiceNumber` being reliable, hence the product test.
- **Same sale typed again under a new key**, on this or another till or L-PFR. Every number is then known, so **no counter shows it.** Only daily check 3 can, and it is a comparison, not proof: it misses a sale that was retyped with other items, or later than its time window. The same happens when a person gives a receipt to the wrong sale; check 9 shows that decision. Prevention: the ERP asks before issuing content that equals an open operation of the shop.

## 12. Daily reconciliation (PROPOSED)

Automatic, daily, before the office closes the shop's day. Checks 1, 5 and 6 run per element (pair of JIDs), the others over **all tills and elements of the shop**:

| # | Check | If it fails |
|---|---|---|
| 1 | `totalCounter` runs without gaps from yesterday's last number to `lastInvoiceNumber`. Include copies, training, proforma and every ESIR on that element | Missing number: look it up in the journal or ESF; treat it as a possible duplicate |
| 2 | Every sale and advance has exactly the receipts it needs, all `SIGNED` | Open operation: manager's task, same day |
| 3 | No operation has two signed attempts, and no two receipts of the shop, **whatever the till or element**, have the same type, total, items and buyer within 15 minutes, or within 24 hours if one of them was ever `UNKNOWN`, `HUMAN_REVIEW`, `REJECTED` or `NOT_SIGNED`. A receipt recorded by a person (F-21) counts as doubtful, so 24 hours; without a known content it is compared by type and total | Person checks; duplicate is cancelled by refund |
| 4 | Totals by receipt type, payment method and tax label: ERP = sum of responses, at four decimals | Difference list for the accountant |
| 5 | Every receipt has reached SUF; age of the oldest unsent. ESF lists the **gaps per pair of JIDs** ("Неприспели рачуни") | Alerts from SECURITY-ELEMENT.md section 9 |
| 6 | Same receipts and totals in ESF, once sent, and none with an error status (signature, rates, revoked certificate, PFR time, missing URL) | Difference: accountant and administrator. Error status: vendor at once |
| 7 | Every Advance-Refund for a delivery has its final receipt, also when it was cancelled on the till. **No Advance-Refund is used by two final receipts**, and none exceeds the open balance (section 5) | Finish the second operation. Used twice or too high: accountant; the wrong receipt is cancelled |
| 8 | Every receipt is in an end state of section 10 | Hand it over, or record why the customer does not have it |
| 9 | Alerts since the last check: numbers given to a sale or explained by a person, wrong PINs, rates changed during signing. Always: last number missing, or lower than the known one | A second person compares each decision with the journal or ESF. The rest: manager, administrator |

**Files from ESF** ([4] daily report, receipt search; VERIFIED). Receipt search exports XLSX, JSON or XML with premises, PFR number, counter, PFR time, type, transaction, total and tax: enough for checks 1, 5 and 6. The daily report exports XLSX, JSON or HTML, covers at most 48 hours, and is incomplete while it contains scanned receipts. A card login shows only that card's premises. A person makes the export; the help describes no interface for software (UNKNOWN).

## 13. What the ERP stores, and the product test

| Record | Content |
|---|---|
| Operation | Unique key, content and its recorded changes, sale or advance, kind, order, state, shop, till, cashier |
| Attempt | `RequestId`, exact request bytes, hash, baseline number, `uid`, device serial number, times, HTTP status, raw reply also for errors, state changes with user |
| Receipt | Raw response unchanged; separately the searchable fields: PFR number, `signedBy`, `totalCounter`, PFR time, type, total, `taxItems`, URL, reference |
| Print | Each print or delivery: time, printer, result, original or copy |
| Rates | Every group seen, per L-PFR, with dates |
| Evidence | Decisions from `HUMAN_REVIEW` |

Records are append-only. Unique constraints: operation key; `RequestId`; (`requestedBy`, `signedBy`, `totalCounter`); one open attempt per element; one signed attempt per operation. No PIN or PAC anywhere. Retention: accountant (U-26).

**Legacy (VERIFIED from the DDL export):** `RM_ZAGLAVLJE_VEZA_PU` has columns for most response fields, the journal and the sent content, but **no column named for a `RequestId`**. How ACIS handles a lost reply is therefore UNKNOWN; ask Art Computer. Import the existing rows as history, with counters, so that check 1 has a starting point.

**Product test before counter proof is switched on** (on the vendor's test setup, never on a production card):

1. **Knock-out:** `lastInvoiceNumber` in the status, its format, and its value on a new card.
2. Same `RequestId` sent twice, same and different content: what happens?
3. Lookup after sign, after 1, 5, 10 and 100 more receipts, after a restart, after card removal.
4. Kill the L-PFR at random moments, 500 times: does `lastInvoiceNumber` always equal the last receipt signed **by the card**, also when the L-PFR died before storing it? The next receipt's `totalCounter` shows it.
5. Move the card to a second L-PFR, also one that has worked with another card: which last number does that one show? Only a number read from the card is evidence for `NOT_SIGNED`.
6. Form of "not found". Maximum processing time. Error format, text or JSON.
7. The ten values of `invoiceCounterExtension` in the language that we send.
8. 48 hours without internet: does it still issue?

### Mock PFR: required behaviour

Real HTTP server, endpoints of section 4, JSON of sections 5 and 6, clearly invented JIDs, unusable verification URL. It keeps its own list of signed receipts as the truth for the tests.

| Setting | Values |
|---|---|
| Repeated `RequestId` | signs again / returns the first / rejects with 2899 |
| Lookup | keeps N (default 5) / lost at restart / always empty |
| Not found | 204 / 200 `null` / 200 empty / 404 |
| Fault point | before reading, before signing, after signing before reply, half a reply, reply after the client's timeout |
| `lastInvoiceNumber` | correct / what the PFR stored / delayed / missing; full or bare number; on a new card absent, `null`, empty or 0 |
| Card, PIN, limit, clock, rates | each code of section 7, also in `mssc`; second rate group with a future `validFrom`; group chosen by `referentDocumentDT`; other device serial number |
| Wrong PIN | HTTP 423 / HTTP 200, both with 2100 |

The mock keeps each request body, so that the tests compare it with what they ordered and not with what the client stored.

**Acceptance:** for every fault with every lookup setting, every "not found" form with an always empty lookup, and every moment P-1 to P-11, the mock's list holds at most one signed receipt per operation with the ordered content, and every signed receipt is known to the ERP or shown as open. In random sequences of right and wrong decisions of a manager, on two elements and with lost stores, every signed receipt is stored under its own sale or named by the daily check. With `lastInvoiceNumber` set to delayed, counter proof must be off; the same run with it on must be caught by daily check 1. With it missing, nothing may be sent. The three answers to a repeated `RequestId` are tested directly: the client never repeats one, so they cannot change its result.

## 14. Feed an approved ESIR, or build our own

| | A. ERP feeds an approved ESIR | B. Own ESIR |
|---|---|---|
| Approval | Vendor's | Ours: application, samples, technical and administrative review. Own-use, non-transferable approval exists ([1] 7.2.2, 7.2.3, VERIFIED) |
| Each change of function or receipt look | Vendor's work | New review ([1] 7.9, VERIFIED) |
| Resale of NexORIS to others | Not affected | Needs a transferable approval |
| PFR protocol, printing, 30-day journal | Vendor | We build and maintain all of [1] section 7.4.2 |
| Control over failure handling | Only what the vendor's interface offers. A second place for lost replies: ERP to ESIR | Full |
| Main risk | Vendor interface cannot answer "was operation X issued?" | Time, approval effort, permanent responsibility |

**Recommendation (PROPOSED, owner decides by ADR): A**, in line with the regulatory baseline. Do not develop an L-PFR in either case.

**To clarify first.** ESIR is defined as the element in which the taxpayer enters sale data and from which the receipt is issued. "ERP module" is a listed ESIR type, and the type **"middleware" was removed in version 1.10** ([1] ESIR 3.6 and change list, VERIFIED). In favour of A, taking over article, price and quantity **from a file** is an optional ESIR function ([1] ESIR 10.17), and the help lists it as a normal way of entering data ([4] ESIR). No text covers an online interface between an ERP and an ESIR. So it is not certain that an ERP which prepares the whole receipt and passes it to an approved ESIR stays outside approval. Ask the Tax Administration in writing.

### Contract boundary

The same port in both designs. No PFR or vendor names cross it.

| Operation | Result |
|---|---|
| `Plan(operations[])` | Checks and saves all operations of one task, or none |
| `Change(operationKey, document, user)` | Only while `PLANNED`; recorded |
| `Issue(operationKey, document)` | One of the results below. Sends what was never sent (new, `PLANNED`, `INTENT_SAVED`). After that, same key and content returns the current state, never a new attempt; other content is an error |
| `NewAttempt(operationKey, document, user)` | One of the results below. Only from `REJECTED`, `NOT_SIGNED` or `CANCELLED`, with the same or other content; otherwise an error |
| `Find(operationKey)` | One of the results below. Empty is never translated to `NotSigned` |
| `Cancel(operationKey, user)` | Only from `INTENT_SAVED`. In every other state an error |
| `Resolve(operationKey, evidence, user)` | A person's decision of section 9: signed with full data, signed without data, not signed, reopen (with the `RequestId` if there were several attempts). The first two also for an operation that is unknown, planned or cancelled (F-21). Refused if the evidence is not sufficient, or through another element |
| `Explain(element, number, evidence, user)`, `Release(element, evidence, user)` | The number belongs to no sale of ours (one exception: F-21); the element may issue again. Release is refused while a number is unexplained |
| `GetReadiness()` | Ready or reason, element, last number, rates, unsent count and age |
| `ListIssued(element, from, to)` | All receipts, for reconciliation |
| `Print(receipt)` | Print state; never issues |

| Result | State in section 9 | Caller |
|---|---|---|
| `Signed(receipt)` | `SIGNED` | Print, complete the sale |
| `Rejected(reasons)` | `REJECTED` | Correct if needed, then `NewAttempt` |
| `NotSigned(proof)` | `NOT_SIGNED` | `NewAttempt` |
| `Cancelled` | `CANCELLED` | Nothing. If the customer returns: `NewAttempt` |
| `NotSent(reason)` | None, `PLANNED` or `INTENT_SAVED` | `Issue` again; from `INTENT_SAVED` it continues with the saved request, or `Cancel` |
| `Unknown` | `SENDING`, `CHECK_REJECT`, `UNKNOWN` | Wait, `Find`. Never issue elsewhere |
| `SignedDataMissing(number)` | `SIGNED_NOT_RECOVERED` | Closed for issuing; get the data |
| `NeedsPerson(reason)` | `HUMAN_REVIEW` | Manager, then `Resolve` |

In A the ESIR owns sections 4 to 9 and our adapter keeps the operation record and the same states towards the ESIR. In B we own everything.

An ESIR vendor's interface is **UNKNOWN until the product is chosen (U-18)**. Interfaces differ: one has the caller return the earlier `invoiceResponse` to print again without issuing [10]. Minimum conditions for purchase:

1. Accepts our operation key and refuses a second receipt for it, permanently, also after restart.
2. Answers by that key, and distinguishes "not issued" from "not known".
3. States in writing how it treats a lost PFR reply and a repeated `RequestId`.
4. Lists all receipts for a period with the full PFR response, including copies and training.
5. Prints again without issuing.
6. Issues without internet and without our centre; states for how long (48-hour question).
7. Reports PFR codes and the last receipt number unchanged. An L-PFR without `lastInvoiceNumber` is out.

## 15. Open questions

| # | Question | Who |
|---|---|---|
| 1 | Obtain the current protocol, status fields and code list through the developer portal and compare sections 4 to 7 | Owner decides who; ESIR or L-PFR vendor, or a company registered as supplier |
| 2 | What must a PFR do with a repeated `RequestId`? How long must the lookup work? Does it work on the V-PFR? | Tax Administration |
| 3 | Does an ERP that feeds an approved ESIR over an interface need approval itself? | Tax Administration, lawyer |
| 4 | Product, version, interface, number of tills per L-PFR (U-18) | Owner |
| 5 | Product test answers from section 13, first `lastInvoiceNumber` and 48 hours offline | ESIR and L-PFR vendor |
| 6 | May a receipt whose print failed be printed again as the original, or only as a Copy? | Tax Administration, accountant |
| 7 | May the goods leave while the receipt is `UNKNOWN`? | Lawyer |
| 8 | Closing an advance after a rate change | Accountant |
| 9 | Is there an interface for ESF exports, and may software call the public receipt check in bulk? | Tax Administration |
| 10 | How does ACIS react to a lost reply, does it store the `RequestId`, and what does it send as `invoiceNumber`? | Art Computer |
| 11 | V-PFR production address, headers and errors; can its signing JID change? | Current protocol, vendor |
| 12 | Which payment line is sent on a PP whose advance covers the full value? | ESIR vendor, Tax Administration |
| 13 | Which payments are sent on a refund or copy of a PP that had an advance? | Tax Administration, accountant |
| 14 | AP or PP that refers to a receipt from before a rate change: send `referentDocumentDT` or not, and which rates apply? | Tax Administration, accountant |
| 15 | Can the L-PFR port be bound to localhost, can callers be restricted, and is `Origin` checked? | L-PFR vendor |
| 16 | How is a `REJECTED` or `NOT_SIGNED` sale closed when the customer has left? Until decided it stays on the open list | Owner, accountant |
| 17 | How is the balance of advances from before our records entered, and who confirms it? | Accountant |

## 16. Not checked

- The withdrawn protocol pages, the official code list and the official field limits. Searched without result: all 227 help articles, [1] and [2]. The help page for manual testing of the **L-PFR** has a title but no text; the PDF [2] was used. The pages on V-PFR, L-PFR and the ESIR to PFR connection are empty too.
- Whether [2] (2021) and its examples still match the current protocol.
- The Technical Guide [3] was read only in its June 2021 version, not from the downloaded originals. No row depends on it alone.
- Vendors' statements were not tested. [6] is written for other countries.

## 17. Sources

All read 2026-12-23. "Original" means the downloaded file was read in full or searched in full text.

1. [Technical instruction for the review of ESIR and L-PFR, version 1.17, 9.8.2024](https://www.purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf) (Z), original. "ESIR n.m" and "L-PFR n.m" are chapter and question of the self-assessment lists in 7.4.2 and 7.4.3
2. [Technical instruction for manual testing of L-PFR, version 1.0, dated 12/02/2021](https://www.purs.gov.rs/upload/media/2025/2/4/374556/RucnoTestiranjeLPFR-a_v10.pdf) (Z), original with pictures
3. [Technical Guide, June 2021](https://purs.gov.rs/sw4i/download/files/box/_id_28455/Tehnicki%20vodic.pdf) (Z), possibly superseded. Copy, date unknown
4. Tax Administration help, version 3.6.13.0 (Z), all 227 articles, originals; the names in brackets above are article titles in the help tree. Main ones: [ESIR test](https://tap.sandbox.suf.purs.gov.rs/Help/view/315073598/Ручно-тестирање-ЕСИР-производа/sr-Cyrl-RS), [PFR number](https://tap.sandbox.suf.purs.gov.rs/Help/view/387096995/ПФР-број/sr-Cyrl-RS), [counter](https://tap.sandbox.suf.purs.gov.rs/Help/view/387096995/Бројач-рачуна/sr-Cyrl-RS), [receipt types](https://tap.sandbox.suf.purs.gov.rs/Help/view/387096995/Врсте-рачуна-и-трансакција/sr-Cyrl-RS), [ESIR time](https://tap.sandbox.suf.purs.gov.rs/Help/view/387096995/ЕСИР-време/sr-Cyrl-RS), [JSON reply](https://tap.sandbox.suf.purs.gov.rs/Help/view/1307279411/Скенирање-рачуна-са-JSON-одговором/sr-Cyrl-RS), [VSDC submitter](https://tap.sandbox.suf.purs.gov.rs/Help/view/110573296/VSDC-Request-submitter/sr-Cyrl-RS), [daily report](https://tap.sandbox.suf.purs.gov.rs/Help/view/948093016/Дневни-извештај/sr-Cyrl-RS), [receipt search](https://tap.sandbox.suf.purs.gov.rs/Help/view/948093016/Претражи-рачуне/sr-Cyrl-RS), [vendor article](https://tap.sandbox.suf.purs.gov.rs/Help/view/7429335/Добављачи-ЕФУ-компоненти/sr-Cyrl-RS), [commands](https://tap.sandbox.suf.purs.gov.rs/Help/view/139989042/Преузми-команде/sr-Cyrl-RS), [PIN](https://tap.sandbox.suf.purs.gov.rs/Help/view/75437184/ПИН-паметне-картице/sr-Cyrl-RS), [Resources](https://tap.sandbox.suf.purs.gov.rs/Help/view/173884/Ресурси/sr-Cyrl-RS). Withdrawn, server error: [Create Invoice](https://tap.sandbox.suf.purs.gov.rs/Help/view/1672078854/Create-Invoice/en-US), [documentation for EFD vendors](https://tap.sandbox.suf.purs.gov.rs/Help/view/59421698/EFD-Vendors/en-US)
5. [Infodata L-PFR manual](http://infosu.co.rs/infodata/download/Lpfr/LPFR_Cir_Dokum.pdf) (S, Serbian vendor), no version or date
6. [FiscoBridge SDC API reference](https://help.fiscobridge.com/docs/sdc/api-reference) (S, same protocol in other countries). Copy 2026-12-22
7. [BokaLPFR manual 1.2, October 2026, software 1.5.1](https://www.bokalpfr.rs/docs/BokaLPFR-Windows-Korisnicko-uputstvo.pdf) (S, Serbian vendor)
8. [TaxCore instructions for E-SDC developers, v2.6](https://www.link247.com.au/LinkCustomerSupport/Framework/AttachmentView.aspx?AttachmentID=390594D0-4548-4D84-BF8B-0A7F1F3ECF00) (S, not Serbia; first 100,000 characters)
9. [Manual of the Tax Administration's ESIR app](https://www.purs.gov.rs/eFiskalizacija/korisnicka_uputstva/8061/uputstvo-za-android-aplikaciju---esir-poreska-uprava-rs.html) (Z), original
10. [Teron ESIR API](https://api.teron.rs/) (S, Serbian vendor). Copy 2026-12-23
11. [NG eFiscal manual](https://ngcommerce.io/efiscal/dokumentacija/korisnicko-uputstvo.pdf) (S, Serbian web ESIR with V-PFR)
12. [TaxCore instructions for POS developers, Fiji, v2.3](https://www.frcs.org.fj/wp-content/uploads/2018/04/TaxCore-Technical-Instructions-for-POS-and-cash-Register-Developers-v.2.3.pdf) (S, older protocol). Copy 2026-12-23
13. [Rulebook on receipt types, to 57/22](https://www.purs.gov.rs/upload/media/2025/2/4/376528/Pravilnikovrstamafiskalnihraunatipovimatransakcija.pdf) (Z), original
14. Tax Administration, answers to frequent questions, chapters on the processor and on receipts (Z), original page: [link](https://www.purs.gov.rs/eFiskalizacija/odgovori_najcesca_pitanja.html)
15. [Act on Fiscalization, consolidated](https://www.paragraf.rs/propisi/zakon-o-fiskalizaciji-republike-srbije.html) (T), Art. 6 and 8
