# Week 5 - Wireframes

Sketches of the three screens, drawn before coding: the app shell, the sales
table, and the loading, error and empty states.
Names and values in table rows are placeholders, not real data.

Legend: `>` current page, `[... v]` dropdown, `[...]` button or input, `[=]` menu button.

## Screen 1: App shell

### 1a. Tablet and desktop (768 px and wider)

```text
+--------------------------------------------------------------------------------+
| Insights Hub                                                                   |
+---------------+----------------------------------------------------------------+
| > Home        |                                                                |
|   Sales       | Page content goes here                                         |
|   Dashboard   |                                                                |
|   Login       |                                                                |
|               |                                                                |
+---------------+----------------------------------------------------------------+
```

### 1b. Phone (375 px), menu closed

```text
+-----------------------------------+
| [=] Insights Hub                  |
+-----------------------------------+
| Page content, full width          |
|                                   |
|                                   |
+-----------------------------------+
```

### 1c. Phone (375 px), menu open

```text
+-----------------------------------+
| [x] Insights Hub                  |
+-----------------------------------+
| > Home                            |
|   Sales                           |
|   Dashboard                       |
|   Login                           |
+-----------------------------------+
| Page content is pushed down       |
+-----------------------------------+
```

- The header and sidebar are the same on every page.
- Dashboard and Login are placeholder pages for now.
- The current page is highlighted in the sidebar.
- Below 768 px the sidebar is hidden behind the menu button.

## Screen 2: Sales table

### 2a. Desktop (1280 px)

```text
+--------------------------------------------------------------------------------+
| Insights Hub                                                                   |
+---------------+----------------------------------------------------------------+
|   Home        | Sales                                                          |
| > Sales       |                                                                |
|   Dashboard   | [Region: All v] [Brand: All v] [Channel: All v]                |
|   Login       | [From: date] [To: date] [Returns: All v] [Clear filters]       |
|               |                                                                |
|               | 5,418 rows                                                     |
|               |                                                                |
|               | Date       Distrib. SKU      Brand   Channel   Qty    Net (₹)  |
|               | -------------------------------------------------------------  |
|               | YYYY-MM-DD Name A   Name A   Brand A Chemist    12   1,234.50  |
|               | YYYY-MM-DD Name B   Name B   Brand B General    -3    -310.00  |
|               | ... 50 rows per page ...                                       |
|               |                                                                |
|               | [< Previous]        Page 1 of 109        [Next >]              |
+---------------+----------------------------------------------------------------+
```

### 2b. Phone (375 px)

```text
+-----------------------------------+
| [=] Insights Hub                  |
+-----------------------------------+
| Sales                             |
|                                   |
| Region   [All            v]       |
| Brand    [All            v]       |
| Channel  [All            v]       |
| From     [date            ]       |
| To       [date            ]       |
| Returns  [All            v]       |
| [Clear filters]                   |
|                                   |
| 5,418 rows                        |
| Date       | Distributor | SKU -> |
| YYYY-MM-DD | Name A      | Nam -> |
| YYYY-MM-DD | Name B      | Nam -> |
| (only the table scrolls sideways) |
|                                   |
| [< Previous]  1 of 109  [Next >]  |
+-----------------------------------+
```

At 768 px the sidebar is visible and the filters wrap onto more lines. At every
width the table may scroll inside its own box, but the page never scrolls sideways.

### Filters and the URL

Every filter and the page number live in the URL, so reloading or sharing the
link restores the same view. The names match the API's query parameters.

| Control    | Options                                   | URL parameter |
| ---------- | ----------------------------------------- | ------------- |
| Region     | All, East, North, South, West             | `region`      |
| Brand      | All, plus the 8 brands from `GET /brands` | `brand`       |
| Channel    | All, Chemist, General Trade, Modern Trade | `channel`     |
| From       | Date input, debounced                     | `date_from`   |
| To         | Date input, debounced                     | `date_to`     |
| Returns    | All, Yes (`true`), No (`false`)           | `is_return`   |
| Pagination | Previous, Next                            | `page`        |

Example: `/sales?region=West&is_return=false&page=2`

- "All" removes that parameter from the URL.
- Changing any filter goes back to page 1.
- Clear filters removes every parameter.
- Previous is disabled on the first page, and Next on the last page.

### Table columns

| Column      | API field          | Display                             |
| ----------- | ------------------ | ----------------------------------- |
| Date        | `invoice_date`     | Left aligned                        |
| Distributor | `distributor_name` | Left aligned                        |
| SKU         | `sku_name`         | Left aligned                        |
| Brand       | `brand`            | Left aligned                        |
| Channel     | `channel`          | Left aligned                        |
| Quantity    | `qty`              | Right aligned, negative for returns |
| Net value   | `net_value`        | Right aligned, rupees, `formatInr`  |

## Screen 3: Loading, error and empty states

The filters stay visible in all three states. Only the table area changes.

### 3a. Loading

```text
+--------------------------------------------------------------------------------+
| Insights Hub                                                                   |
+---------------+----------------------------------------------------------------+
|   Home        | Sales                                                          |
| > Sales       |                                                                |
|   Dashboard   | [Region: All v] [Brand: All v] [Channel: All v]                |
|   Login       | [From: date] [To: date] [Returns: All v] [Clear filters]       |
|               |                                                                |
|               | Loading sales...                                               |
|               |                                                                |
|               | Date       Distrib. SKU      Brand   Channel   Qty    Net (₹)  |
|               | -------------------------------------------------------------  |
|               | ########   ######   ######   #####   ######    ###   ########  |
|               | ########   ######   ######   #####   ######    ###   ########  |
|               | ########   ######   ######   #####   ######    ###   ########  |
|               | ... skeleton rows ...                                          |
+---------------+----------------------------------------------------------------+
```

### 3b. Error

```text
+--------------------------------------------------------------------------------+
| Insights Hub                                                                   |
+---------------+----------------------------------------------------------------+
|   Home        | Sales                                                          |
| > Sales       |                                                                |
|   Dashboard   | [Region: All v] [Brand: All v] [Channel: All v]                |
|   Login       | [From: date] [To: date] [Returns: All v] [Clear filters]       |
|               |                                                                |
|               | We could not load the sales data.                              |
|               | Check that the API is running, then try again.                 |
|               |                                                                |
|               | [Retry]                                                        |
|               |                                                                |
+---------------+----------------------------------------------------------------+
```

Retry sends the same request again with the same filters.

### 3c. Empty

```text
+--------------------------------------------------------------------------------+
| Insights Hub                                                                   |
+---------------+----------------------------------------------------------------+
|   Home        | Sales                                                          |
| > Sales       |                                                                |
|   Dashboard   | [Region: All v] [Brand: All v] [Channel: All v]                |
|   Login       | [From: date] [To: date] [Returns: All v] [Clear filters]       |
|               |                                                                |
|               | 0 rows                                                         |
|               |                                                                |
|               | No sales match these filters                                   |
|               |                                                                |
|               | [Clear filters]                                                |
|               |                                                                |
+---------------+----------------------------------------------------------------+
```

Clear filters resets the URL to `/sales` and shows all 5,418 rows.

| Situation                                  | State   |
| ------------------------------------------ | ------- |
| Request in progress                        | Loading |
| API not reachable, or it returns an error  | Error   |
| Request worked, but `total` is 0           | Empty   |
| Request worked, and `total` is more than 0 | Table   |

## Accessibility

- Every input has a visible label.
- Every control works with the keyboard and shows a visible focus outline.
- Column headers are `<th scope="col">`.
- Loading and error messages are announced to screen readers.
