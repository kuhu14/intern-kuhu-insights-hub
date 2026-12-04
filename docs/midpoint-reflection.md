# Mid-point reflection (Weeks 1–6)

Six weeks in, the project goes from a raw sales spreadsheet to a cleaned dataset,
a tested API backed by Postgres, a sales page and a dashboard. This note looks
back at what I learned, what was hard, and what I would do differently.

## 3 things I learned

1. **Messy data needs rules you can count.** The raw file had 5,564 rows,
   duplicate invoices, a test distributor, 24 spellings of 4 regions and dates in
   four formats (Excel numbers, `dd/mm/yyyy`, `yyyy-mm-dd`, `dd-Mon-yy`). Writing
   one rule at a time and recording how many rows each rule touched
   ([`week02-data-quality.md`](week02-data-quality.md)) left 5,418 trusted rows.
   Because every step was counted, the same total (₹6,09,84,552.24) could be
   checked from the CSV, through the API and Postgres, to the dashboard tile.

2. **Clear layers and a typed contract make changes safe.** The API is split into
   routers, a service and a repository. In Week 4 I swapped the CSV for Postgres
   by adding a second repository, and the same tests passed against both. The
   frontend types are generated from `docs/openapi.json`, so when the API changed
   in Week 6 (`/kpis`, `limit`, `order`), TypeScript showed me exactly what to
   update instead of the bug showing up in the browser.

3. **A screen should answer a question, and its quality can be measured.** Each
   chart title is the question it answers, filters live in the URL so a view can
   be shared, and every chart has a table view for screen-reader users. Measuring
   things changed my mind more than once: Lighthouse and axe for accessibility,
   the network tab for the 5-call limit, and layout-shift (CLS) for "no jump".

## 3 things that were hard

1. **Dates and judgement calls in the data.** Excel serial numbers mixed with
   text dates, and deciding that `/` dates are day-first, took the most care.
   Credit notes were another decision: they look like bad rows (negative
   quantity and value) but are real returns, so I kept them and added
   `is_return`.

2. **Tools and versions, especially on Windows.** Smart App Control blocked the
   `.exe` launchers that pre-commit creates, so the hooks run through
   `python -m`. Vitest needed a newer `@types/node`, which first failed as an npm
   ERESOLVE error. Next.js 16 has new rules too: with Cache Components,
   `useSearchParams` must sit inside `<Suspense>`, or the build fails.

3. **Getting loading states right, not just showing data.** Data that arrives
   over time needs several things at once: cancelling old requests so a slow
   answer never replaces a newer one, waiting before sending a typed date,
   separate loading, empty and error states, and a layout that does not move.
   The 5-call limit also meant loading the brand list on the server. One
   layout jump was only a few pixels (the "View as table" button appearing),
   and I only found it by measuring CLS rather than by looking.

## 1 thing I would redo

**Collect the evidence while doing the work, not at the end.** In Week 5 the PR
went out with placeholders where the screenshots and Lighthouse score should
have been, and my mentor noticed before I did. I would now save screenshots,
scores and network captures into `docs/screenshots/weekN/` in the same commit
as the feature, and read the opened PR the way a reviewer would before asking
for a review.
