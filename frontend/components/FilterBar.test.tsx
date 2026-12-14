import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { SessionContext } from "@/components/SessionContext";
import type { Me } from "@/lib/api";
import type { SalesFilters } from "@/lib/salesFilters";
import { FilterBar } from "./FilterBar";

const ALL_REGIONS = ["East", "North", "South", "West"];
const ALL_BRANDS = ["Kesh King", "Navratna", "Zandu"];

function user(region_scope: string | null, brand_scope: string | null): Me {
  return {
    user: {
      user_id: 1,
      username: "test",
      full_name: "Test User",
      email: "test@example.com",
      role: "regional_manager",
      region_scope,
      brand_scope,
      status: "active",
    },
    permissions: ["view_sales"],
  };
}

function renderFor(
  session: Me,
  lists: { regions: string[]; brands: string[] },
  filters: SalesFilters = {},
) {
  render(
    <SessionContext value={session}>
      <FilterBar
        filters={filters}
        regions={lists.regions}
        brands={lists.brands}
        onChange={() => {}}
        onClear={() => {}}
      />
    </SessionContext>,
  );
}

function options(label: string) {
  return within(screen.getByLabelText(label))
    .getAllByRole("option")
    .map((option) => option.textContent);
}

describe("FilterBar", () => {
  it("offers every region and brand to a user who sees everything", () => {
    renderFor(user(null, null), { regions: ALL_REGIONS, brands: ALL_BRANDS });
    expect(options("Region")).toEqual(["All", ...ALL_REGIONS]);
    expect(options("Brand")).toEqual(["All", ...ALL_BRANDS]);
  });

  it("offers a regional manager only their own region", () => {
    // Even if a list were to include more, only the user's region is shown.
    renderFor(user("North", null), {
      regions: ALL_REGIONS,
      brands: ALL_BRANDS,
    });
    expect(options("Region")).toEqual(["North"]);
    expect(screen.getByLabelText("Region")).toHaveValue("North");
    expect(options("Brand")).toEqual(["All", ...ALL_BRANDS]);
  });

  it("offers a brand manager only their own brand", () => {
    renderFor(user(null, "Navratna"), {
      regions: ALL_REGIONS,
      brands: ["Navratna"],
    });
    expect(options("Brand")).toEqual(["Navratna"]);
    expect(screen.getByLabelText("Brand")).toHaveValue("Navratna");
    expect(options("Region")).toEqual(["All", ...ALL_REGIONS]);
  });

  it("shows no All before the session loads if the API gave one region", () => {
    render(
      <FilterBar
        filters={{}}
        regions={["North"]}
        brands={ALL_BRANDS}
        onChange={() => {}}
        onClear={() => {}}
      />,
    );
    expect(options("Region")).toEqual(["North"]);
    expect(options("Brand")).toEqual(["All", ...ALL_BRANDS]);
  });

  it("never shows another region, even one named in the URL", () => {
    renderFor(
      user("East", "Navratna"),
      { regions: ["East"], brands: ["Navratna"] },
      { region: "West", brand: "Zandu" },
    );
    expect(options("Region")).toEqual(["East"]);
    expect(options("Brand")).toEqual(["Navratna"]);
  });
});
