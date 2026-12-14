import type { Me } from "@/lib/api";

export type ChatSuggestion = { topic: string; question: string };

type Scope = Pick<Me["user"], "region_scope" | "brand_scope">;

/**
 * Questions to start a chat with. A user limited to one region or brand only
 * gets questions about that region or brand, so every suggestion has an answer.
 */
export function chatSuggestions({
  region_scope: region,
  brand_scope: brand,
}: Scope): ChatSuggestion[] {
  if (region && brand) {
    const own = `for ${brand} in the ${region} region`;
    return [
      { topic: "Your total", question: `What are the total sales ${own}?` },
      {
        topic: "One month",
        question: `What were the total sales ${own} in August 2026?`,
      },
    ];
  }
  if (region) {
    const own = `in the ${region} region`;
    return [
      { topic: "Your region", question: `What are the total sales ${own}?` },
      {
        topic: "One brand",
        question: `What are the total sales for Navratna ${own}?`,
      },
      {
        topic: "One month",
        question: `What were the total sales ${own} in August 2026?`,
      },
    ];
  }
  if (brand) {
    const own = `for ${brand}`;
    return [
      { topic: "Your brand", question: `What are the total sales ${own}?` },
      {
        topic: "One region",
        question: `What are the total sales ${own} in the West region?`,
      },
      {
        topic: "One month",
        question: `What were the total sales ${own} in August 2026?`,
      },
    ];
  }
  return [
    {
      topic: "One region",
      question: "What are the total sales in the West region?",
    },
    { topic: "One brand", question: "What are the total sales for Navratna?" },
    {
      topic: "One month",
      question: "What were the total sales in August 2026?",
    },
  ];
}
