"use client";

/**
 * ProtectedText component - displays text with copy deterrence.
 *
 * This is a deterrent, NOT a security boundary. The backend enforces
 * question confidentiality by never sending future questions to the frontend.
 *
 * Protections:
 * - Disables text selection (user-select: none)
 * - Disables copy/cut keyboard shortcuts
 * - Disables right-click context menu
 * - Does not expose text in easily-accessible DOM attributes
 */

import { useEffect, useRef } from "react";

interface ProtectedTextProps {
  text: string;
  className?: string;
}

export function ProtectedText({ text, className = "" }: ProtectedTextProps) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;

    const preventCopy = (e: Event) => {
      e.preventDefault();
    };

    const preventKeyboard = (e: KeyboardEvent) => {
      // Block Ctrl+C, Ctrl+A, Ctrl+X
      if ((e.ctrlKey || e.metaKey) && ["c", "a", "x"].includes(e.key.toLowerCase())) {
        e.preventDefault();
      }
    };

    el.addEventListener("copy", preventCopy);
    el.addEventListener("cut", preventCopy);
    el.addEventListener("contextmenu", preventCopy);
    el.addEventListener("keydown", preventKeyboard);

    return () => {
      el.removeEventListener("copy", preventCopy);
      el.removeEventListener("cut", preventCopy);
      el.removeEventListener("contextmenu", preventCopy);
      el.removeEventListener("keydown", preventKeyboard);
    };
  }, []);

  return (
    <div
      ref={ref}
      className={`select-none ${className}`}
      style={{
        userSelect: "none",
        WebkitUserSelect: "none",
        MozUserSelect: "none",
        msUserSelect: "none",
      }}
      tabIndex={0}
      aria-label="Interview question"
    >
      {text}
    </div>
  );
}
