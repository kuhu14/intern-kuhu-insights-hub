import type { Metadata } from "next";
import { Geist } from "next/font/google";
import { AppShell } from "@/components/AppShell";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "Insights Hub", template: "%s | Insights Hub" },
  description: "Sales analytics over synthetic distributor data",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // Browser extensions (Liner, Grammarly...) add attributes to <html> and
    // <body> before React starts, which React would report as an error. This
    // ignores attribute differences on these two tags only, not inside them.
    <html
      lang="en"
      className={`${geistSans.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <body className="flex min-h-full flex-col" suppressHydrationWarning>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
