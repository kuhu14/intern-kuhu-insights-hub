import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Pagination } from "./Pagination";

function renderPagination(page: number) {
  const onPageChange = vi.fn();
  render(
    <Pagination
      page={page}
      pageSize={50}
      total={5418}
      onPageChange={onPageChange}
    />,
  );
  return {
    onPageChange,
    previous: screen.getByRole("button", { name: "Previous page" }),
    next: screen.getByRole("button", { name: "Next page" }),
  };
}

describe("Pagination", () => {
  it("goes to the next page but not before the first", async () => {
    const { onPageChange, previous, next } = renderPagination(1);

    expect(screen.getByText("Page 1 of 109")).toBeInTheDocument();
    expect(previous).toHaveAttribute("aria-disabled", "true");
    await userEvent.click(previous);
    expect(onPageChange).not.toHaveBeenCalled();
    await userEvent.click(next);
    expect(onPageChange).toHaveBeenCalledExactlyOnceWith(2);
  });

  it("goes to the previous page but not past the last", async () => {
    const { onPageChange, previous, next } = renderPagination(109);

    expect(next).toHaveAttribute("aria-disabled", "true");
    await userEvent.click(next);
    expect(onPageChange).not.toHaveBeenCalled();
    await userEvent.click(previous);
    expect(onPageChange).toHaveBeenCalledExactlyOnceWith(108);
  });
});
