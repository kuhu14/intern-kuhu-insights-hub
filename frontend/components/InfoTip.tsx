import { useEffect, useId, useRef, useState, type ReactNode } from "react";

type InfoTipProps = {
  /** What the button says to screen readers, e.g. "How is Net sales calculated?" */
  label: string;
  /** The explanation. */
  children: ReactNode;
  /**
   * Where the box goes. It is placed against the nearest parent with
   * `relative`, so it can be wider than the small "i" button.
   */
  boxClassName: string;
};

/**
 * A small "i" button that explains where a number comes from. The box opens
 * on hover, on keyboard focus and on tap (for touch screens), and Esc or a
 * tap elsewhere closes it. Screen readers read the explanation as the
 * button's description, whether the box is open or not.
 */
export function InfoTip({ label, children, boxClassName }: InfoTipProps) {
  const boxId = useId();
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [pinned, setPinned] = useState(false);
  const wrapperRef = useRef<HTMLSpanElement>(null);
  const open = hovered || focused || pinned;

  function close() {
    setHovered(false);
    setFocused(false);
    setPinned(false);
  }

  useEffect(() => {
    if (!open) return;
    const closeAll = () => {
      setHovered(false);
      setFocused(false);
      setPinned(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") closeAll();
    };
    const onPointer = (event: PointerEvent) => {
      if (!wrapperRef.current?.contains(event.target as Node)) closeAll();
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("pointerdown", onPointer);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("pointerdown", onPointer);
    };
  }, [open]);

  return (
    <span
      ref={wrapperRef}
      className="inline-flex"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <button
        type="button"
        aria-label={label}
        aria-describedby={boxId}
        aria-expanded={open}
        className="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-slate-600 hover:bg-slate-100 hover:text-slate-900 focus-visible:outline-2 focus-visible:outline-offset-1 focus-visible:outline-blue-700"
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        // A second click or tap closes it, even while the button has focus.
        onClick={() => (pinned ? close() : setPinned(true))}
      >
        <svg
          aria-hidden="true"
          viewBox="0 0 20 20"
          className="h-4 w-4"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
        >
          <circle cx="10" cy="10" r="8.2" />
          <path d="M10 9v5" strokeLinecap="round" />
          <circle cx="10" cy="6.2" r="0.6" fill="currentColor" />
        </svg>
      </button>
      <span
        id={boxId}
        role="tooltip"
        hidden={!open}
        className={`absolute z-20 rounded bg-slate-900 px-3 py-2 text-left text-sm leading-snug font-normal text-white shadow-lg ${boxClassName}`}
      >
        {children}
      </span>
    </span>
  );
}
