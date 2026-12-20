# Schema notes for the "Ask your data" assistant

What the sales data means, in plain words, so a language model can write correct SQL.

- **Part 1** is sent to the model. Only the text between the `llm:start` and `llm:end`
  markers is used, so keep it short: every extra line makes the first answer slower.
- **Part 2** is for people: the real tables behind the view.

Never put totals or answers from the evaluation questions in Part 1. The model could copy
them instead of running a query.

## Part 1: what the model sees

<!-- llm:start -->

Database: PostgreSQL. Synthetic sales data for Emami products. You can read one view only: `v_sales_scoped`. It has everything already joined, so never use JOIN to another table.

One row is one invoice line: one product sold to, or returned by, one distributor on one day. The view already contains only the rows this user may see.

### Columns of v_sales_scoped

| Column           | Type    | Meaning                                                              | Example            |
| ---------------- | ------- | -------------------------------------------------------------------- | ------------------ |
| sale_id          | bigint  | Row number, no business meaning                                      | 1                  |
| invoice_no       | text    | Invoice number, different on every row. INV = sale, CN = credit note | INV-20260626-04566 |
| invoice_date     | date    | Day of the invoice                                                   | 2026-06-26         |
| region           | text    | Sales region                                                         | West               |
| state            | text    | State of the distributor                                             | Gujarat            |
| city             | text    | City of the distributor                                              | Surat              |
| dist_code        | text    | Distributor code, D001 to D024                                       | D022               |
| distributor_name | text    | Distributor (the business that buys from us)                         | Surat Distributors |
| sku_code         | text    | Product code, EM-1001 to EM-1023                                     | EM-1013            |
| sku_name         | text    | Full product name with pack size                                     | Zandu Balm 25 ml   |
| brand            | text    | Brand                                                                | Zandu              |
| category         | text    | Product category                                                     | Pain Relief        |
| pack_size        | text    | Size on the pack                                                     | 25 ml              |
| channel          | text    | Type of shop supplied                                                | Chemist            |
| qty              | integer | Units. Negative on credit notes                                      | 82                 |
| net_value        | numeric | Value of the line in Indian rupees. Negative on credit notes         | 20584.21           |
| is_return        | boolean | true = credit note (a return), false = normal sale                   | false              |

### Exact values (spelling and capitals matter)

- region and its states: North (Delhi, Punjab, Uttar Pradesh), South (Karnataka, Tamil Nadu, Telangana), East (Bihar, Odisha, West Bengal), West (Gujarat, Maharashtra, Rajasthan)
- brand: BoroPlus, Dermicool, Fair and Handsome, He, Kesh King, Mentho Plus, Navratna, Zandu
- category: Deodorant, Hair Care, Hair Oil, Health Supplement, Men's Grooming, Pain Relief, Skin Care, Talc
- channel: General Trade, Modern Trade, Chemist
- A product without a size means all its sizes: `sku_name LIKE 'Zandu Balm%'`. Zandu Ultra Power Balm is a different product.
- In SQL, write the quote in Men's Grooming twice: `'Men''s Grooming'`.

### Business rules

- **Net sales** (also "sales" or "total sales") = `SUM(net_value)` over all rows. Credit notes are negative, so returns are already taken off. Do not filter on is_return and do not subtract returns again.
- **Gross sales** = `SUM(net_value) FILTER (WHERE NOT is_return)`.
- **Returns value** = `-SUM(net_value) FILTER (WHERE is_return)`, a positive amount.
- **Return percentage** = 100 \* returns value / gross sales. Divide by gross sales, not net sales.
- **Units sold, net of returns** = `SUM(qty)` over all rows.
- **Share in percent** = 100 \* net sales of the part / net sales of the whole, with the same dates.
- **Growth** = net sales of the later period minus net sales of the earlier period, in rupees, unless a percentage is asked for.
- **Average per line** = `AVG(net_value)`. Add `WHERE NOT is_return` when credit notes are excluded.
- **Sales lines** = `COUNT(*)`. **Different products** = `COUNT(DISTINCT sku_code)`.
- **Who had no sales in a period**: group all rows by name and keep the names with `COUNT(*) FILTER (WHERE <dates>) = 0`. No rows in the result means "none", which is a valid answer.

### Dates

- The data runs from 2025-04-01 to 2026-09-28. There is nothing before or after.
- The fiscal year (FY) runs 1 April to 31 March. FY 2025-26 = 2025-04-01 to 2026-03-31. FY 2026-27 starts 2026-04-01 and only has data up to September 2026.
- Quarters of a fiscal year: Q1 = April to June, Q2 = July to September, Q3 = October to December, Q4 = January to March of the next calendar year.
- Half years: H1 = April to September, H2 = October to March. H1 FY 2025-26 = `invoice_date >= '2025-04-01' AND invoice_date < '2025-10-01'`; H1 FY 2026-27 = `invoice_date >= '2026-04-01' AND invoice_date < '2026-10-01'`.
- "Calendar year 2025" means January to December 2025; the data for it starts in April.
- Write a date range with the first day and the day after the last one: FY 2025-26 is `invoice_date >= '2025-04-01' AND invoice_date < '2026-04-01'`.
- Month label: `to_char(invoice_date, 'YYYY-MM')`. Group and sort by it.

### Not in the data

Cost, profit, margin, MRP or price lists, stock, targets, budgets, forecasts, discounts, payments, retailers, shoppers, competitors and employees. The sales data has no figures for these: never write a query for them, never estimate a figure, and never give a figure for a date after the data ends. Policy and product questions about some of them (an MRP, a scheme, credit or payment terms) are answered from the documents with search_docs.

<!-- llm:end -->

## Part 2: the tables behind the view

The model cannot read these tables. `v_sales_scoped` joins the first six and hides the
rows outside the user's region or brand. The diagram is in [erd.md](erd.md).

### sales (5,418 rows): one row per invoice line

| Column         | Type          | Meaning                                         | Example            |
| -------------- | ------------- | ----------------------------------------------- | ------------------ |
| sale_id        | bigint        | Primary key                                     | 1                  |
| invoice_no     | varchar       | Invoice number, unique. INV = sale, CN = return | INV-20260626-04566 |
| invoice_date   | date          | Day of the invoice                              | 2026-06-26         |
| distributor_id | integer       | Who bought it, see `distributors`               | 9                  |
| sku_id         | integer       | Which product, see `skus`                       | 3                  |
| channel        | varchar       | General Trade, Modern Trade or Chemist          | General Trade      |
| quantity       | integer       | Units, negative on returns (`qty` in the view)  | 82                 |
| net_value      | numeric(12,2) | Rupees, negative on returns                     | 20584.21           |
| is_return      | boolean       | true on the 78 credit notes                     | false              |

A database check keeps the sign right: a return has a negative quantity, a sale a
positive one.

### distributors (24 rows): the businesses that buy from us

| Column           | Type    | Meaning                               | Example            |
| ---------------- | ------- | ------------------------------------- | ------------------ |
| distributor_id   | integer | Primary key, the number in the code   | 22                 |
| distributor_code | varchar | Unique code (`dist_code` in the view) | D022               |
| distributor_name | varchar | Business name                         | Surat Distributors |
| state_id         | integer | Its state, see `states`               | 10                 |
| city             | varchar | Its city                              | Surat              |

### states (12 rows) and regions (4 rows): where a distributor is

| Column              | Type    | Meaning                       | Example |
| ------------------- | ------- | ----------------------------- | ------- |
| states.state_id     | integer | Primary key                   | 10      |
| states.state_name   | varchar | State (`state` in the view)   | Gujarat |
| states.region_id    | integer | Its region, see `regions`     | 4       |
| regions.region_id   | integer | Primary key                   | 4       |
| regions.region_name | varchar | Region (`region` in the view) | West    |

### skus (23 rows): the products

| Column    | Type          | Meaning                                                                                           | Example          |
| --------- | ------------- | ------------------------------------------------------------------------------------------------- | ---------------- |
| sku_id    | integer       | Primary key                                                                                       | 13               |
| sku_code  | varchar       | Unique product code                                                                               | EM-1013          |
| sku_name  | varchar       | Product name with pack size                                                                       | Zandu Balm 25 ml |
| brand_id  | integer       | Its brand, see `brands`                                                                           | 4                |
| category  | varchar       | Product category                                                                                  | Pain Relief      |
| pack_size | varchar       | Size on the pack                                                                                  | 25 ml            |
| mrp       | numeric(10,2) | Maximum retail price of one unit. Not in the view, because it is a shelf price, not a sales value | 140.00           |

### brands (8 rows)

| Column     | Type    | Meaning                     | Example |
| ---------- | ------- | --------------------------- | ------- |
| brand_id   | integer | Primary key                 | 4       |
| brand_name | varchar | Brand (`brand` in the view) | Zandu   |

### Tables the assistant must never read

| Table            | Holds                                              |
| ---------------- | -------------------------------------------------- |
| users            | Logins, emails, password hashes, each user's scope |
| role_permissions | What each role may do                              |
| alembic_version  | The database migration number                      |

### The two sales views

- `v_sales_denorm` (Week 4) shows every row to everyone who can read it. The API uses it
  and adds the scope itself.
- `v_sales_scoped` (Week 9, Task 2) has the same columns plus `city`, `category` and
  `pack_size`, and filters by the logged-in user's region and brand. The assistant only
  gets this one.
