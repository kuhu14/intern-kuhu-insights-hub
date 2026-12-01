import { defineConfig } from "vitest/config";

export default defineConfig({
  // Understand the "@/..." imports from tsconfig.json.
  resolve: { tsconfigPaths: true },
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    env: { NEXT_PUBLIC_API_URL: "http://api.test" },
  },
});
