import type { MetadataRoute } from "next";

/**
 * Lets Chrome and Edge install the app ("Install Insights Hub" in the address
 * bar). Installed, it opens in its own window and shows the hub icon on the
 * Windows taskbar instead of the browser's icon.
 */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Emami Insights Hub",
    short_name: "Insights Hub",
    description: "Sales analytics over synthetic distributor data",
    start_url: "/",
    scope: "/",
    display: "standalone",
    background_color: "#f8fafc",
    theme_color: "#1d4ed8",
    icons: [
      { src: "/icons/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icons/icon-512.png", sizes: "512x512", type: "image/png" },
      {
        src: "/icons/icon-maskable-512.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
    ],
  };
}
