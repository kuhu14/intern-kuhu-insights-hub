"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { hasPermission, useSession } from "@/components/SessionContext";
import { api, type Me, type Permission } from "@/lib/api";

type Card = {
  href: string;
  title: string;
  text: string;
  permission: Permission;
  icon: string; // an SVG path, 24 x 24
};

// Only the cards the user's role allows are shown, like the menu.
const CARDS: readonly Card[] = [
  {
    href: "/dashboard",
    title: "Dashboard",
    text: "Net sales, returns and trends by month, region, SKU and brand.",
    permission: "view_dashboard",
    icon: "M4 19V10m6 9V5m6 14v-7m4 7H3",
  },
  {
    href: "/sales",
    title: "Sales",
    text: "Every invoice line, with filters, sorting and CSV download.",
    permission: "view_sales",
    icon: "M4 6h16M4 12h16M4 18h10",
  },
  {
    href: "/chat",
    title: "Ask your data",
    text: "Ask in plain words. Get a table, a chart, or a cited policy answer.",
    permission: "use_ai_chat",
    icon: "M5 5h14v10H9l-4 4V5z",
  },
  {
    href: "/admin/users",
    title: "Users",
    text: "Approve new sign-ups, and enable or disable accounts.",
    permission: "manage_users",
    icon: "M16 19v-1a4 4 0 00-8 0v1m4-8a3 3 0 100-6 3 3 0 000 6z",
  },
];

function scopeText(me: Me): string {
  const { region_scope, brand_scope } = me.user;
  if (!region_scope && !brand_scope) return "all regions and all brands";
  return [
    region_scope ? `the ${region_scope} region` : "all regions",
    brand_scope ? `the ${brand_scope} brand` : "all brands",
  ].join(" and ");
}

function greeting(hour: number): string {
  if (hour < 12) return "Good morning";
  if (hour < 17) return "Good afternoon";
  return "Good evening";
}

/** The home page: who you are, what you can see, and where to go next. */
export function HomeView() {
  const session = useSession();
  const pendingCount = usePendingCount(session);
  // The session only loads in the browser, so the server-rendered page (no
  // session yet) always says "Welcome" and the local hour never mismatches.
  const hello = session ? greeting(new Date().getHours()) : "Welcome";

  const cards = CARDS.filter((card) => hasPermission(session, card.permission));
  const firstName = session?.user.full_name.split(" ")[0];

  return (
    <div className="flex max-w-5xl flex-col gap-8">
      <section className="rounded-3xl bg-slate-900 p-6 text-white md:p-8">
        <h1 className="text-2xl font-semibold md:text-3xl">
          {hello}
          {firstName ? `, ${firstName}` : ""}
        </h1>
        <p className="mt-2 max-w-prose text-slate-300">
          {session ? (
            <>
              You are signed in as{" "}
              <span className="font-medium text-white capitalize">
                {session.user.role.replaceAll("_", " ")}
              </span>{" "}
              and can see {scopeText(session)}.
            </>
          ) : (
            "Explore secondary sales by region, brand, channel and date."
          )}{" "}
          All data is synthetic.
        </p>
      </section>

      {pendingCount > 0 ? (
        <Link
          href="/admin/users"
          className="flex items-center justify-between gap-4 rounded-2xl border border-amber-300 bg-amber-50 px-5 py-4 hover:bg-amber-100"
        >
          <span>
            <span className="font-semibold">
              {pendingCount} new{" "}
              {pendingCount === 1 ? "account is" : "accounts are"} waiting for
              approval.
            </span>{" "}
            Review {pendingCount === 1 ? "it" : "them"} on the Users page.
          </span>
          <span aria-hidden="true" className="text-xl">
            →
          </span>
        </Link>
      ) : null}

      {session ? (
        <ul className="grid gap-4 sm:grid-cols-2">
          {cards.map((card) => (
            <li key={card.href}>
              <Link
                href={card.href}
                className="group flex h-full gap-4 rounded-2xl border border-slate-200 bg-white p-5 transition hover:border-blue-300 hover:shadow-md"
              >
                <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-blue-700 group-hover:bg-blue-100">
                  <svg
                    aria-hidden="true"
                    viewBox="0 0 24 24"
                    className="size-6 fill-none stroke-current stroke-2 [stroke-linecap:round] [stroke-linejoin:round]"
                  >
                    <path d={card.icon} />
                  </svg>
                </span>
                <span>
                  <span className="block font-semibold group-hover:text-blue-800">
                    {card.title}
                  </span>
                  <span className="mt-1 block text-sm text-slate-600">
                    {card.text}
                  </span>
                </span>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        // Same height as the cards, so the page does not jump when they load.
        <ul aria-hidden="true" className="grid gap-4 sm:grid-cols-2">
          {[0, 1].map((index) => (
            <li
              key={index}
              className="h-24 animate-pulse rounded-2xl border border-slate-200 bg-white"
            />
          ))}
        </ul>
      )}
    </div>
  );
}

/** How many sign-ups wait for approval; 0 for anyone who cannot manage users. */
function usePendingCount(session: Me | null): number {
  const canManage = hasPermission(session, "manage_users");
  const [count, setCount] = useState(0);
  useEffect(() => {
    if (!canManage) return;
    const controller = new AbortController();
    api
      .users(controller.signal)
      .then((users) =>
        setCount(users.filter((user) => user.status === "pending").length),
      )
      .catch(() => {
        // Only a hint: the Users page shows the full list anyway.
      });
    return () => controller.abort();
  }, [canManage]);
  return count;
}
