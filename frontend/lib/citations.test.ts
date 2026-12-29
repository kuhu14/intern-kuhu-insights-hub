import { describe, expect, it } from "vitest";
import {
  addPassages,
  citedPassages,
  documentTitle,
  type DocHit,
} from "./citations";

function hit(
  chunk_id: number,
  document: string,
  heading: string,
  chunk_index = 0,
): DocHit {
  return {
    chunk_id,
    document,
    heading,
    chunk_index,
    text: `text of ${heading} ${chunk_index}`,
    score: 0.6,
  };
}

const DAMAGE = hit(17, "returns_and_claims_policy", "Damage in transit");
const CREDIT = hit(6, "distributor_trade_policy", "Credit terms");
const ORDER = hit(5, "distributor_trade_policy", "Order placement");
const SUMMER = hit(
  30,
  "scheme_calendar_fy2026_27",
  "Summer cooling scheme (April to June 2026)",
);
const HITS = [DAMAGE, CREDIT, ORDER, SUMMER];

describe("citedPassages", () => {
  it("gives one chip per passage cited, in the order first cited", () => {
    const answer =
      "On credit hold [distributor_trade_policy, Credit terms]. Below the " +
      "minimum [distributor_trade_policy, Order placement]. Again " +
      "[distributor_trade_policy, Credit terms].";
    expect(citedPassages(answer, HITS).map((c) => c.heading)).toEqual([
      "Credit terms",
      "Order placement",
    ]);
  });

  it("reads the Sources line the app adds", () => {
    const answer =
      "7 calendar days.\n\nSources: [returns_and_claims_policy, Damage in transit]";
    const [chip] = citedPassages(answer, HITS);
    expect(chip.passages).toEqual([DAMAGE]);
  });

  it("matches headings with brackets, any case, and heading first", () => {
    const answer =
      "[Scheme_calendar_fy2026_27.md, summer cooling scheme (April to June 2026)] " +
      "[Credit terms, distributor_trade_policy]";
    expect(citedPassages(answer, HITS).map((c) => c.heading)).toEqual([
      "Summer cooling scheme (April to June 2026)",
      "Credit terms",
    ]);
  });

  it("gives no chip for a citation of a passage that was not found", () => {
    const answer =
      "[distributor_trade_policy, Late payment] and [1, 2] and plain text";
    expect(citedPassages(answer, HITS)).toEqual([]);
  });

  it("gives no chips for the not-found answer", () => {
    expect(
      citedPassages("I could not find this in the documents.", HITS),
    ).toEqual([]);
  });

  it("keeps every chunk of a long section, in order", () => {
    const second = hit(41, "field_sales_handbook", "Beat plans", 1);
    const first = hit(40, "field_sales_handbook", "Beat plans", 0);
    const [chip] = citedPassages("[field_sales_handbook, Beat plans]", [
      second,
      first,
    ]);
    expect(chip.passages.map((p) => p.chunk_index)).toEqual([0, 1]);
  });
});

describe("helpers", () => {
  it("turns a document name into a title", () => {
    expect(documentTitle("returns_and_claims_policy")).toBe(
      "Returns and claims policy",
    );
  });

  it("adds each passage once", () => {
    expect(addPassages([DAMAGE], [DAMAGE, CREDIT])).toEqual([DAMAGE, CREDIT]);
  });
});

describe("citedPassages labels", () => {
  it("reads [Source: document, heading]", () => {
    const hits: DocHit[] = [
      {
        chunk_id: 6,
        document: "distributor_trade_policy",
        heading: "Credit terms",
        chunk_index: 0,
        text: "45 days.",
        score: 0.6,
      },
    ];
    expect(
      citedPassages("[Source: distributor_trade_policy, Credit terms]", hits),
    ).toHaveLength(1);
  });
});
