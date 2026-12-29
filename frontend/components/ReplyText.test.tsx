import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { parseReply, ReplyText } from "./ReplyText";

const EXPLAINED = `West had the highest net sales in FY 2025-26, at ₹1,24,45,272.73.

West leads clearly, and **East** trails the other regions.

| Region | Net sales |
| --- | ---: |
| West | ₹1,24,45,272.73 |
| East | ₹95,00,000.50 |`;

describe("parseReply", () => {
  it("splits an explained answer into paragraphs and a table", () => {
    expect(parseReply(EXPLAINED)).toEqual([
      {
        kind: "paragraph",
        text: "West had the highest net sales in FY 2025-26, at ₹1,24,45,272.73.",
      },
      {
        kind: "paragraph",
        text: "West leads clearly, and **East** trails the other regions.",
      },
      {
        kind: "table",
        header: ["Region", "Net sales"],
        rows: [
          ["West", "₹1,24,45,272.73"],
          ["East", "₹95,00,000.50"],
        ],
      },
    ]);
  });

  it("keeps a table as text until its --- line has arrived", () => {
    expect(parseReply("Totals:\n| Region | Net sales |")).toEqual([
      { kind: "paragraph", text: "Totals:\n| Region | Net sales |" },
    ]);
  });

  it("reads bullet and numbered lists", () => {
    expect(
      parseReply("Top brands:\n- Zandu\n- Navratna\n1. Kesh King"),
    ).toEqual([
      { kind: "paragraph", text: "Top brands:" },
      { kind: "list", items: ["Zandu", "Navratna", "Kesh King"] },
    ]);
  });

  it("leaves a plain answer as one paragraph", () => {
    expect(parseReply("None. I checked Gujarat.")).toEqual([
      { kind: "paragraph", text: "None. I checked Gujarat." },
    ]);
  });
});

describe("ReplyText", () => {
  it("shows the explanation and a real table, figures on the right", () => {
    render(<ReplyText text={EXPLAINED} />);
    expect(screen.getByText(/West leads clearly/)).toBeInTheDocument();
    expect(screen.getByText("East", { selector: "strong" })).toBeVisible();

    const table = screen.getByRole("table");
    expect(
      within(table).getByRole("columnheader", { name: "Net sales" }),
    ).toHaveClass("text-right");
    expect(
      within(table).getByRole("cell", { name: "₹1,24,45,272.73" }),
    ).toHaveClass("text-right");
    expect(within(table).getByRole("cell", { name: "West" })).not.toHaveClass(
      "text-right",
    );
    expect(within(table).getAllByRole("row")).toHaveLength(3);
    expect(screen.queryByText(/\|/)).not.toBeInTheDocument();
  });

  it("never turns the reply into HTML", () => {
    render(<ReplyText text={'<img src="x" onerror="alert(1)"> **hi**'} />);
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
    expect(screen.getByText(/<img src="x"/)).toBeInTheDocument();
  });
});
