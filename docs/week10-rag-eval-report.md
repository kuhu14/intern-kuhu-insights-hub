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
