"use client";

import { useState, useEffect, useRef } from "react";

interface ProgressiveTextProps {
  /** The full text to progressively reveal */
  text: string;
  /** Whether the text should be revealing (true) or shown fully (false = show all instantly) */
  isRevealing: boolean;
  /** Speed in milliseconds per word */
  speed?: number;
  /** Callback when all text has been revealed */
  onComplete?: () => void;
  /** CSS class for the container */
  className?: string;
}

/**
 * Reveals text word-by-word, simulating live captioning as the AI speaks.
 * When isRevealing becomes true with new text, it starts the animation.
 * When the AI stops speaking, remaining text is revealed instantly.
 */
export function ProgressiveText({
  text,
  isRevealing,
  speed = 120,
  onComplete,
  className = "",
}: ProgressiveTextProps) {
  const [visibleWordCount, setVisibleWordCount] = useState(0);
  const words = text.split(/\s+/).filter(Boolean);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);
  const prevTextRef = useRef("");

  // Reset when text changes
  useEffect(() => {
    if (text !== prevTextRef.current) {
      prevTextRef.current = text;
      setVisibleWordCount(0);
    }
  }, [text]);

  // Animate word reveal
  useEffect(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }

    if (isRevealing && visibleWordCount < words.length) {
      intervalRef.current = setInterval(() => {
        setVisibleWordCount((prev) => {
          const next = prev + 1;
          if (next >= words.length) {
            if (intervalRef.current) clearInterval(intervalRef.current);
            onComplete?.();
            return words.length;
          }
          return next;
        });
      }, speed);
    } else if (!isRevealing && visibleWordCount < words.length) {
      // Show all remaining text instantly when AI stops speaking
      setVisibleWordCount(words.length);
      onComplete?.();
    }

    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [isRevealing, words.length, speed, visibleWordCount, onComplete]);

  if (!text) return null;

  const visibleText = words.slice(0, visibleWordCount).join(" ");
  const hiddenText = words.slice(visibleWordCount).join(" ");

  return (
    <div className={className}>
      <p className="text-lg leading-relaxed text-center">
        <span className="text-white/90">{visibleText}</span>
        {isRevealing && visibleWordCount < words.length && (
          <span className="inline-block w-0.5 h-5 bg-blue-400 ml-0.5 animate-pulse align-middle" />
        )}
        {/* Hidden text for layout stability (invisible) */}
        <span className="invisible">{hiddenText ? ` ${hiddenText}` : ""}</span>
      </p>
    </div>
  );
}
