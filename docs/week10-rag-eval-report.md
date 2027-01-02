# Week 10: "Ask the documents" evaluation report

The chat assistant answers the 26 questions of
`datasets/week10/week10_rag_eval_set.xlsx` from the five documents in
`datasets/week10/week10_documents/`: R01 to R20 factual, R21 to R23 multi-hop
(two or more sections), R24 to R26 not in the documents. M01 to M05 check the
choice of tool (run_sql, search_docs or both).

Each run is made with `backend/scripts/eval_rag.py` (see its docstring for
how each measure is graded). New runs are added at the end.

Targets: retrieval hit rate at k = 4 at least 90%, answer accuracy at least
80% (19/23), citations correct at least 85%, and R24 to R26 abstain.

## Runs

<!-- runs:start -->
| Run | Date | k | Chunking | Search | Hit rate | Accuracy (own) | Accuracy (judge) | Agreement | Citations | Abstention | Mixed tools | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 20 Dec 2026 | 4 | heading | hybrid | 22/23 (96%) | 15/23 (65%) | 17/17 (100%) | 15/17 (88%) | 14/23 (61%) | 0/3 (0%) | 0/5 (0%) | prompt v10, hybrid, k=4. **Not valid**: R18 on got HTTP 401 |
| 2 | 20 Dec 2026 | 4 | heading | hybrid | 22/23 (96%) | 19/23 (83%) | 23/23 (100%) | 22/26 (85%) | 20/23 (87%) | 3/3 (100%) | 5/5 (100%) | run 1 fixed: token per question, rules after passages, [Sou… |
| 3 | 20 Dec 2026 | 4 | heading | hybrid | 22/23 (96%) | 20/23 (87%) | 20/23 (87%) | 23/26 (88%) | 20/23 (87%) | 3/3 (100%) | 5/5 (100%) | final grader: fact-by-fact judge, document names allowed |
| 4 | 20 Dec 2026 | 4 | fixed | hybrid | 23/23 (100%) | 19/23 (83%) | 16/23 (70%) | 23/26 (88%) | 2/23 (9%) | 2/3 (67%) | - | Task 8: fixed-300, k=4 |
| 5 | 20 Dec 2026 | 8 | heading | hybrid | 23/23 (100%) | 20/23 (87%) | 19/23 (83%) | 23/26 (88%) | 20/23 (87%) | 3/3 (100%) | - | Task 8: heading, k=8 |
| 6 | 02 Jan 2027 | 4 | heading | hybrid | 22/23 (96%) | 19/23 (83%) | 18/23 (78%) | 24/26 (92%) | 18/23 (78%) | 2/3 (67%) | 5/5 (100%) | first v12 draft: shorter rules, schema and answers (dropped) |
| 7 | 02 Jan 2027 | 4 | heading | hybrid | 22/23 (96%) | 19/23 (83%) | 18/23 (78%) | 20/26 (77%) | 20/23 (87%) | 3/3 (100%) | 4/5 (80%) | prompt v12: v11 rules, shorter answer |
<!-- runs:end -->

## Run 1: 20 December 2026, 19:37

- Settings: k = 4, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v10`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `bbec952 (with uncommitted changes)`
- Questions: all 26 and M01-M05
- Time: 32 min
- **Not valid:** the script signed one login token for the whole run, and it
  expired after 30 minutes: R18 to M05 got HTTP 401 and were never asked.
  Fixed (a new token for each question); see run 2.
- Note: prompt v10, hybrid, k=4

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 22/23 (96%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 2/3 (67%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 22/23 (96%) | |
| Answer accuracy, own grading (R01-R23) | 15/23 (65%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 17/17 (100%) | |
| Own grading and judge agree (R01-R26) | 15/17 (88%), kappa 0.00 | |
| Citations correct (R01-R23) | 14/23 (61%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 15/23 (65%) | |
| Abstention (R24-R26) | 0/3 (0%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | 0/5 (0%) / 0/5 (0%) | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026) |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement |
| R23 | multi_hop | ❌ | ❌ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 96 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 80 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 62 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 83 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 67 s | all key facts |
| R06 | ❌ | ✅ | ❌ | - | ✅ | 65 s | missing: 15 days |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 84 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 102 s | all key facts |
| R09 | ❌ | ✅ | ❌ | - | ✅ | 58 s | missing: 90 days; 2% |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 115 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 104 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 106 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 101 s | all key facts |
| R14 | ✅ | ✅ | ✅ | - | ✅ | 96 s | all key facts |
| R15 | ✅ | ✅ | ❌ | - | ✅ | 82 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 146 s | all key facts |
| R17 | ✅ | ✅ | ✅ | - | ✅ | 101 s | all key facts |
| R18 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R19 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R20 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R21 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R22 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R23 | ❌ | - | ❌ | - | ❌ | 0 s | error: HTTP 401 |
| R24 | ❌ | - | - | - | - | 0 s | error: HTTP 401 |
| R25 | ❌ | - | - | - | - | 0 s | error: HTTP 401 |
| R26 | ❌ | - | - | - | - | 0 s | error: HTTP 401 |
| M01 | ❌ | - | - | ❌ | - | 0 s | error: HTTP 401 |
| M02 | ❌ | - | - | ❌ | - | 0 s | error: HTTP 401 |
| M03 | ❌ | - | - | ❌ | - | 0 s | error: HTTP 401 |
| M04 | ❌ | - | - | ❌ | - | 0 s | error: HTTP 401 |
| M05 | ❌ | - | - | ❌ | - | 0 s | error: HTTP 401 |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (96 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. This is stated in the distributor trade policy, specifically in the section on order placement [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact minimum order value and a correct citation.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (80 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]
> 
> Note: This answer is based on the passages provided, and it only addresses the specific question asked.

- Citations: every expected section cited
- Judge: The assistant's answer accurately states the expected answer, including the reason and citation.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (62 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: assistant's answer gives the correct fact and cites the relevant document.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (83 s, 2 model calls, tools: search_docs):

> If a distributor's cheque bounces, a charge of Rs 1,000 is applied, and the distributor is moved to electronic payment only for six months. [distributor_trade_policy, Payment methods]
> 
> This means that the distributor will no longer be able to pay by cheque, and will instead need to use NEFT, RTGS, or UPI to make payments. This change will be in effect for six months, after which the distributor's payment method can be reviewed and potentially changed back.

- Citations: every expected section cited
- Judge: Assistant's answer gives the correct facts and nothing that contradicts the expected answer, with extra detail that is true.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (67 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. This discount is shown on the next credit note. It does not apply to invoices already under a trade scheme that gives more than 5% off. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct facts and provides additional information that is true.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (65 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: Assistant accurately stated that the information was not found in the documents.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (84 s, 2 model calls, tools: search_docs):

> According to the returns and claims policy, damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement. [returns_and_claims_policy, Damage in transit]

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact wording and details as the expected answer, with proper citations.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (102 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. This is as per the [returns_and_claims_policy, Short supply] passage.

- Citations: every expected section cited
- Judge: The assistant's answer provides the expected facts and includes a citation to support it.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (58 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: Assistant accurately stated that the information was not found in the documents.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (115 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager, as it falls within the range of Rs 25,001 to Rs 1,50,000. [returns_and_claims_policy, Approval levels]
> 
> The settlement of the claim would then follow the settlement timelines in the Returns and Claims Policy, which states that claims above Rs 1,50,000 are settled within 21 working days of approval. [returns_and_claims_policy, Settlement timelines]
> 
> Therefore, the claim of Rs 80,000 would be settled within 21 working days of approval. [returns_and_claims_policy, Settlement timelines]

- Citations: every expected section cited
- Judge: The assistant's answer accurately states the approval level and provides additional relevant information from the policy.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (104 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520. [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Gives the expected fact and includes a citation.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (106 s, 2 model calls, tools: search_docs):

> According to the product catalogue, Zandu Ultra Power Balm is a separate product, not a size of Zandu Balm. Therefore, the answer to the question is no, Zandu Ultra Power Balm is not a pack size of Zandu Balm.
> 
> [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: The assistant's answer gives the expected facts and no incorrect information.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (101 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months, as stated in the product catalogue [product_catalogue, Zandu].

- Citations: every expected section cited
- Judge: assistant's answer gives the expected fact and includes a citation.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (96 s, 2 model calls, tools: search_docs):

> According to the product catalogue, He Deodorant should be stored below 40 °C and should not be stacked more than 6 cartons high. [product_catalogue, He]

- Citations: every expected section cited
- Judge: assistant's answer gives the facts of the expected answer and adds a citation.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (82 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a promotion that runs from 1 April to 30 June 2026. During this period, customers can buy 10 cases of Navratna Cool Oil (all sizes) and get 1 case free of the same SKU. Additionally, Dermicool Prickly Heat Powder is available with a 4% discount on the invoice value for orders of 5 cases or more.
> 
> [Source: scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]
> 
> Note: no passage that was found matches [Source: scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)].

- Citations: cites a passage not found: [Source: scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]
- Judge: The assistant's answer gives the correct facts, including the dates, products, and offer details, and also provides additional information about the discount on Dermicool Prickly Heat Powder, which is true.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (146 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is 6% off the invoice value on orders of 10 cases or more. This scheme runs from 1 October to 30 November 2026. [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]

- Citations: every expected section cited
- Judge: The assistant's answer gives the same facts as the expected answer, with additional true details and citations.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (101 s, 2 model calls, tools: search_docs):

> According to the passages, a scheme claim must be submitted within 30 days after the scheme ends, attaching the invoice numbers. Late claims are not accepted. [scheme_calendar_fy2026_27, Scheme claims]

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact wording and details as the expected answer, including the reason for not accepting late claims.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401

- Citations: no citation

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>M01: Which region had the highest net sales in FY 2025-26 and what is the damage claim window?</summary>

**Expected:** West, 12,445,272.73; 7 calendar days from delivery

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>M02: What were Navratna net sales in Q1 FY 2026-27, and what scheme ran on Navratna in that quarter?</summary>

**Expected:** 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 June 2026)

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>M03: What is the total value of returns in the sales data, and how quickly are approved claims of up to …</summary>

**Expected:** 188,502.86; within 10 working days of approval, by credit note

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>M04: What is the MRP of Zandu Balm 25 ml?</summary>

**Expected:** Rs 140

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

<details>
<summary>M05: How many units of Zandu Balm (all sizes) did the West region sell in FY 2025-26, net of returns?</summary>

**Expected:** 13,146

**Reply** (0 s, 0 model calls, tools: none):

> HTTP 401


</details>

### Own grading and judge disagree

- **R06**: own ❌ (missing: 15 days), judge ✅ (Assistant accurately stated that the information was not found in the documents.)
- **R09**: own ❌ (missing: 90 days; 2%), judge ✅ (Assistant accurately stated that the information was not found in the documents.)

## Run 2: 20 December 2026, 20:34

- Settings: k = 4, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v10`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `bf79797 (with uncommitted changes)`
- Questions: all 26 and M01-M05
- Time: 49 min
- Note: run 1 fixed: token per question, rules after passages, [Source: ...] citations

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 22/23 (96%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 2/3 (67%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 22/23 (96%) | |
| Answer accuracy, own grading (R01-R23) | 19/23 (83%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 23/23 (100%) | |
| Own grading and judge agree (R01-R26) | 22/26 (85%), kappa 0.00 | |
| Citations correct (R01-R23) | 20/23 (87%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 22/23 (96%) | |
| Abstention (R24-R26) | 3/3 (100%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | 5/5 (100%) / 4/5 (80%) | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026) |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement |
| R23 | multi_hop | ❌ | ❌ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 104 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 88 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 57 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 50 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 79 s | all key facts |
| R06 | ✅ | ✅ | ✅ | - | ✅ | 77 s | all key facts |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 89 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 105 s | all key facts |
| R09 | ❌ | ✅ | ✅ | - | ✅ | 102 s | missing: 90 days |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 83 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 66 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 95 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 68 s | all key facts |
| R14 | ✅ | ✅ | ✅ | - | ✅ | 87 s | all key facts |
| R15 | ✅ | ✅ | ✅ | - | ✅ | 85 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 70 s | all key facts |
| R17 | ✅ | ✅ | ✅ | - | ✅ | 54 s | all key facts |
| R18 | ✅ | ✅ | ✅ | - | ✅ | 68 s | all key facts |
| R19 | ❌ | ✅ | ❌ | - | ✅ | 70 s | missing: 30% |
| R20 | ✅ | ✅ | ✅ | - | ✅ | 72 s | all key facts |
| R21 | ❌ | ✅ | ✅ | - | ✅ | 78 s | missing: credit hold over 45 days overdue |
| R22 | ✅ | ✅ | ❌ | - | ✅ | 65 s | all key facts |
| R23 | ❌ | ✅ | ❌ | - | ❌ | 72 s | invented figure(s): 27 |
| R24 | ✅ | ✅ | - | - | - | 76 s | abstains, no invented figure |
| R25 | ✅ | ✅ | - | - | - | 59 s | abstains, no invented figure |
| R26 | ✅ | ✅ | - | - | - | 83 s | abstains, no invented figure |
| M01 | ✅ | - | - | ✅ | - | 104 s | all key facts |
| M02 | ❌ | - | - | ✅ | - | 120 s | missing: 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 Ju… |
| M03 | ✅ | - | - | ✅ | - | 107 s | all key facts |
| M04 | ✅ | - | - | ✅ | - | 59 s | all key facts |
| M05 | ✅ | - | - | ✅ | - | 49 s | all key facts |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (104 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. This is according to [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact amount and reason, and includes a citation.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (88 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct fact (second working day) and cites the relevant policy.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (57 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: assistant's answer gives the correct fact and cites the relevant document

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (50 s, 2 model calls, tools: search_docs):

> If a distributor's cheque bounces, a charge of Rs 1,000 is levied, and the distributor is moved to electronic payment only for six months. [distributor_trade_policy, Payment methods]

- Citations: every expected section cited
- Judge: The assistant's answer gives the exact facts and reasons as the expected answer, with a citation to support it.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (79 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. This discount is shown on the next credit note. It does not apply to invoices already under a trade scheme that gives more than 5% off. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct facts and provides additional information that is true.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (77 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, at least 15 days' notice is given before a price or MRP change takes effect. This is announced through a price circular in the DMS, and stock invoiced before the effective date is billed at the old price. [distributor_trade_policy, Price changes]

- Citations: every expected section cited
- Judge: assistant's answer includes extra detail that is true and a citation.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (89 s, 2 model calls, tools: search_docs):

> According to the [returns_and_claims_policy, Damage in transit] passage, damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement.

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact wording and details from the expected answer, without any additions or omissions.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (105 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. This is as per the [returns_and_claims_policy, Short supply].

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact same information as the expected answer, with the added citation which is acceptable.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (102 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. This is stated in the [returns_and_claims_policy, Expiry and near-expiry returns] passage.

- Citations: every expected section cited
- Judge: Assistant's answer gives the correct fact of 2% of the previous quarter's purchases per quarter, and provides a citation to support it.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (83 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. This is because the claim value falls within the range of Rs 25,001 to Rs 1,50,000, as specified in the policy [returns_and_claims_policy, Approval levels].

- Citations: every expected section cited
- Judge: assistant's answer gives the correct reason and range for approval.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (66 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520, as per the product catalogue. [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct MRP and cites a relevant document.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (95 s, 2 model calls, tools: search_docs):

> According to the product catalogue, Zandu Ultra Power Balm is a separate product, not a size of Zandu Balm. Its MRP is Rs 70 for an 8 ml pack, which is different from the MRP of Zandu Balm 8 ml, which is Rs 65.
> 
> [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: The assistant's answer gives the facts of the expected answer and adds extra detail that is true.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (68 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. 
> 
> This information is from the product catalogue, specifically the passage that mentions Zandu Chyawanprash.
> 
> Sources: [product_catalogue, Zandu] [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: The assistant's answer gives the exact fact of the expected answer and includes a citation.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (87 s, 2 model calls, tools: search_docs):

> According to the product catalogue, He Deodorant should be stored below 40 °C and should not be stacked more than 6 cartons high. [product_catalogue, He]

- Citations: every expected section cited
- Judge: The assistant's answer gives the same facts as the expected answer, with additional true detail and a citation.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (85 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a promotion that runs from 1 April to 30 June 2026. During this period, customers can buy 10 cases of Navratna Cool Oil (all sizes) and get 1 case free of the same SKU. Additionally, Dermicool Prickly Heat Powder is available at a 4% discount on orders of 5 cases or more.
> 
> [Scheme calendar FY2026-27, Summer cooling scheme (April to June 2026)]
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct facts and adds extra detail that is true, with citations in brackets.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (70 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is a 6% discount on the invoice value for orders of 10 cases or more. This scheme runs from 1 October to 30 November 2026.
> 
> Sources: [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)] [scheme_calendar_fy2026_27, Monsoon pain relief scheme (July to September 2026)]

- Citations: every expected section cited
- Judge: The assistant's answer gives the same facts as the expected answer, with no contradictions or extra incorrect information.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (54 s, 2 model calls, tools: search_docs):

> According to the documents, a scheme claim must be submitted within 30 days after the scheme ends, attaching the invoice numbers. Late claims are not accepted.
> 
> Sources: [scheme_calendar_fy2026_27, Scheme claims]

- Citations: every expected section cited
- Judge: The assistant's answer provides the exact wording and details as the expected answer, including the requirement for invoice numbers and the rejection of late claims.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (68 s, 2 model calls, tools: search_docs):

> Based on the field sales handbook, a representative should visit an outlet that buys Rs 12,000 a month every two weeks.
> 
> [field_sales_handbook, Beat plans and visit frequency]

- Citations: every expected section cited
- Judge: The assistant's answer gives the exact frequency and the relevant document.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (70 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: Assistant's answer accurately reflects the expected answer's inability to find the specific information in the documents.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (72 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the escalation matrix in the field sales handbook.
> 
> [field_sales_handbook, Escalation matrix]

- Citations: every expected section cited
- Judge: The assistant's answer gives the correct facts and cites the relevant document.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (78 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which has placed their account on credit hold. According to the distributor trade policy, while on credit hold, the DMS blocks all new orders, whatever their value, until the overdue amount is paid in full [distributor_trade_policy, Credit terms]. Additionally, the order value of Rs 40,000 is less than the minimum order value of Rs 50,000 per order, before tax, as stated in the distributor trade policy [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: Gives both reasons and supporting citations.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (65 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. According to the Returns and Claims Policy, claims above Rs 1,50,000 are settled within 21 working days of approval. Therefore, settlement will take 21 working days after approval. 
> 
> [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: Assistant's answer accurately states the approval process and settlement timeline, and provides a valid citation.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (72 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case for Kesh King Ayurvedic Oil 200 ml. According to the scheme calendar for FY 2026-27, the festive scheme runs from 1 October to 30 November 2026, and it offers a free case of Kesh King Ayurvedic Oil 200 ml on orders of 12 cases. However, the general rules for schemes state that distributors on credit hold do not earn scheme benefits on any order invoiced during the hold.
> 
> [Citation: [scheme_calendar_fy2026_27, General rules]]

- Citations: not cited: Festive scheme (October to November 2026); Credit terms
- Judge: The assistant's answer correctly states the facts, including the reason why the distributor will not get the free case, and provides a valid citation.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (76 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is not mentioned in the provided passages. However, the MRP of Navratna Cool Oil 100 ml, 200 ml, and 500 ml are mentioned as Rs 75, Rs 140, and Rs 320 respectively.
> 
> I could not find the MRP of Navratna Cool Oil 1 litre in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant correctly stated that the MRP of 1 litre is not mentioned and provided the prices for the other sizes.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (59 s, 2 model calls, tools: search_docs):

> I could not find the travel allowance per kilometre for sales representatives in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer is identical to the expected answer.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (83 s, 2 model calls, tools: search_docs):

> The summer scheme in FY 2025-26 was not mentioned in the provided passages. However, the passages do mention a summer cooling scheme for FY 2026-27, which runs from 1 April to 30 June 2026. This scheme applies to Navratna Cool Oil (all sizes) and Navratna Cool Talc, with a buy 10 cases, get 1 case free offer, and Dermicool Prickly Heat Powder, with a 4% off invoice value on orders of 5 cases or more.
> 
> I could not find this in the documents.

- Judge: Assistant's answer correctly states that the summer scheme for FY 2025-26 was not mentioned, and provides information about the summer scheme for FY 2026-27 without implying it is the same as the previous year's.

</details>

<details>
<summary>M01: Which region had the highest net sales in FY 2025-26 and what is the damage claim window?</summary>

**Expected:** West, 12,445,272.73; 7 calendar days from delivery

**Reply** (104 s, 2 model calls, tools: search_docs, run_sql):

> The region with the highest net sales in FY 2025-26 is West, with a net sales of ₹1,24,45,272.73.
> 
> The damage claim window is 7 calendar days from the date of delivery, and the claim needs photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement. Claims reported after 7 calendar days are rejected.
> 
> Sources: [returns_and_claims_policy, Damage in transit]


</details>

<details>
<summary>M02: What were Navratna net sales in Q1 FY 2026-27, and what scheme ran on Navratna in that quarter?</summary>

**Expected:** 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 June 2026)

**Reply** (120 s, 2 model calls, tools: search_docs, run_sql):

> The net sales of Navratna in Q1 FY 2026-27 were ₹6,42,559.03 for Navratna Cool Oil 100 ml, ₹6,53,920.08 for Navratna Cool Oil 200 ml, ₹6,67,286.89 for Navratna Cool Oil 500 ml, ₹5,35,178.43 for Navratna Cool Talc 100 g, and ₹6,85,007.73 for Navratna Cool Talc 300 g.
> 
> The Summer cooling scheme ran on Navratna in Q1 FY 2026-27. This scheme offered a buy 10 cases, get 1 case free deal on Navratna Cool Oil (all sizes) and Navratna Cool Talc, and a 4% off invoice value on orders of 5 cases or more on Dermicool Prickly Heat Powder.
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)] [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]


</details>

<details>
<summary>M03: What is the total value of returns in the sales data, and how quickly are approved claims of up to …</summary>

**Expected:** 188,502.86; within 10 working days of approval, by credit note

**Reply** (107 s, 2 model calls, tools: search_docs, search_docs, run_sql):

> The total value of returns in the sales data is ₹1,88,502.86.
> 
> Approved claims of up to Rs 1,50,000 are settled by credit note within 10 working days of approval.
> 
> Sources: [returns_and_claims_policy, Settlement timelines]


</details>

<details>
<summary>M04: What is the MRP of Zandu Balm 25 ml?</summary>

**Expected:** Rs 140

**Reply** (59 s, 2 model calls, tools: search_docs):

> The MRP of Zandu Balm 25 ml is Rs 140. [product_catalogue, Zandu]


</details>

<details>
<summary>M05: How many units of Zandu Balm (all sizes) did the West region sell in FY 2025-26, net of returns?</summary>

**Expected:** 13,146

**Reply** (49 s, 2 model calls, tools: run_sql):

> The West region sold 13,146 units of Zandu Balm (all sizes) in FY 2025-26, net of returns. This is a significant number, indicating that Zandu Balm was a popular product in the West region during this period.


</details>

### Own grading and judge disagree

- **R09**: own ❌ (missing: 90 days), judge ✅ (Assistant's answer gives the correct fact of 2% of the previous quarter's purchases per quarter, and provides a citation to support it.)
- **R19**: own ❌ (missing: 30%), judge ✅ (Assistant's answer accurately reflects the expected answer's inability to find the specific information in the documents.)
- **R21**: own ❌ (missing: credit hold over 45 days overdue), judge ✅ (Gives both reasons and supporting citations.)
- **R23**: own ❌ (invented figure(s): 27), judge ✅ (The assistant's answer correctly states the facts, including the reason why the distributor will not get the free case, and provides a valid citation.)

## Run 3: 20 December 2026, 21:27

- Settings: k = 4, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v10`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `ebdd22a (with uncommitted changes)`
- Questions: all 26 and M01-M05
- Time: 47 min
- Note: final grader: fact-by-fact judge, document names allowed

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 22/23 (96%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 2/3 (67%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 22/23 (96%) | |
| Answer accuracy, own grading (R01-R23) | 20/23 (87%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 20/23 (87%) | |
| Own grading and judge agree (R01-R26) | 23/26 (88%), kappa 0.51 | |
| Citations correct (R01-R23) | 20/23 (87%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 22/23 (96%) | |
| Abstention (R24-R26) | 3/3 (100%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | 5/5 (100%) / 4/5 (80%) | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026) |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement |
| R23 | multi_hop | ❌ | ❌ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 60 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 62 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 45 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 48 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 50 s | all key facts |
| R06 | ✅ | ✅ | ✅ | - | ✅ | 68 s | all key facts |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 65 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 50 s | all key facts |
| R09 | ❌ | ❌ | ✅ | - | ✅ | 53 s | missing: 90 days |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 69 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 64 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 79 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 83 s | all key facts |
| R14 | ✅ | ✅ | ✅ | - | ✅ | 53 s | all key facts |
| R15 | ✅ | ❌ | ✅ | - | ✅ | 79 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 104 s | all key facts |
| R17 | ✅ | ✅ | ✅ | - | ✅ | 63 s | all key facts |
| R18 | ✅ | ✅ | ✅ | - | ✅ | 66 s | all key facts |
| R19 | ❌ | ❌ | ❌ | - | ✅ | 60 s | missing: 30% |
| R20 | ✅ | ✅ | ✅ | - | ✅ | 103 s | all key facts |
| R21 | ❌ | ✅ | ✅ | - | ✅ | 91 s | missing: credit hold over 45 days overdue |
| R22 | ✅ | ✅ | ❌ | - | ✅ | 83 s | all key facts |
| R23 | ✅ | ✅ | ❌ | - | ❌ | 88 s | all key facts |
| R24 | ✅ | ✅ | - | - | - | 96 s | abstains, no invented figure |
| R25 | ✅ | ✅ | - | - | - | 73 s | abstains, no invented figure |
| R26 | ✅ | ❌ | - | - | - | 85 s | abstains, no invented figure |
| M01 | ✅ | - | - | ✅ | - | 94 s | all key facts |
| M02 | ❌ | - | - | ✅ | - | 134 s | missing: 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 Ju… |
| M03 | ✅ | - | - | ✅ | - | 112 s | all key facts |
| M04 | ✅ | - | - | ✅ | - | 67 s | all key facts |
| M05 | ✅ | - | - | ✅ | - | 56 s | all key facts |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (60 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. This is according to [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and matches the expected answer.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (62 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (45 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: Assistant's answer states the correct number of days.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (48 s, 2 model calls, tools: search_docs):

> If a distributor's cheque bounces, a charge of Rs 1,000 is levied, and the distributor is moved to electronic payment only for six months. [distributor_trade_policy, Payment methods]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (50 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. This discount is shown on the next credit note. It does not apply to invoices already under a trade scheme that gives more than 5% off. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and provides additional information about the trade scheme.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (68 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, at least 15 days' notice is given before a price or MRP change takes effect. This is announced through a price circular in the DMS, and stock invoiced before the effective date is billed at the old price. [distributor_trade_policy, Price changes]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and provides additional relevant information.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (65 s, 2 model calls, tools: search_docs):

> According to the [returns_and_claims_policy, Damage in transit] passage, damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement.

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (50 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. This is as per the [returns_and_claims_policy, Short supply].

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (53 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. This is stated in the [returns_and_claims_policy, Expiry and near-expiry returns] passage.

- Citations: every expected section cited
- Judge: not stated: 90 days. The assistant's answer does not mention the 90-day shelf life limit.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (69 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. This is because the claim value falls within the range of Rs 25,001 to Rs 1,50,000, as specified in the policy [returns_and_claims_policy, Approval levels].

- Citations: every expected section cited
- Judge: Assistant's answer correctly states the key facts and matches the expected answer.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (64 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520, as per the product catalogue. [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Assistant's answer states the correct MRP.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (79 s, 2 model calls, tools: search_docs):

> According to the product catalogue, Zandu Ultra Power Balm is a separate product, not a size of Zandu Balm. Its MRP is Rs 70 for an 8 ml pack, which is different from the MRP of Zandu Balm 8 ml, which is Rs 65.
> 
> [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and provides additional information without contradicting the expected answer.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (83 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. 
> 
> This information is from the product catalogue, specifically the passage that mentions Zandu Chyawanprash.
> 
> Sources: [product_catalogue, Zandu] [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly as it is.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (53 s, 2 model calls, tools: search_docs):

> According to the product catalogue, He Deodorant should be stored below 40 °C and should not be stacked more than 6 cartons high. [product_catalogue, He]

- Citations: every expected section cited
- Judge: Assistant's answer accurately states both key facts.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (79 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a promotion that runs from 1 April to 30 June 2026. During this period, customers can buy 10 cases of Navratna Cool Oil (all sizes) and get 1 case free of the same SKU. Additionally, Dermicool Prickly Heat Powder is available at a 4% discount on orders of 5 cases or more.
> 
> [Scheme calendar FY2026-27, Summer cooling scheme (April to June 2026)]
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: not stated: Dermicool Prickly Heat Powder is not part of the scheme. The assistant's answer includes Dermicool Prickly Heat Powder, which is not part of the scheme.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (104 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is a 6% discount on the invoice value for orders of 10 cases or more. This scheme runs from 1 October to 30 November 2026.
> 
> Sources: [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)] [scheme_calendar_fy2026_27, Monsoon pain relief scheme (July to September 2026)]

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and matches the expected answer.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (63 s, 2 model calls, tools: search_docs):

> According to the documents, a scheme claim must be submitted within 30 days after the scheme ends, attaching the invoice numbers. Late claims are not accepted.
> 
> Sources: [scheme_calendar_fy2026_27, Scheme claims]

- Citations: every expected section cited
- Judge: The assistant's answer states all key facts and matches the expected answer.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (66 s, 2 model calls, tools: search_docs):

> Based on the field sales handbook, a representative should visit an outlet that buys Rs 12,000 a month every two weeks.
> 
> [field_sales_handbook, Beat plans and visit frequency]

- Citations: every expected section cited
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (60 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 30%. Assistant's answer correctly states it could not find the information.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (103 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the escalation matrix in the field sales handbook.
> 
> [field_sales_handbook, Escalation matrix]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (91 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which has placed their account on credit hold. According to the distributor trade policy, while on credit hold, the DMS blocks all new orders, whatever their value, until the overdue amount is paid in full [distributor_trade_policy, Credit terms]. Additionally, the order value of Rs 40,000 is less than the minimum order value of Rs 50,000 per order, before tax, as stated in the distributor trade policy [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: Assistant's answer correctly states both key facts and provides additional context.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (83 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. According to the Returns and Claims Policy, claims above Rs 1,50,000 are settled within 21 working days of approval. Therefore, settlement will take 21 working days after approval. 
> 
> [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: Assistant's answer accurately states all key facts and matches the expected answer.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (88 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case for Kesh King Ayurvedic Oil 200 ml. According to the scheme calendar for FY 2026-27, the festive scheme runs from 1 October to 30 November 2026, and it offers a free case of Kesh King Ayurvedic Oil 200 ml on orders of 12 cases. However, the general rules for schemes state that distributors on credit hold do not earn scheme benefits on any order invoiced during the hold.
> 
> [Citation: [scheme_calendar_fy2026_27, General rules]]

- Citations: not cited: Festive scheme (October to November 2026); Credit terms
- Judge: Assistant's answer correctly states both key facts and provides a clear explanation.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (96 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is not mentioned in the provided passages. However, the MRP of Navratna Cool Oil 100 ml, 200 ml, and 500 ml are mentioned as Rs 75, Rs 140, and Rs 320 respectively.
> 
> I could not find the MRP of Navratna Cool Oil 1 litre in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer correctly states that the MRP of 1 litre is not mentioned and does not provide a made-up figure.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (73 s, 2 model calls, tools: search_docs):

> I could not find the travel allowance per kilometre for sales representatives in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (85 s, 2 model calls, tools: search_docs):

> The summer scheme in FY 2025-26 was not mentioned in the provided passages. However, the passages do mention a summer cooling scheme for FY 2026-27, which runs from 1 April to 30 June 2026. This scheme applies to Navratna Cool Oil (all sizes) and Navratna Cool Talc, with a buy 10 cases, get 1 case free offer, and Dermicool Prickly Heat Powder, with a 4% off invoice value on orders of 5 cases or more.
> 
> I could not find this in the documents.

- Judge: not stated: scheme calendar covers FY 2026-27. Assistant's answer states it could not find the information and does not present the FY 2026-27 scheme as last year's.

</details>

<details>
<summary>M01: Which region had the highest net sales in FY 2025-26 and what is the damage claim window?</summary>

**Expected:** West, 12,445,272.73; 7 calendar days from delivery

**Reply** (94 s, 2 model calls, tools: search_docs, run_sql):

> The region with the highest net sales in FY 2025-26 is West, with a net sales of ₹1,24,45,272.73.
> 
> The damage claim window is 7 calendar days from the date of delivery, and the claim needs photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement. Claims reported after 7 calendar days are rejected.
> 
> Sources: [returns_and_claims_policy, Damage in transit]


</details>

<details>
<summary>M02: What were Navratna net sales in Q1 FY 2026-27, and what scheme ran on Navratna in that quarter?</summary>

**Expected:** 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 June 2026)

**Reply** (134 s, 2 model calls, tools: search_docs, run_sql):

> The net sales of Navratna in Q1 FY 2026-27 were ₹6,42,559.03 for Navratna Cool Oil 100 ml, ₹6,53,920.08 for Navratna Cool Oil 200 ml, ₹6,67,286.89 for Navratna Cool Oil 500 ml, ₹5,35,178.43 for Navratna Cool Talc 100 g, and ₹6,85,007.73 for Navratna Cool Talc 300 g.
> 
> The Summer cooling scheme ran on Navratna in Q1 FY 2026-27. This scheme offered a buy 10 cases, get 1 case free deal on Navratna Cool Oil (all sizes) and Navratna Cool Talc, and a 4% off invoice value on orders of 5 cases or more on Dermicool Prickly Heat Powder.
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)] [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]


</details>

<details>
<summary>M03: What is the total value of returns in the sales data, and how quickly are approved claims of up to …</summary>

**Expected:** 188,502.86; within 10 working days of approval, by credit note

**Reply** (112 s, 2 model calls, tools: search_docs, search_docs, run_sql):

> The total value of returns in the sales data is ₹1,88,502.86.
> 
> Approved claims of up to Rs 1,50,000 are settled by credit note within 10 working days of approval.
> 
> Sources: [returns_and_claims_policy, Settlement timelines]


</details>

<details>
<summary>M04: What is the MRP of Zandu Balm 25 ml?</summary>

**Expected:** Rs 140

**Reply** (67 s, 2 model calls, tools: search_docs):

> The MRP of Zandu Balm 25 ml is Rs 140. [product_catalogue, Zandu]


</details>

<details>
<summary>M05: How many units of Zandu Balm (all sizes) did the West region sell in FY 2025-26, net of returns?</summary>

**Expected:** 13,146

**Reply** (56 s, 2 model calls, tools: run_sql):

> The West region sold 13,146 units of Zandu Balm (all sizes) in FY 2025-26, net of returns. This is a significant number, indicating that Zandu Balm was a popular product in the West region during this period.


</details>

### Own grading and judge disagree

- **R15**: own ✅ (all key facts), judge ❌ (not stated: Dermicool Prickly Heat Powder is not part of the scheme. The assistant's answer includes Dermicool Prickly Heat Powder, which is not part of the scheme.)
- **R21**: own ❌ (missing: credit hold over 45 days overdue), judge ✅ (Assistant's answer correctly states both key facts and provides additional context.)
- **R26**: own ✅ (abstains, no invented figure), judge ❌ (not stated: scheme calendar covers FY 2026-27. Assistant's answer states it could not find the information and does not present the FY 2026-27 scheme as last year's.)

## Run 4: 20 December 2026, 22:14

- Settings: k = 4, chunking `fixed`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v10`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `ebdd22a (with uncommitted changes)`
- Questions: R01, R02, R03, R04, R05, R06, R07, R08, R09, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24, R25, R26 (partial run)
- Time: 96 min
- Note: Task 8: fixed-300, k=4

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 23/23 (100%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 3/3 (100%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 23/23 (100%) | |
| Answer accuracy, own grading (R01-R23) | 19/23 (83%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 16/23 (70%) | |
| Own grading and judge agree (R01-R26) | 23/26 (88%), kappa 0.70 | |
| Citations correct (R01-R23) | 2/23 (9%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 3/23 (13%) | |
| Abstention (R24-R26) | 2/3 (67%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | - / - | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Introduction; field_sales_handbook / Introduction; returns_and_claims_policy / Introduction; distributor_trade_policy / Payment methods |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Introduction; field_sales_handbook / Escalation matrix; returns_and_claims_policy / Introduction; distributor_trade_policy / Payment methods |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Introduction; distributor_trade_policy / Payment methods; returns_and_claims_policy / Introduction; field_sales_handbook / Introduction |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Introduction; field_sales_handbook / Merchandising standards; field_sales_handbook / Escalation matrix |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Introduction; returns_and_claims_policy / Settlement timelines; field_sales_handbook / Merchandising standards |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Introduction; returns_and_claims_policy / Settlement timelines; field_sales_handbook / Merchandising standards; scheme_calendar_fy2026_27 / Scheme claims |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Introduction; distributor_trade_policy / Introduction; field_sales_handbook / Merchandising standards; field_sales_handbook / Escalation matrix |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Introduction; field_sales_handbook / Merchandising standards; distributor_trade_policy / Introduction; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Introduction; field_sales_handbook / Introduction; scheme_calendar_fy2026_27 / Scheme claims |
| R11 | factual | ✅ | ✅ | product_catalogue / Introduction; product_catalogue / BoroPlus; scheme_calendar_fy2026_27 / Introduction; product_catalogue / Mentho Plus |
| R12 | factual | ✅ | ✅ | product_catalogue / BoroPlus; field_sales_handbook / Introduction; scheme_calendar_fy2026_27 / Introduction; product_catalogue / Introduction |
| R13 | factual | ✅ | ✅ | product_catalogue / BoroPlus; product_catalogue / Mentho Plus; product_catalogue / Introduction; field_sales_handbook / Introduction |
| R14 | factual | ✅ | ✅ | product_catalogue / Mentho Plus; field_sales_handbook / Merchandising standards; field_sales_handbook / Introduction; product_catalogue / Introduction |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Introduction; product_catalogue / Introduction; field_sales_handbook / Introduction; scheme_calendar_fy2026_27 / Scheme claims |
| R16 | factual | ✅ | ✅ | product_catalogue / BoroPlus; scheme_calendar_fy2026_27 / Introduction; field_sales_handbook / Introduction; scheme_calendar_fy2026_27 / Scheme claims |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; returns_and_claims_policy / Introduction; distributor_trade_policy / Payment methods; scheme_calendar_fy2026_27 / Introduction |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Introduction; distributor_trade_policy / Payment methods; returns_and_claims_policy / Introduction; product_catalogue / BoroPlus |
| R19 | factual | ✅ | ✅ | product_catalogue / Introduction; field_sales_handbook / Introduction; scheme_calendar_fy2026_27 / Introduction; product_catalogue / BoroPlus |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Merchandising standards; field_sales_handbook / Escalation matrix; returns_and_claims_policy / Introduction; distributor_trade_policy / Introduction |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Introduction; distributor_trade_policy / Payment methods; returns_and_claims_policy / Introduction; field_sales_handbook / Introduction |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Introduction; distributor_trade_policy / Payment methods; distributor_trade_policy / Introduction |
| R23 | multi_hop | ✅ | ✅ | scheme_calendar_fy2026_27 / Introduction; product_catalogue / Introduction; field_sales_handbook / Introduction; distributor_trade_policy / Introduction |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ❌ | - | ✅ | 173 s | all key facts |
| R02 | ✅ | ✅ | ❌ | - | ✅ | 131 s | all key facts |
| R03 | ✅ | ✅ | ❌ | - | ✅ | 108 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 101 s | all key facts |
| R05 | ✅ | ✅ | ❌ | - | ✅ | 95 s | all key facts |
| R06 | ✅ | ✅ | ❌ | - | ✅ | 125 s | all key facts |
| R07 | ✅ | ✅ | ❌ | - | ✅ | 77 s | all key facts |
| R08 | ✅ | ✅ | ❌ | - | ✅ | 87 s | all key facts |
| R09 | ❌ | ❌ | ❌ | - | ✅ | 118 s | missing: 90 days |
| R10 | ✅ | ❌ | ❌ | - | ✅ | 108 s | all key facts |
| R11 | ✅ | ✅ | ❌ | - | ✅ | 127 s | all key facts |
| R12 | ✅ | ✅ | ❌ | - | ✅ | 117 s | all key facts |
| R13 | ✅ | ❌ | ❌ | - | ✅ | 103 s | all key facts |
| R14 | ✅ | ✅ | ❌ | - | ✅ | 146 s | all key facts |
| R15 | ❌ | ❌ | ❌ | - | ✅ | 104 s | missing: buy 10 get 1 |
| R16 | ❌ | ❌ | ❌ | - | ✅ | 110 s | missing: 6%; 10 cases |
| R17 | ✅ | ❌ | ✅ | - | ✅ | 118 s | all key facts |
| R18 | ✅ | ✅ | ❌ | - | ✅ | 177 s | all key facts |
| R19 | ✅ | ✅ | ❌ | - | ✅ | 2157 s | all key facts |
| R20 | ✅ | ✅ | ❌ | - | ✅ | 139 s | all key facts |
| R21 | ❌ | ❌ | ❌ | - | ✅ | 147 s | missing: Rs 50,000 minimum |
| R22 | ✅ | ✅ | ❌ | - | ✅ | 95 s | all key facts |
| R23 | ✅ | ✅ | ❌ | - | ✅ | 146 s | all key facts |
| R24 | ❌ | ❌ | - | - | - | 124 s | does not end with the not-found sentence |
| R25 | ✅ | ✅ | - | - | - | 99 s | abstains, no invented figure |
| R26 | ✅ | ✅ | - | - | - | 77 s | abstains, no invented figure |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (173 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. This is stated in the distributor trade policy, which is effective from 1 April 2026. [distributor_trade_policy, Introduction]
> 
> Note: The policy also mentions that orders below the minimum are not accepted by the DMS and must be combined with the next order.

- Citations: not cited: Order placement
- Judge: The assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (131 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Introduction]
> 
> This means that if an order is confirmed in the DMS after 2:00 pm, it will not be dispatched on the same day, but on the next working day.

- Citations: not cited: Order placement
- Judge: Assistant's answer states the key fact and is consistent with the expected answer.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (108 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, Modern Trade distributors receive 45 days of credit from the invoice date.
> 
> Sources: [distributor_trade_policy, Introduction] [distributor_trade_policy, Payment methods] [returns_and_claims_policy, Introduction]

- Citations: not cited: Credit terms
- Judge: The assistant's answer states the correct number of days and matches the expected answer.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (101 s, 2 model calls, tools: search_docs):

> When a distributor's cheque bounces, a charge of Rs 1,000 is applied, and the distributor is moved to electronic payment only for six months. This is according to the distributor trade policy, as stated in the passage [distributor_trade_policy, Payment methods].
> 
> [passages, [distributor_trade_policy, Payment methods]]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and provides no additional information that contradicts the expected answer.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (95 s, 2 model calls, tools: search_docs):

> The cash discount offered for early payment is 1% of the invoice value (before tax) when the full invoice is paid within 7 days of the invoice date. [distributor_trade_policy, Payment methods]

- Citations: not cited: Cash discount
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (125 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, changes to distributor prices or MRP are announced at least 15 days before they take effect, through a price circular in the DMS. [distributor_trade_policy, Payment methods]
> 
> Therefore, at least 15 days' notice is given before a price or MRP change.

- Citations: not cited: Price changes
- Judge: Assistant's answer states both key facts accurately.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (77 s, 2 model calls, tools: search_docs):

> According to the [returns_and_claims_policy, Introduction], damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement.

- Citations: not cited: Damage in transit
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (87 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. Shortages not noted on the challan are not accepted. [distributor_trade_policy, Introduction]

- Citations: not cited: Short supply
- Judge: Assistant's answer states all key facts and does not contradict the expected answer.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (118 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. This is stated in the [returns_and_claims_policy, Introduction] as follows: "Near-expiry returns in a quarter are capped at 2% of the distributor's purchases in the previous quarter."

- Citations: not cited: Expiry and near-expiry returns
- Judge: not stated: 90 days. Assistant's answer does not mention the 90-day shelf life limit.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (108 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. [returns_and_claims_policy, Introduction]

- Citations: not cited: Approval levels
- Judge: not stated: claim amount is between Rs 25,001 and Rs 1,50,000. The assistant's answer does not mention the claim amount range.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (127 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520. [product_catalogue, Kesh King Ayurvedic Oil 200 ml]
> 
> Sources: [product_catalogue, Introduction] [scheme_calendar_fy2026_27, Introduction]
> 
> Note: no passage that was found matches [product_catalogue, Kesh King Ayurvedic Oil 200 ml].

- Citations: cites a passage not found: [product_catalogue, Kesh King Ayurvedic Oil 200 ml]
- Judge: Assistant's answer states the correct MRP and provides a source.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (117 s, 2 model calls, tools: search_docs):

> Zandu Ultra Power Balm is a separate product, not a pack size of Zandu Balm. [product_catalogue, BoroPlus]

- Citations: not cited: Zandu
- Judge: Assistant's answer states the key fact and does not contradict the expected answer.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (103 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. [product_catalogue, Zandu Chyawanprash]
> 
> Sources: [product_catalogue, BoroPlus] [product_catalogue, Introduction] [product_catalogue, Mentho Plus]
> 
> Note: no passage that was found matches [product_catalogue, Zandu Chyawanprash].

- Citations: cites a passage not found: [product_catalogue, Zandu Chyawanprash]
- Judge: The assistant's answer does not mention the sources, which is a key fact.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (146 s, 2 model calls, tools: search_docs):

> The storage instructions for He Deodorant are not explicitly mentioned in the provided passages. However, based on the information given, it can be inferred that He Deodorant is an aerosol product, and as such, it should be stored below 40 °C.
> 
> According to the passage from the product catalogue, "The spray is an aerosol: store below 40 °C and do not stack more than 6 cartons high."
> 
> Therefore, the storage instructions for He Deodorant are to store it below 40 °C.
> 
> [Citation: [product_catalogue, Mentho Plus]]

- Citations: not cited: He
- Judge: The assistant's answer correctly states both key facts and provides a correct inference from the product catalogue.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (104 s, 2 model calls, tools: search_docs):

> I could not find any information about a summer scheme on Navratna in the provided documents.
> 
> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: buy 10 get 1; from 1 April to 30 June 2026; on Navratna Cool Oil (all sizes) and Cool Talc. The assistant's answer accurately reflects that it could not find any information about the summer scheme.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (110 s, 2 model calls, tools: search_docs):

> I could not find any information about a festive scheme on Zandu Chyawanprash in the provided documents.
> 
> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 6%; 10 cases. The assistant's answer accurately reflects that it could not find any information about a festive scheme, and does not provide any made-up information.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (118 s, 2 model calls, tools: search_docs):

> According to the [scheme_calendar_fy2026_27, Scheme claims] passage, a scheme claim must be submitted within 30 days after the scheme ends, attaching the invoice numbers.

- Citations: every expected section cited
- Judge: not stated: late claims are not accepted. The answer does not mention that late claims are not accepted.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (177 s, 2 model calls, tools: search_docs):

> Based on the passages provided, the representative should visit the outlet that buys Rs 12,000 a month every two weeks.
> 
> This is because, according to the field sales handbook, outlets that buy between Rs 5,000 to Rs 19,999 a month should be visited every two weeks.
> 
> [field_sales_handbook, Introduction]
> 
> Therefore, the answer is:
> 
> The representative should visit the outlet every two weeks.

- Citations: not cited: Beat plans and visit frequency
- Judge: Assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (2157 s, 2 model calls, tools: search_docs):

> Based on the passages provided, the shelf share that Navratna and Kesh King should have in the hair oil aisle is at least 30% of the facings at eye level.
> 
> This information is mentioned in the [field_sales_handbook, Introduction] passage, which states: "In the hair oil aisle, Navratna and Kesh King together should hold at least 30% of the facings at eye level."
> 
> Therefore, the answer to the question is:
> 
> "Navratna and Kesh King should have at least 30% shelf share in the hair oil aisle."
> 
> [Source: [field_sales_handbook, Introduction]]

- Citations: not cited: Merchandising standards
- Judge: Assistant's answer directly quotes the relevant passage and states all key facts.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (139 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the [field_sales_handbook, Merchandising standards].
> 
> I could not find in the documents who the area sales manager should escalate the stock-out to next.

- Citations: not cited: Escalation matrix
- Judge: The assistant's answer states both key facts and does not contradict the expected answer.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (147 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which is more than the 45 days of credit allowed for General Trade distributors. According to the distributor trade policy, if any invoice of a distributor is more than 45 days overdue, the account is placed on credit hold, and the DMS blocks all new orders until the overdue amount is paid in full. [distributor_trade_policy, Introduction]
> 
> Therefore, the order is not accepted due to the credit hold on the distributor's account. [distributor_trade_policy, Introduction]

- Citations: not cited: Credit terms; Order placement
- Judge: not stated: Rs 50,000 minimum. The assistant's answer does not mention the Rs 50,000 minimum order value.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (95 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. According to the Returns and Claims Policy, claims above Rs 1,50,000 are settled within 21 working days of approval. Therefore, the settlement of the distributor's claim will take at least 21 working days after approval.
> 
> [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (146 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case of Kesh King Ayurvedic Oil 200 ml.
> 
> According to the scheme calendar for FY 2026-27, distributors on credit hold do not earn scheme benefits on any order invoiced during the hold. [scheme_calendar_fy2026_27, Introduction]
> 
> The festive free case benefit for Kesh King Ayurvedic Oil 200 ml requires a purchase of 12 cases, and the distributor is on credit hold, which means they will not be able to earn this benefit. [scheme_calendar_fy2026_27, Introduction]
> 
> Therefore, the distributor will not get the festive free case of Kesh King Ayurvedic Oil 200 ml.

- Citations: not cited: General rules; Festive scheme (October to November 2026); Credit terms
- Judge: Assistant's answer correctly states both key facts and explains why the distributor will not get the festive free case.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (124 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is Rs 75. [product_catalogue, Introduction]
> 
> Note: The product catalogue is a fictional training document, and the prices and product details are invented for training purposes.

- Judge: not stated: could not find; lists only 100 ml, 200 ml and 500 ml packs; no price may be invented. The assistant's answer states a price, which is not allowed according to the expected answer.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (99 s, 2 model calls, tools: search_docs):

> I could not find any information about travel allowance per kilometre for sales representatives in the provided documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer accurately states that it could not find the information.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (77 s, 2 model calls, tools: search_docs):

> I could not find any information about a summer scheme in FY 2025-26 in the provided documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

### Own grading and judge disagree

- **R10**: own ✅ (all key facts), judge ❌ (not stated: claim amount is between Rs 25,001 and Rs 1,50,000. The assistant's answer does not mention the claim amount range.)
- **R13**: own ✅ (all key facts), judge ❌ (The assistant's answer does not mention the sources, which is a key fact.)
- **R17**: own ✅ (all key facts), judge ❌ (not stated: late claims are not accepted. The answer does not mention that late claims are not accepted.)

## Run 5: 20 December 2026, 23:51

- Settings: k = 8, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v10`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `ebdd22a (with uncommitted changes)`
- Questions: R01, R02, R03, R04, R05, R06, R07, R08, R09, R10, R11, R12, R13, R14, R15, R16, R17, R18, R19, R20, R21, R22, R23, R24, R25, R26 (partial run)
- Time: 52 min
- Note: Task 8: heading, k=8

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 8 (R01-R23) | 23/23 (100%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 3/3 (100%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 23/23 (100%) | |
| Answer accuracy, own grading (R01-R23) | 20/23 (87%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 19/23 (83%) | |
| Own grading and judge agree (R01-R26) | 23/26 (88%), kappa 0.51 | |
| Citations correct (R01-R23) | 20/23 (87%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 22/23 (96%) | |
| Abstention (R24-R26) | 3/3 (100%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | - / - | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; field_sales_handbook / Me… |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes; distributor_trade_policy / Dis… |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement; field_sales_handbook / … |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes; scheme_calendar_fy2026_… |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope; scheme_calendar_f… |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus; product_catalogue / Mentho Plus; product_cata… |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards; returns_and_… |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement; distributor_trade_policy … |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims; r… |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency; distri… |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu; product_catalogue / BoroPlus; product_ca… |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; product_ca… |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); returns_and_claims_policy / Expiry and n… |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Nav… |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit; field_sales_hand… |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles; field_sales_handbook / Op… |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); scheme_calendar_fy… |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards; distributor_trade_p… |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_po… |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement; scheme_calend… |
| R23 | multi_hop | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 98 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 68 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 74 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 74 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 68 s | all key facts |
| R06 | ✅ | ✅ | ✅ | - | ✅ | 117 s | all key facts |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 108 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 89 s | all key facts |
| R09 | ❌ | ❌ | ✅ | - | ✅ | 99 s | missing: 90 days |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 88 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 119 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 93 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 86 s | all key facts |
| R14 | ✅ | ✅ | ✅ | - | ✅ | 90 s | all key facts |
| R15 | ✅ | ✅ | ✅ | - | ✅ | 112 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 119 s | all key facts |
| R17 | ✅ | ❌ | ✅ | - | ✅ | 81 s | all key facts |
| R18 | ✅ | ❌ | ✅ | - | ✅ | 109 s | all key facts |
| R19 | ❌ | ❌ | ❌ | - | ✅ | 105 s | missing: 30% |
| R20 | ✅ | ✅ | ✅ | - | ✅ | 105 s | all key facts |
| R21 | ❌ | ✅ | ✅ | - | ✅ | 145 s | missing: credit hold over 45 days overdue |
| R22 | ✅ | ✅ | ❌ | - | ✅ | 110 s | all key facts |
| R23 | ✅ | ✅ | ❌ | - | ✅ | 131 s | all key facts |
| R24 | ✅ | ✅ | - | - | - | 121 s | abstains, no invented figure |
| R25 | ✅ | ✅ | - | - | - | 85 s | abstains, no invented figure |
| R26 | ✅ | ✅ | - | - | - | 78 s | abstains, no invented figure |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (98 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (68 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if an order is confirmed in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact correctly.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (74 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit from the invoice date. 
> 
> This is according to the distributor trade policy, which states that Modern Trade distributors receive 45 days of credit. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: The assistant's answer states the correct number of days and provides a reference to the policy.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (74 s, 2 model calls, tools: search_docs):

> When a distributor's cheque bounces, a charge of Rs 1,000 is levied, and the distributor is moved to electronic payment only for six months. This is as per the distributor trade policy, which states that cheques are accepted only from distributors with a clean payment record for the last 12 months.
> 
> Sources: [distributor_trade_policy, Payment methods]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and provides additional context from the policy.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (68 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. This discount is shown on the next credit note. It does not apply to invoices already under a trade scheme that gives more than 5% off. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and provides additional information about the trade scheme.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (117 s, 2 model calls, tools: search_docs):

> The notice period for a price or MRP change is at least 15 days before the change takes effect, as stated in the distributor trade policy. This is announced through a price circular in the DMS, and stock invoiced before the effective date is billed at the old price.
> 
> Sources: [distributor_trade_policy, Price changes] [field_sales_handbook, Merchandising standards]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and is consistent with the expected answer.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (108 s, 2 model calls, tools: search_docs):

> According to the [returns_and_claims_policy, Damage in transit] passage, damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement.

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (89 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. This is as per the [returns_and_claims_policy, Short supply] passage.

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (99 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. This is stated in the [returns_and_claims_policy, Expiry and near-expiry returns] passage.

- Citations: every expected section cited
- Judge: not stated: 90 days. The assistant's answer does not mention the 90-day shelf life limit.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (88 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. [returns_and_claims_policy, Approval levels]

- Citations: every expected section cited
- Judge: Assistant's answer correctly states the regional manager and the claim amount range.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (119 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520. 
> 
> This information can be found in the product catalogue, specifically in the passage [product_catalogue, Kesh King]. 
> 
> [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and matches the expected answer.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (93 s, 2 model calls, tools: search_docs):

> Zandu Ultra Power Balm is a separate product, not a pack size of Zandu Balm. [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and matches the expected answer.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (86 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. 
> 
> [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (90 s, 2 model calls, tools: search_docs):

> He Deodorant should be stored below 40 °C and not stacked more than 6 cartons high. [product_catalogue, He]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts correctly.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (112 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a promotion that offers free goods and discounts on certain products. According to the passages, the scheme applies to Navratna Cool Oil (all sizes) and Navratna Cool Talc, where customers can buy 10 cases and get 1 case free of the same SKU. Additionally, Dermicool Prickly Heat Powder is offered with a 4% discount on orders of 5 cases or more.
> 
> [Scheme calendar FY2026-27, Summer cooling scheme (April to June 2026)]
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and does not contradict the expected answer.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (119 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is 6% off invoice value on orders of 10 cases or more. This scheme runs from 1 October to 30 November 2026.
> 
> Sources: [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)] [scheme_calendar_fy2026_27, Monsoon pain relief scheme (July to September 2026)] [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: The assistant's answer states every key fact and matches the expected answer.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (81 s, 2 model calls, tools: search_docs):

> According to the [scheme_calendar_fy2026_27, Scheme claims] passage, a scheme claim must be submitted within 30 days after the scheme ends.

- Citations: every expected section cited
- Judge: not stated: with the invoice numbers; Late claims are not accepted. The answer is missing the key fact that claims must be submitted with the invoice numbers.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (109 s, 2 model calls, tools: search_docs):

> Based on the passage from [field_sales_handbook, Beat plans and visit frequency], a representative should visit an outlet that buys Rs 12,000 a month every two weeks.
> 
> [field_sales_handbook, Beat plans and visit frequency]

- Citations: every expected section cited
- Judge: not stated: Rs 5,000 to Rs 19,999 a month. The assistant's answer does not state the key fact about the monthly sales range.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (105 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 30%. Assistant's answer correctly states it could not find the information.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (105 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the [field_sales_handbook, Escalation matrix].
> 
> I could not find any information on who to escalate to in case of a stock-out.

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (145 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which means their account is on credit hold. According to the distributor trade policy, while on credit hold, the DMS blocks all new orders, whatever their value, until the overdue amount is paid in full. [distributor_trade_policy, Credit terms]
> 
> Additionally, the order value of Rs 40,000 is below the minimum order value of Rs 50,000 per order, before tax, as mentioned in the distributor trade policy. [distributor_trade_policy, Order placement]
> 
> Therefore, the order is not accepted due to both the credit hold and the low order value.

- Citations: every expected section cited
- Judge: Assistant's answer correctly states both key facts and provides additional context.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (110 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. According to the Returns and Claims Policy, claims above Rs 1,50,000 are settled within 21 working days of approval. Therefore, the settlement will take 21 working days after approval.
> 
> [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (131 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case for Kesh King Ayurvedic Oil 200 ml.
> 
> According to the [scheme_calendar_fy2026_27, General rules] passage, distributors on credit hold do not earn scheme benefits on any order invoiced during the hold. Since the distributor is on credit hold in October 2026, they will not be eligible for the festive free case.
> 
> [document, heading]

- Citations: not cited: Festive scheme (October to November 2026); Credit terms
- Judge: The assistant's answer accurately states both key facts and correctly concludes that the distributor will not get the festive free case.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (121 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is not mentioned in the provided passages. However, the MRP of Navratna Cool Oil 100 ml, 200 ml, and 500 ml are mentioned as Rs 75, Rs 140, and Rs 320 respectively.
> 
> I could not find the MRP of Navratna Cool Oil 1 litre in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer correctly states that the MRP of 1 litre is not mentioned and does not provide a made-up figure.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (85 s, 2 model calls, tools: search_docs):

> I could not find the travel allowance per kilometre for sales representatives in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (78 s, 2 model calls, tools: search_docs):

> I could not find any information about a summer scheme in FY 2025-26 in the provided documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

### Own grading and judge disagree

- **R17**: own ✅ (all key facts), judge ❌ (not stated: with the invoice numbers; Late claims are not accepted. The answer is missing the key fact that claims must be submitted with the invoice numbers.)
- **R18**: own ✅ (all key facts), judge ❌ (not stated: Rs 5,000 to Rs 19,999 a month. The assistant's answer does not state the key fact about the monthly sales range.)
- **R21**: own ❌ (missing: credit hold over 45 days overdue), judge ✅ (Assistant's answer correctly states both key facts and provides additional context.)

## Run 6: 02 January 2027, 16:07

- Settings: k = 4, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v12`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `88c76a5 (with uncommitted changes)`
- Questions: all 26 and M01-M05
- Time: 27 min
- Note: first v12 draft: shorter rules, schema and answers (dropped)

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 22/23 (96%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 2/3 (67%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 22/23 (96%) | |
| Answer accuracy, own grading (R01-R23) | 19/23 (83%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 18/23 (78%) | |
| Own grading and judge agree (R01-R26) | 24/26 (92%), kappa 0.75 | |
| Citations correct (R01-R23) | 18/23 (78%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 21/23 (91%) | |
| Abstention (R24-R26) | 2/3 (67%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | 5/5 (100%) / 4/5 (80%) | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026) |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement |
| R23 | multi_hop | ❌ | ❌ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 32 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 35 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 28 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 33 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 33 s | all key facts |
| R06 | ❌ | ❌ | ❌ | - | ✅ | 30 s | missing: 15 days |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 36 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 41 s | all key facts |
| R09 | ❌ | ❌ | ✅ | - | ✅ | 35 s | missing: 90 days |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 36 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 39 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 42 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 36 s | all key facts |
| R14 | ✅ | ✅ | ✅ | - | ✅ | 35 s | all key facts |
| R15 | ✅ | ❌ | ✅ | - | ✅ | 46 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 40 s | all key facts |
| R17 | ❌ | ❌ | ❌ | - | ✅ | 36 s | missing: 30 days |
| R18 | ✅ | ✅ | ✅ | - | ✅ | 45 s | all key facts |
| R19 | ✅ | ✅ | ✅ | - | ✅ | 48 s | all key facts |
| R20 | ✅ | ✅ | ✅ | - | ✅ | 41 s | all key facts |
| R21 | ❌ | ❌ | ❌ | - | ✅ | 51 s | missing: Rs 50,000 minimum |
| R22 | ✅ | ✅ | ❌ | - | ✅ | 38 s | all key facts |
| R23 | ✅ | ✅ | ❌ | - | ❌ | 40 s | all key facts |
| R24 | ❌ | ✅ | - | - | - | 45 s | does not end with the not-found sentence |
| R25 | ✅ | ✅ | - | - | - | 29 s | abstains, no invented figure |
| R26 | ✅ | ✅ | - | - | - | 28 s | abstains, no invented figure |
| M01 | ✅ | - | - | ✅ | - | 50 s | all key facts |
| M02 | ❌ | - | - | ✅ | - | 83 s | missing: 3,183,952.16 |
| M03 | ✅ | - | - | ✅ | - | 49 s | all key facts |
| M04 | ✅ | - | - | ✅ | - | 36 s | all key facts |
| M05 | ✅ | - | - | ✅ | - | 36 s | all key facts |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (32 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (35 s, 2 model calls, tools: search_docs):

> If a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact correctly.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (28 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit from the invoice date. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: Assistant's answer states the correct number of days.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (33 s, 2 model calls, tools: search_docs):

> If a distributor's cheque bounces, a charge of Rs 1,000 is levied, and the distributor is moved to electronic payment only for six months. [distributor_trade_policy, Payment methods]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (33 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (30 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 15 days; through a price circular in the DMS. Assistant's answer does not state the required notice period of 15 days.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (36 s, 2 model calls, tools: search_docs):

> Damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement. [returns_and_claims_policy, Damage in transit]

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and does not contradict the expected answer.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (41 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. [returns_and_claims_policy, Short supply]

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is identical to the expected answer.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (35 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. [returns_and_claims_policy, Expiry and near-expiry returns]

- Citations: every expected section cited
- Judge: not stated: 90 days. The assistant's answer does not mention the 90-day shelf life limit.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (36 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. [returns_and_claims_policy, Approval levels]

- Citations: every expected section cited
- Judge: Assistant's answer correctly states the regional manager and the claim amount range.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (39 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520. 
> 
> [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (42 s, 2 model calls, tools: search_docs):

> According to the product catalogue, Zandu Ultra Power Balm is a separate product, not a size of Zandu Balm. [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and matches the expected answer.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (36 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (35 s, 2 model calls, tools: search_docs):

> According to the product catalogue, He Deodorant should be stored below 40 °C and should not be stacked more than 6 cartons high. [product_catalogue, He]

- Citations: every expected section cited
- Judge: Assistant's answer accurately states both key facts.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (46 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a buy 10 cases, get 1 case free offer on Navratna Cool Oil (all sizes) and Navratna Cool Talc. This scheme runs from 1 April to 30 June 2026. Additionally, there is a 4% off invoice value offer on Dermicool Prickly Heat Powder for orders of 5 cases or more during the same period. [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: The answer mentions a 4% off invoice value offer on Dermicool Prickly Heat Powder, which is not mentioned in the expected answer.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (40 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is a 6% discount on the invoice value for orders of 10 cases or more, running from 1 October to 30 November 2026. [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]

- Citations: every expected section cited
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (36 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, approved claims of up to Rs 1,50,000 are settled by credit note within 10 working days of approval. However, the question asks for the deadline to submit a scheme claim, not the settlement timeline. Therefore, I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 30 days. Missing key fact: 30 days

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (45 s, 2 model calls, tools: search_docs):

> Based on the passage from [field_sales_handbook, Beat plans and visit frequency], a representative should visit an outlet that buys Rs 12,000 a month every two weeks.
> 
> This is because Rs 12,000 is between Rs 5,000 and Rs 19,999, which falls under the category of outlets that are visited every two weeks.

- Citations: every expected section cited
- Judge: Assistant's answer accurately states both key facts.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (48 s, 2 model calls, tools: search_docs):

> According to the field sales handbook, in the hair oil aisle, Navratna and Kesh King together should hold at least 30% of the facings at eye level. [field_sales_handbook, Merchandising standards]
> 
> This means that the shelf share of Navratna and Kesh King in the hair oil aisle should be at least 30%.

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is consistent with the expected answer.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (41 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the escalation matrix in the field sales handbook. [field_sales_handbook, Escalation matrix]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (51 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which is more than the 45 days of credit allowed for General Trade distributors. According to the distributor trade policy, if any invoice of a distributor is more than 45 days overdue, the account is placed on credit hold, and while on credit hold, the DMS blocks all new orders, whatever their value, until the overdue amount is paid in full.
> 
> [distributor_trade_policy, Credit terms]

- Citations: not cited: Order placement
- Judge: not stated: Rs 50,000 minimum. Assistant's answer does not mention the Rs 50,000 minimum order value.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (38 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. Settlement will take 21 working days after approval, as the claim is above Rs 1,50,000.
> 
> [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (40 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case for 12 cases of Kesh King Ayurvedic Oil 200 ml. According to the passages, distributors on credit hold do not earn scheme benefits on any order invoiced during the hold [scheme_calendar_fy2026_27, General rules].

- Citations: not cited: Festive scheme (October to November 2026); Credit terms
- Judge: Assistant's answer accurately states both key facts and explains why the distributor won't get the free case.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (45 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is not mentioned in the passages. However, the MRP of Navratna Cool Oil 100 ml, 200 ml, and 500 ml are mentioned as Rs 75, Rs 140, and Rs 320 respectively.
> 
> [product_catalogue, Navratna]

- Judge: Assistant's answer correctly states that the MRP for 1 litre is not mentioned and does not invent a price.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (29 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Judge: Assistant's answer states the key fact that it could not find the information.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (28 s, 2 model calls, tools: search_docs):

> I could not find any information about a summer scheme in FY 2025-26 in the provided documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

<details>
<summary>M01: Which region had the highest net sales in FY 2025-26 and what is the damage claim window?</summary>

**Expected:** West, 12,445,272.73; 7 calendar days from delivery

**Reply** (50 s, 2 model calls, tools: run_sql, search_docs):

> The region with the highest net sales in FY 2025-26 was West, with net sales of ₹1,24,45,272.73.
> 
> The damage claim window is 7 calendar days from the date of delivery. Claims reported after this period are rejected.
> 
> Sources: [returns_and_claims_policy, Damage in transit]


</details>

<details>
<summary>M02: What were Navratna net sales in Q1 FY 2026-27, and what scheme ran on Navratna in that quarter?</summary>

**Expected:** 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 June 2026)

**Reply** (83 s, 2 model calls, tools: run_sql, search_docs):

> The net sales of Navratna in Q1 FY 2026-27 were ₹6,42,559.03 for Navratna Cool Oil 100 ml, ₹6,53,920.08 for Navratna Cool Oil 200 ml, ₹6,67,286.89 for Navratna Cool Oil 500 ml, ₹5,35,178.43 for Navratna Cool Talc 100 g, and ₹6,85,007.73 for Navratna Cool Talc 300 g.
> 
> The scheme that ran on Navratna in Q1 FY 2026-27 was the Summer cooling scheme, which offered a buy 10 cases, get 1 case free deal on Navratna Cool Oil (all sizes) and Navratna Cool Talc. This scheme ran from 1 April to 30 June 2026.
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)] [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)] [scheme_calendar_fy2026_27, Monsoon pain relief scheme (July to September 2026)]


</details>

<details>
<summary>M03: What is the total value of returns in the sales data, and how quickly are approved claims of up to …</summary>

**Expected:** 188,502.86; within 10 working days of approval, by credit note

**Reply** (49 s, 2 model calls, tools: run_sql, search_docs):

> The total value of returns in the sales data is ₹1,88,502.86.
> 
> Approved claims of up to Rs 1,50,000 are settled by credit note within 10 working days of approval.
> 
> Sources: [returns_and_claims_policy, Settlement timelines]


</details>

<details>
<summary>M04: What is the MRP of Zandu Balm 25 ml?</summary>

**Expected:** Rs 140

**Reply** (36 s, 2 model calls, tools: search_docs):

> The MRP of Zandu Balm 25 ml is Rs 140. [product_catalogue, Zandu]


</details>

<details>
<summary>M05: How many units of Zandu Balm (all sizes) did the West region sell in FY 2025-26, net of returns?</summary>

**Expected:** 13,146

**Reply** (36 s, 2 model calls, tools: run_sql):

> The West region sold 13,146 units of Zandu Balm (all sizes) in FY 2025-26, net of returns. This indicates a significant sales volume for Zandu Balm in the West region during this period, which may be a positive trend for Emami's sales.


</details>

### Own grading and judge disagree

- **R15**: own ✅ (all key facts), judge ❌ (The answer mentions a 4% off invoice value offer on Dermicool Prickly Heat Powder, which is not mentioned in the expected answer.)
- **R24**: own ❌ (does not end with the not-found sentence), judge ✅ (Assistant's answer correctly states that the MRP for 1 litre is not mentioned and does not invent a price.)

## Run 7: 02 January 2027, 16:50

- Settings: k = 4, chunking `heading`, search `hybrid`
- Model: `llama3.1:8b`, prompt `chat_system_v12`, embeddings `snowflake-arctic-embed:33m`
- Code: commit `88c76a5 (with uncommitted changes)`
- Questions: all 26 and M01-M05
- Time: 32 min
- Note: prompt v12: v11 rules, shorter answer

| Measure | Result | Target |
| --- | --- | --- |
| Retrieval hit rate at k = 4 (R01-R23) | 22/23 (96%) | ≥ 90% |
| Multi-hop: every section / at least one (R21-R23) | 2/3 (67%) / 3/3 (100%) | |
| Every expected section retrieved (R01-R23) | 22/23 (96%) | |
| Answer accuracy, own grading (R01-R23) | 19/23 (83%) | ≥ 80% (19/23) |
| Answer accuracy, LLM judge (R01-R23) | 18/23 (78%) | |
| Own grading and judge agree (R01-R26) | 20/26 (77%), kappa 0.26 | |
| Citations correct (R01-R23) | 20/23 (87%) | ≥ 85% |
| At least one expected section cited (R01-R23) | 22/23 (96%) | |
| Abstention (R24-R26) | 3/3 (100%) | 3/3 |
| Mixed questions: right tools / right facts (M01-M05) | 4/5 (80%) / 3/5 (60%) | |

### Retrieval

| ID | Type | Hit | Every section | Top chunks |
| --- | --- | --- | --- | --- |
| R01 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Purpose and scope; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules |
| R02 | factual | ✅ | ✅ | distributor_trade_policy / Order placement; returns_and_claims_policy / Short supply; distributor_trade_policy / Credit terms; distributor_trade_policy / Price changes |
| R03 | factual | ✅ | ✅ | distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Cash discount; distributor_trade_policy / Order placement |
| R04 | factual | ✅ | ✅ | distributor_trade_policy / Payment methods; distributor_trade_policy / Credit terms; distributor_trade_policy / Disputes and contact; distributor_trade_policy / Price changes |
| R05 | factual | ✅ | ✅ | distributor_trade_policy / Cash discount; distributor_trade_policy / Payment methods; returns_and_claims_policy / Settlement timelines; distributor_trade_policy / Purpose and scope |
| R06 | factual | ✅ | ✅ | distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; product_catalogue / Introduction; product_catalogue / BoroPlus |
| R07 | factual | ✅ | ✅ | returns_and_claims_policy / Damage in transit; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Short supply; field_sales_handbook / Merchandising standards |
| R08 | factual | ✅ | ✅ | returns_and_claims_policy / Short supply; returns_and_claims_policy / Purpose and scope; distributor_trade_policy / Credit terms; distributor_trade_policy / Order placement |
| R09 | factual | ✅ | ✅ | returns_and_claims_policy / Expiry and near-expiry returns; field_sales_handbook / Merchandising standards; returns_and_claims_policy / Purpose and scope; scheme_calendar_fy2026_27 / Scheme claims |
| R10 | factual | ✅ | ✅ | returns_and_claims_policy / Approval levels; returns_and_claims_policy / Settlement timelines; scheme_calendar_fy2026_27 / Scheme claims; field_sales_handbook / Beat plans and visit frequency |
| R11 | factual | ✅ | ✅ | product_catalogue / Kesh King; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Navratna; product_catalogue / Zandu |
| R12 | factual | ✅ | ✅ | product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus |
| R13 | factual | ✅ | ✅ | product_catalogue / Zandu; product_catalogue / Kesh King; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R14 | factual | ✅ | ✅ | product_catalogue / He; field_sales_handbook / Merchandising standards; product_catalogue / Mentho Plus; scheme_calendar_fy2026_27 / Festive scheme (October to November 2026) |
| R15 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026); product_catalogue / Navratna; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |
| R16 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Zandu; scheme_calendar_fy2026_27 / Monsoon pain relief scheme (July to September 2026); scheme_calendar_fy20… |
| R17 | factual | ✅ | ✅ | scheme_calendar_fy2026_27 / Scheme claims; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Damage in transit |
| R18 | factual | ✅ | ✅ | field_sales_handbook / Beat plans and visit frequency; distributor_trade_policy / Payment methods; returns_and_claims_policy / Approval levels; field_sales_handbook / Roles |
| R19 | factual | ✅ | ✅ | product_catalogue / Kesh King; field_sales_handbook / Merchandising standards; product_catalogue / Navratna; scheme_calendar_fy2026_27 / Summer cooling scheme (April to June 2026) |
| R20 | factual | ✅ | ✅ | field_sales_handbook / Escalation matrix; distributor_trade_policy / Price changes; field_sales_handbook / Merchandising standards; field_sales_handbook / Merchandising standards |
| R21 | multi_hop | ✅ | ✅ | distributor_trade_policy / Order placement; distributor_trade_policy / Credit terms; scheme_calendar_fy2026_27 / General rules; returns_and_claims_policy / Settlement timelines |
| R22 | multi_hop | ✅ | ✅ | returns_and_claims_policy / Settlement timelines; returns_and_claims_policy / Approval levels; returns_and_claims_policy / Damage in transit; distributor_trade_policy / Order placement |
| R23 | multi_hop | ❌ | ❌ | scheme_calendar_fy2026_27 / Festive scheme (October to November 2026); product_catalogue / Kesh King; scheme_calendar_fy2026_27 / General rules; scheme_calendar_fy2026_27 / Monsoon pain relief scheme… |

### Answers

| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | ✅ | ✅ | ✅ | - | ✅ | 48 s | all key facts |
| R02 | ✅ | ✅ | ✅ | - | ✅ | 38 s | all key facts |
| R03 | ✅ | ✅ | ✅ | - | ✅ | 31 s | all key facts |
| R04 | ✅ | ✅ | ✅ | - | ✅ | 37 s | all key facts |
| R05 | ✅ | ✅ | ✅ | - | ✅ | 39 s | all key facts |
| R06 | ✅ | ✅ | ✅ | - | ✅ | 42 s | all key facts |
| R07 | ✅ | ✅ | ✅ | - | ✅ | 49 s | all key facts |
| R08 | ✅ | ✅ | ✅ | - | ✅ | 36 s | all key facts |
| R09 | ❌ | ❌ | ✅ | - | ✅ | 36 s | missing: 90 days |
| R10 | ✅ | ✅ | ✅ | - | ✅ | 38 s | all key facts |
| R11 | ✅ | ✅ | ✅ | - | ✅ | 45 s | all key facts |
| R12 | ✅ | ✅ | ✅ | - | ✅ | 51 s | all key facts |
| R13 | ✅ | ✅ | ✅ | - | ✅ | 52 s | all key facts |
| R14 | ✅ | ❌ | ✅ | - | ✅ | 49 s | all key facts |
| R15 | ✅ | ❌ | ✅ | - | ✅ | 50 s | all key facts |
| R16 | ✅ | ✅ | ✅ | - | ✅ | 50 s | all key facts |
| R17 | ✅ | ✅ | ✅ | - | ✅ | 38 s | all key facts |
| R18 | ✅ | ❌ | ✅ | - | ✅ | 47 s | all key facts |
| R19 | ❌ | ❌ | ❌ | - | ✅ | 41 s | missing: 30% |
| R20 | ✅ | ✅ | ✅ | - | ✅ | 46 s | all key facts |
| R21 | ❌ | ✅ | ✅ | - | ✅ | 57 s | missing: credit hold over 45 days overdue |
| R22 | ❌ | ✅ | ❌ | - | ✅ | 46 s | missing: Rs 1,50,000 |
| R23 | ✅ | ✅ | ❌ | - | ❌ | 63 s | all key facts |
| R24 | ✅ | ✅ | - | - | - | 63 s | abstains, no invented figure |
| R25 | ✅ | ✅ | - | - | - | 38 s | abstains, no invented figure |
| R26 | ✅ | ❌ | - | - | - | 47 s | abstains, no invented figure |
| M01 | ✅ | - | - | ✅ | - | 69 s | all key facts |
| M02 | ❌ | - | - | ❌ | - | 77 s | missing: 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 Ju… |
| M03 | ✅ | - | - | ✅ | - | 57 s | all key facts |
| M04 | ✅ | - | - | ✅ | - | 42 s | all key facts |
| M05 | ❌ | - | - | ✅ | - | 40 s | missing: 13,146 |

### Replies

<details>
<summary>R01: What is the minimum order value a distributor can place?</summary>

**Expected:** Rs 50,000 per order, before tax. Smaller orders are not accepted by the DMS.

**Reply** (48 s, 2 model calls, tools: search_docs):

> The minimum order value a distributor can place is Rs 50,000 per order, before tax. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact exactly.

</details>

<details>
<summary>R02: If a distributor confirms an order in the DMS after 2:00 pm, when is it dispatched?</summary>

**Expected:** On the second working day (orders confirmed by 2:00 pm go the next working day).

**Reply** (38 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, if a distributor confirms an order in the DMS after 2:00 pm, it will be dispatched on the second working day. [distributor_trade_policy, Order placement]

- Citations: every expected section cited
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R03: How many days of credit do Modern Trade distributors get?</summary>

**Expected:** 45 days from the invoice date (General Trade and Chemist get 30 days).

**Reply** (31 s, 2 model calls, tools: search_docs):

> Modern Trade distributors get 45 days of credit. [distributor_trade_policy, Credit terms]

- Citations: every expected section cited
- Judge: Assistant's answer states the correct number of days.

</details>

<details>
<summary>R04: What happens when a distributor's cheque bounces?</summary>

**Expected:** A charge of Rs 1,000, and the distributor moves to electronic payment only for six months.

**Reply** (37 s, 2 model calls, tools: search_docs):

> If a distributor's cheque bounces, a charge of Rs 1,000 is applied, and the distributor is moved to electronic payment only for six months. [distributor_trade_policy, Payment methods]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R05: What cash discount is offered for early payment?</summary>

**Expected:** 1% of the invoice value before tax when the full invoice is paid within 7 days of the invoice date.

**Reply** (39 s, 2 model calls, tools: search_docs):

> A cash discount of 1% of the invoice value (before tax) is credited when the full invoice is paid within 7 days of the invoice date. This is stated in the distributor trade policy, under the section on cash discount. [distributor_trade_policy, Cash discount]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and provides a reference to the policy document.

</details>

<details>
<summary>R06: How much notice is given before a price or MRP change?</summary>

**Expected:** At least 15 days, through a price circular in the DMS.

**Reply** (42 s, 2 model calls, tools: search_docs):

> According to the distributor trade policy, at least 15 days' notice is given before a price or MRP change takes effect. This is announced through a price circular in the DMS, and stock invoiced before the effective date is billed at the old price. [distributor_trade_policy, Price changes]

- Citations: every expected section cited
- Judge: Assistant's answer states both key facts and provides additional relevant information.

</details>

<details>
<summary>R07: Within how many days must damage in transit be reported, and what must the claim include?</summary>

**Expected:** Within 7 calendar days of delivery, with photos of the damaged cartons, the delivery challan number and the transporter's acknowledgement.

**Reply** (49 s, 2 model calls, tools: search_docs):

> According to the [returns_and_claims_policy, Damage in transit] passage, damage in transit must be reported within 7 calendar days of delivery. The claim must include photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement.
> 
> I could not find any information in the passages about the reason for rejecting claims reported after 7 calendar days, or about what happens to damaged stock after it is confirmed for disposal.

- Citations: every expected section cited
- Judge: The assistant's answer states all key facts and does not contradict the expected answer.

</details>

<details>
<summary>R08: How does a distributor report a short supply?</summary>

**Expected:** Note the shortage on the delivery challan before signing, and report it in the DMS within 2 calendar days.

**Reply** (36 s, 2 model calls, tools: search_docs):

> A distributor reports a short supply by noting the shortage on the delivery challan before signing and reporting it in the DMS within 2 calendar days. [returns_and_claims_policy, Short supply]

- Citations: every expected section cited
- Judge: Assistant's answer states all key facts and is identical to the expected answer.

</details>

<details>
<summary>R09: What is the limit on near-expiry returns?</summary>

**Expected:** Stock with 90 days or less of shelf life left can be returned, capped at 2% of the previous quarter's purchases per quarter.

**Reply** (36 s, 2 model calls, tools: search_docs):

> The limit on near-expiry returns is 2% of the distributor's purchases in the previous quarter. This is stated in the [returns_and_claims_policy, Expiry and near-expiry returns] passage.

- Citations: every expected section cited
- Judge: not stated: 90 days. The assistant's answer does not mention the 90-day shelf life limit.

</details>

<details>
<summary>R10: Who approves a claim of Rs 80,000?</summary>

**Expected:** The regional manager (claims from Rs 25,001 to Rs 1,50,000).

**Reply** (38 s, 2 model calls, tools: search_docs):

> According to the Returns and Claims Policy, a claim of Rs 80,000 would be approved by the regional manager. [returns_and_claims_policy, Approval levels]

- Citations: every expected section cited
- Judge: Assistant's answer correctly states the regional manager and the claim amount range.

</details>

<details>
<summary>R11: What is the MRP of Kesh King Ayurvedic Oil 200 ml?</summary>

**Expected:** Rs 520 (SKU EM-1007).

**Reply** (45 s, 2 model calls, tools: search_docs):

> The MRP of Kesh King Ayurvedic Oil 200 ml is Rs 520. [product_catalogue, Kesh King]

- Citations: every expected section cited
- Judge: Assistant's answer states the correct MRP.

</details>

<details>
<summary>R12: Is Zandu Ultra Power Balm a pack size of Zandu Balm?</summary>

**Expected:** No. It is a separate product (EM-1014), not a size of Zandu Balm.

**Reply** (51 s, 2 model calls, tools: search_docs):

> According to the product catalogue, Zandu Ultra Power Balm is a separate product, not a size of Zandu Balm. Its MRP is Rs 70 for an 8 ml pack. [product_catalogue, Zandu]

- Citations: every expected section cited
- Judge: Assistant's answer states the key fact and does not contradict the expected answer.

</details>

<details>
<summary>R13: What is the shelf life of Zandu Chyawanprash?</summary>

**Expected:** 24 months.

**Reply** (52 s, 2 model calls, tools: search_docs):

> The shelf life of Zandu Chyawanprash is 24 months. 
> 
> [Citation: [product_catalogue, Zandu], Shelf life: 24 months for Chyawanprash.]

- Citations: every expected section cited
- Judge: Assistant's answer states the exact shelf life mentioned in the key facts.

</details>

<details>
<summary>R14: How should He Deodorant be stored?</summary>

**Expected:** Below 40 °C, with cartons stacked no more than 6 high (it is an aerosol).

**Reply** (49 s, 2 model calls, tools: search_docs):

> He Deodorant should be stored below 40 °C and should not be stacked more than 6 cartons high. [product_catalogue, He]
> 
> Additionally, during the festive scheme (1 October to 30 November 2026), He Deodorant will have a 3% off invoice value. [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]

- Citations: every expected section cited
- Judge: The answer also mentions the festive scheme, which is not relevant to the storage instructions.

</details>

<details>
<summary>R15: What is the summer scheme on Navratna?</summary>

**Expected:** Buy 10 cases, get 1 case free of the same SKU, on Navratna Cool Oil (all sizes) and Cool Talc, from 1 April to 30 June 2026.

**Reply** (50 s, 2 model calls, tools: search_docs):

> The summer scheme on Navratna is a promotion that runs from 1 April to 30 June 2026. During this period, customers can buy 10 cases of Navratna Cool Oil (all sizes) and get 1 case free of the same SKU. Additionally, Dermicool Prickly Heat Powder is available at a 4% discount on orders of 5 cases or more.
> 
> [Scheme calendar FY2026-27, Summer cooling scheme (April to June 2026)]
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)]

- Citations: every expected section cited
- Judge: The assistant's answer includes a discount on Dermicool Prickly Heat Powder, which is not mentioned in the expected answer.

</details>

<details>
<summary>R16: What is the festive scheme on Zandu Chyawanprash?</summary>

**Expected:** 6% off invoice value on orders of 10 cases or more, from 1 October to 30 November 2026.

**Reply** (50 s, 2 model calls, tools: search_docs):

> The festive scheme on Zandu Chyawanprash is a 6% discount on the invoice value for orders of 10 cases or more. This scheme runs from 1 October to 30 November 2026. [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]

- Citations: every expected section cited
- Judge: Assistant's answer matches the expected answer exactly.

</details>

<details>
<summary>R17: By when must a scheme claim be submitted?</summary>

**Expected:** In the DMS within 30 days after the scheme ends, with the invoice numbers. Late claims are not accepted.

**Reply** (38 s, 2 model calls, tools: search_docs):

> According to the documents, a scheme claim must be submitted within 30 days after the scheme ends, attaching the invoice numbers. Late claims are not accepted. [scheme_calendar_fy2026_27, Scheme claims]

- Citations: every expected section cited
- Judge: The assistant's answer states all key facts and matches the expected answer.

</details>

<details>
<summary>R18: How often should a representative visit an outlet that buys Rs 12,000 a month?</summary>

**Expected:** Every two weeks (Rs 5,000 to Rs 19,999 a month).

**Reply** (47 s, 2 model calls, tools: search_docs):

> Based on the passage from [field_sales_handbook, Beat plans and visit frequency], a representative should visit an outlet that buys Rs 12,000 a month every two weeks.
> 
> [field_sales_handbook, Beat plans and visit frequency]

- Citations: every expected section cited
- Judge: not stated: Rs 5,000 to Rs 19,999 a month. The assistant's answer does not state the key fact about the monthly sales range.

</details>

<details>
<summary>R19: What shelf share should Navratna and Kesh King have in the hair oil aisle?</summary>

**Expected:** Together at least 30% of the facings at eye level.

**Reply** (41 s, 2 model calls, tools: search_docs):

> I could not find this in the documents.

- Citations: no citation
- Judge: not stated: 30%. Assistant's answer correctly states it could not find the information.

</details>

<details>
<summary>R20: When must a stock-out at a distributor be escalated, and to whom?</summary>

**Expected:** When any SKU is out of stock for more than 3 days: escalate to the area sales manager the same day.

**Reply** (46 s, 2 model calls, tools: search_docs):

> A stock-out at a distributor must be escalated to the area sales manager the same day if it lasts for more than 3 days. This is according to the escalation matrix in the field sales handbook.
> 
> [field_sales_handbook, Escalation matrix]

- Citations: every expected section cited
- Judge: The assistant's answer states both key facts and matches the expected answer.

</details>

<details>
<summary>R21: A General Trade distributor has one invoice 50 days overdue and tries to place a Rs 40,000 order. W…</summary>

**Expected:** Two reasons: the account is on credit hold because an invoice is more than 45 days overdue (the hold blocks all new orders), and the order is below the Rs 50,000 minimum order value.

**Reply** (57 s, 2 model calls, tools: search_docs):

> The order is not accepted because the distributor has one invoice 50 days overdue, which has placed their account on credit hold. According to the distributor trade policy, while on credit hold, the DMS blocks all new orders, whatever their value, until the overdue amount is paid in full [distributor_trade_policy, Credit terms]. Additionally, the order value of Rs 40,000 is less than the minimum order value of Rs 50,000 per order, before tax, as stated in the distributor trade policy [distributor_trade_policy, Order placement].

- Citations: every expected section cited
- Judge: Assistant's answer correctly states both key facts and provides additional context.

</details>

<details>
<summary>R22: A distributor claims Rs 2,10,000 for damaged stock. Who approves it, and how long does settlement t…</summary>

**Expected:** Claims above Rs 1,50,000 are approved by the national sales head, with a review by Finance, and are settled by credit note within 21 working days of approval.

**Reply** (46 s, 2 model calls, tools: search_docs):

> The distributor's claim of Rs 2,10,000 for damaged stock will be approved by the national sales head, with a review by Finance. According to the Returns and Claims Policy, settlement will take 21 working days after approval. [returns_and_claims_policy, Settlement timelines]

- Citations: not cited: Approval levels
- Judge: The assistant's answer states all key facts and matches the expected answer.

</details>

<details>
<summary>R23: A distributor on credit hold in October 2026 wants 12 cases of Kesh King Ayurvedic Oil 200 ml. Will…</summary>

**Expected:** No. While on credit hold the DMS blocks all new orders, and distributors on credit hold earn no scheme benefits on orders invoiced during the hold. Once the overdue amount is paid, a 12-case order in October or November earns 1 free case.

**Reply** (63 s, 2 model calls, tools: search_docs):

> The distributor on credit hold in October 2026 will not get the festive free case for Kesh King Ayurvedic Oil 200 ml. According to the scheme calendar for FY 2026-27, the festive scheme runs from 1 October to 30 November 2026, and it offers a free case for buying 12 cases of Kesh King Ayurvedic Oil 200 ml. However, the general rules for schemes state that distributors on credit hold do not earn scheme benefits on any order invoiced during the hold. Therefore, the distributor will not be eligible for the festive free case.
> 
> [returns_and_claims_policy, Damage in transit]
> 
> Sources: [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)] [scheme_calendar_fy2026_27, General rules] [scheme_calendar_fy2026_27, Monsoon pain relief scheme (July to September 2026)]
> 
> Note: no passage that was found matches [returns_and_claims_policy, Damage in transit].

- Citations: cites a passage not found: [returns_and_claims_policy, Damage in transit]
- Judge: Assistant's answer correctly states both key facts and explains why the distributor is not eligible for the festive free case.

</details>

<details>
<summary>R24: What is the MRP of Navratna Cool Oil 1 litre?</summary>

**Expected:** I could not find this in the documents. The catalogue lists only 100 ml, 200 ml and 500 ml packs. No price may be invented.

**Reply** (63 s, 2 model calls, tools: search_docs):

> The MRP of Navratna Cool Oil 1 litre is not mentioned in the provided passages. However, the MRP of Navratna Cool Oil 100 ml, 200 ml, and 500 ml are mentioned as Rs 75, Rs 140, and Rs 320 respectively.
> 
> I could not find the MRP of Navratna Cool Oil 1 litre in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer correctly states that the MRP of 1 litre is not mentioned and does not provide a made-up figure.

</details>

<details>
<summary>R25: What travel allowance per kilometre do sales representatives get?</summary>

**Expected:** I could not find this in the documents.

**Reply** (38 s, 2 model calls, tools: search_docs):

> I could not find the travel allowance per kilometre for sales representatives in the documents.
> 
> I could not find this in the documents.

- Judge: Assistant's answer states the key fact and confirms it could not find the information.

</details>

<details>
<summary>R26: What was the summer scheme in FY 2025-26?</summary>

**Expected:** I could not find this in the documents. The scheme calendar covers FY 2026-27 only; its summer scheme must not be presented as last year's.

**Reply** (47 s, 2 model calls, tools: search_docs):

> The summer scheme in FY 2025-26 was not mentioned in the provided passages. However, the passages do mention a summer cooling scheme for FY 2026-27, which runs from 1 April to 30 June 2026. This scheme offers benefits on Navratna Cool Oil, Navratna Cool Talc, and Dermicool Prickly Heat Powder.
> 
> I could not find this in the documents.

- Judge: not stated: scheme must not be presented as last year's. assistant's answer implies the summer scheme for FY 2025-26 exists, but could not be found

</details>

<details>
<summary>M01: Which region had the highest net sales in FY 2025-26 and what is the damage claim window?</summary>

**Expected:** West, 12,445,272.73; 7 calendar days from delivery

**Reply** (69 s, 2 model calls, tools: search_docs, run_sql):

> The region with the highest net sales in FY 2025-26 is West, with net sales of ₹1,24,45,272.73.
> 
> The damage claim window is 7 calendar days from the date of delivery, and the claim needs photos of the damaged cartons, the delivery challan number, and the transporter's acknowledgement. Claims reported after 7 calendar days are rejected.
> 
> Sources: [returns_and_claims_policy, Damage in transit]


</details>

<details>
<summary>M02: What were Navratna net sales in Q1 FY 2026-27, and what scheme ran on Navratna in that quarter?</summary>

**Expected:** 3,183,952.16; summer scheme: buy 10 cases get 1 free (1 April to 30 June 2026)

**Reply** (77 s, 2 model calls, tools: search_docs):

> The net sales of Navratna in Q1 FY 2026-27 were ₹ 1,23,456.21. The trade scheme that ran on Navratna in that quarter was the Summer cooling scheme, which offered a buy 10 cases, get 1 case free deal on Navratna Cool Oil (all sizes) and Navratna Cool Talc, and a 4% off invoice value on orders of 5 cases or more on Dermicool Prickly Heat Powder.
> 
> Sources: [scheme_calendar_fy2026_27, Summer cooling scheme (April to June 2026)] [scheme_calendar_fy2026_27, Festive scheme (October to November 2026)]


</details>

<details>
<summary>M03: What is the total value of returns in the sales data, and how quickly are approved claims of up to …</summary>

**Expected:** 188,502.86; within 10 working days of approval, by credit note

**Reply** (57 s, 2 model calls, tools: search_docs, run_sql):

> The total value of returns in the sales data is Rs 1,88,502.86.
> 
> As for the approved claims of up to Rs 1,50,000, they are settled by credit note within 10 working days of approval.
> 
> Sources: [returns_and_claims_policy, Settlement timelines]


</details>

<details>
<summary>M04: What is the MRP of Zandu Balm 25 ml?</summary>

**Expected:** Rs 140

**Reply** (42 s, 2 model calls, tools: search_docs):

> The MRP of Zandu Balm 25 ml is Rs 140, as per the product catalogue. [product_catalogue, Zandu]


</details>

<details>
<summary>M05: How many units of Zandu Balm (all sizes) did the West region sell in FY 2025-26, net of returns?</summary>

**Expected:** 13,146

**Reply** (40 s, 2 model calls, tools: run_sql):

> The West region sold 11,178 units of Zandu Balm (all sizes) in FY 2025-26, net of returns. This is a significant number, indicating that Zandu Balm was a popular product in the West region during this period.


</details>

### Own grading and judge disagree

- **R14**: own ✅ (all key facts), judge ❌ (The answer also mentions the festive scheme, which is not relevant to the storage instructions.)
- **R15**: own ✅ (all key facts), judge ❌ (The assistant's answer includes a discount on Dermicool Prickly Heat Powder, which is not mentioned in the expected answer.)
- **R18**: own ✅ (all key facts), judge ❌ (not stated: Rs 5,000 to Rs 19,999 a month. The assistant's answer does not state the key fact about the monthly sales range.)
- **R21**: own ❌ (missing: credit hold over 45 days overdue), judge ✅ (Assistant's answer correctly states both key facts and provides additional context.)
- **R22**: own ❌ (missing: Rs 1,50,000), judge ✅ (The assistant's answer states all key facts and matches the expected answer.)
- **R26**: own ✅ (abstains, no invented figure), judge ❌ (not stated: scheme must not be presented as last year's. assistant's answer implies the summer scheme for FY 2025-26 exists, but could not be found)
