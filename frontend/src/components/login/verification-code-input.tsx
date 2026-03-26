"use client";

import { useCallback, useEffect, useRef, useState, type ChangeEvent, type ClipboardEvent, type KeyboardEvent } from "react";

import { cn } from "@/lib/utils";

type VerificationCodeInputProps = {
  length?: number;
  onComplete: (code: string) => void;
  disabled?: boolean;
  error?: string | null;
};

export function VerificationCodeInput({
  length = 5,
  onComplete,
  disabled = false,
  error = null,
}: VerificationCodeInputProps) {
  const [values, setValues] = useState<string[]>(Array(length).fill(""));
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);
  const [shake, setShake] = useState(false);

  useEffect(() => {
    if (error) {
      setShake(true);
      const timer = setTimeout(() => setShake(false), 600);
      return () => clearTimeout(timer);
    }
  }, [error]);

  useEffect(() => {
    inputRefs.current[0]?.focus();
  }, []);

  const handleChange = useCallback(
    (index: number, e: ChangeEvent<HTMLInputElement>) => {
      const val = e.target.value.replace(/\D/g, "").slice(-1);
      const next = [...values];
      next[index] = val;
      setValues(next);
      if (val && index < length - 1) {
        inputRefs.current[index + 1]?.focus();
      }
      if (next.every((v) => v !== "")) {
        onComplete(next.join(""));
      }
    },
    [values, length, onComplete],
  );

  const handleKeyDown = useCallback(
    (index: number, e: KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Backspace" && !values[index] && index > 0) {
        inputRefs.current[index - 1]?.focus();
      }
    },
    [values],
  );

  const handlePaste = useCallback(
    (e: ClipboardEvent<HTMLInputElement>) => {
      e.preventDefault();
      const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, length);
      if (pasted.length === length) {
        const next = pasted.split("");
        setValues(next);
        inputRefs.current[length - 1]?.focus();
        onComplete(next.join(""));
      }
    },
    [length, onComplete],
  );

  function reset() {
    setValues(Array(length).fill(""));
    inputRefs.current[0]?.focus();
  }

  // Expose reset for parent components
  useEffect(() => {
    if (error) {
      reset();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [error]);

  return (
    <div>
      <div className={cn("flex justify-center gap-3", shake && "animate-shake")}>
        {values.map((val, i) => (
          <input
            key={i}
            ref={(el) => {
              inputRefs.current[i] = el;
            }}
            type="text"
            inputMode="numeric"
            pattern="[0-9]"
            maxLength={1}
            value={val}
            onChange={(e) => handleChange(i, e)}
            onKeyDown={(e) => handleKeyDown(i, e)}
            onPaste={i === 0 ? handlePaste : undefined}
            disabled={disabled}
            className={cn(
              "h-14 w-12 rounded-xl border bg-white/[0.04] text-center text-[20px] font-semibold text-white outline-none transition-all duration-300",
              error
                ? "border-loss/40"
                : "border-white/[0.06] focus:border-signal-green/40 focus:shadow-[0_0_0_3px_rgba(28,124,84,0.1)]",
              disabled && "cursor-not-allowed opacity-50",
            )}
          />
        ))}
      </div>
      {error && <p className="mt-3 text-center text-[13px] text-loss/90">{error}</p>}
    </div>
  );
}
