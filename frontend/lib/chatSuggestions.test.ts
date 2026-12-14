import { describe, expect, it } from "vitest";
import { chatSuggestions } from "@/lib/chatSuggestions";

function questions(region_scope: "North" | null, brand_scope: string | null) {
  return chatSuggestions({ region_scope, brand_scope }).map((s) => s.question);
}

describe("chatSuggestions", () => {
  it("only suggests a regional manager's own region", () => {
    for (const question of questions("North", null)) {
      expect(question).toContain("North region");
      expect(question).not.toMatch(/East|South|West/);
    }
  });

  it("only suggests a brand manager's own brand", () => {
    for (const question of questions(null, "BoroPlus")) {
      expect(question).toContain("BoroPlus");
      expect(question).not.toContain("Navratna");
    }
  });

  it("keeps to both when a user is limited to a region and a brand", () => {
    for (const question of questions("North", "BoroPlus")) {
      expect(question).toContain("for BoroPlus in the North region");
    }
  });

  it("suggests any region and brand to a user who sees everything", () => {
    expect(questions(null, null)).toEqual([
      "What are the total sales in the West region?",
      "What are the total sales for Navratna?",
      "What were the total sales in August 2026?",
    ]);
  });
});
