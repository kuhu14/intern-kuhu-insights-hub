import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  /* config options here */
  cacheComponents: true,
  // Addresses people type for a page that lives somewhere else. Without these
  // the login page would send them back to a 404 after logging in.
  async redirects() {
    return [
      { source: "/admin", destination: "/admin/users", permanent: false },
      { source: "/users", destination: "/admin/users", permanent: false },
    ];
  },
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
