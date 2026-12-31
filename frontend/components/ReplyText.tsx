import { Fragment, type ReactNode } from "react";

/**
 * The assistant's reply, which may hold a little Markdown (Week 9): paragraphs,
 * lists, **bold** and small tables of key figures. Only these are understood;
 * anything else is shown as plain text, and nothing is ever run as HTML.
 */

export type ReplyBlock =
  | { kind: "paragraph"; text: string }
  | { kind: "list"; items: string[] }
  | { kind: "table"; header: string[]; rows: string[][] };

const TABLE_LINE = /^\s*\|.*\|\s*$/;
const DIVIDER_LINE = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/;
const LIST_LINE = /^\s*(?:[-*•]|\d+[.)])\s+(.*)$/;
// A figure such as ₹1,24,45,272.73, -0.47% or 13,146: shown right-aligned.
const NUMBER_CELL = /^[₹\-+(]*\s*[\d,]+(\.\d+)?\s*%?\)?$/;

function cells(line: string): string[] {
  return line
    .trim()
    .replace(/^\|/, "")
    .replace(/\|$/, "")
    .split("|")
    .map((cell) => cell.trim());
}

/** Split the reply into paragraphs, lists and tables. */
export function parseReply(text: string): ReplyBlock[] {
  const lines = text.replace(/\r\n/g, "\n").split("\n");
  const blocks: ReplyBlock[] = [];
  let paragraph: string[] = [];

  function endParagraph() {
    if (paragraph.length) {
      blocks.push({ kind: "paragraph", text: paragraph.join("\n") });
      paragraph = [];
    }
  }

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    // A table: a header line, a --- line, then rows. Until the --- line has
    // arrived (while the reply streams), the lines stay plain text.
    if (TABLE_LINE.test(line) && DIVIDER_LINE.test(lines[i + 1] ?? "")) {
      endParagraph();
      const header = cells(line);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && TABLE_LINE.test(lines[i])) {
        rows.push(cells(lines[i]));
        i++;
      }
      i--;
      blocks.push({ kind: "table", header, rows });
      continue;
    }
    const item = LIST_LINE.exec(line);
    if (item) {
      endParagraph();
      const last = blocks.at(-1);
      if (last?.kind === "list") last.items.push(item[1]);
      else blocks.push({ kind: "list", items: [item[1]] });
      continue;
    }
    if (line.trim() === "") {
      endParagraph();
      continue;
    }
    paragraph.push(line);
  }
  endParagraph();
  return blocks;
}

/** Text with **bold** parts; everything else as it is. */
function Inline({ text }: { text: string }) {
  const parts = text.split(/\*\*(.+?)\*\*/g);
  return (
    <>
      {parts.map((part, index) =>
        index % 2 === 1 ? (
          <strong key={index} className="font-semibold">
            {part}
          </strong>
        ) : (
          <Fragment key={index}>{part}</Fragment>
        ),
      )}
    </>
  );
}

function ReplyTable({ header, rows }: { header: string[]; rows: string[][] }) {
  const isNumber = (column: number) =>
    rows.length > 0 && rows.every((row) => NUMBER_CELL.test(row[column] ?? ""));
  return (
    <div className="overflow-x-auto rounded-xl border border-slate-200">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-100">
          <tr>
            {header.map((title, index) => (
              <th
                key={index}
                scope="col"
                className={`px-3 py-2 font-medium ${isNumber(index) ? "text-right" : ""}`}
              >
                <Inline text={title} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="border-t border-slate-200">
              {header.map((_, index) => (
                <td
                  key={index}
                  className={`px-3 py-1.5 ${isNumber(index) ? "text-right tabular-nums" : ""}`}
                >
                  <Inline text={row[index] ?? ""} />
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * The reply: the answer, its explanation and any table of key figures.
 * hideTables: the rows are already shown above (a query's result table), so a
 * table the model wrote as well would show the same figures twice.
 */
export function ReplyText({
  text,
  hideTables = false,
}: {
  text: string;
  hideTables?: boolean;
}) {
  const parsed = parseReply(text).filter(
    (block) => !(hideTables && block.kind === "table"),
  );
  const blocks: ReactNode[] = parsed.map((block, index) => {
    switch (block.kind) {
      case "paragraph":
        return (
          <p key={index} className="wrap-anywhere whitespace-pre-wrap">
            <Inline text={block.text} />
          </p>
        );
      case "list":
        return (
          <ul key={index} className="list-disc space-y-1 pl-5">
            {block.items.map((item, itemIndex) => (
              <li key={itemIndex}>
                <Inline text={item} />
              </li>
            ))}
          </ul>
        );
      case "table":
        return (
          <ReplyTable key={index} header={block.header} rows={block.rows} />
        );
    }
  });
  return (
    <div className="flex w-full flex-col gap-3 leading-relaxed">{blocks}</div>
  );
}
