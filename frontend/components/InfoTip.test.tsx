import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { InfoTip } from "./InfoTip";

function renderTip() {
  render(
    <div>
      <InfoTip label="How is Net sales calculated?" boxClassName="top-full">
        Sales minus returns.
      </InfoTip>
      <button type="button">Somewhere else</button>
    </div>,
  );
  return screen.getByRole("button", { name: "How is Net sales calculated?" });
}

const box = () => screen.queryByRole("tooltip");

describe("InfoTip", () => {
  it("is closed at first, but screen readers still get the explanation", () => {
    const button = renderTip();
    expect(box()).not.toBeInTheDocument();
    expect(button).toHaveAccessibleDescription("Sales minus returns.");
    expect(button).toHaveAttribute("aria-expanded", "false");
  });

  it("opens on hover and closes when the mouse leaves", async () => {
    const button = renderTip();
    await userEvent.hover(button);
    expect(box()).toHaveTextContent("Sales minus returns.");
    expect(button).toHaveAttribute("aria-expanded", "true");
    await userEvent.unhover(button);
    expect(box()).not.toBeInTheDocument();
  });

  it("opens on keyboard focus and closes with Escape", async () => {
    renderTip();
    await userEvent.tab();
    expect(box()).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(box()).not.toBeInTheDocument();
  });

  it("stays open after a tap, until a second tap or a tap elsewhere", async () => {
    const button = renderTip();
    fireEvent.click(button);
    expect(box()).toBeInTheDocument();
    fireEvent.click(button);
    expect(box()).not.toBeInTheDocument();

    fireEvent.click(button);
    fireEvent.pointerDown(
      screen.getByRole("button", { name: "Somewhere else" }),
    );
    expect(box()).not.toBeInTheDocument();
  });
});
