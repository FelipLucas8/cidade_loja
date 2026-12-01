"use client";
import { forwardRef, type InputHTMLAttributes } from "react";
import { MASKS, type MaskName } from "@/lib/masks";

type Props = Omit<InputHTMLAttributes<HTMLInputElement>, "onChange" | "value"> & {
  mask: MaskName;
  value: string;
  onValue: (v: string) => void;
};

/** Campo com máscara: aceita só o que faz sentido e formata enquanto digita. */
export const MaskedInput = forwardRef<HTMLInputElement, Props>(function MaskedInput({ mask, value, onValue, onBlur, ...rest }, ref) {
  const m = MASKS[mask];
  return (
    <input
      ref={ref}
      {...rest}
      value={value}
      inputMode={m.numeric ? "numeric" : mask === "url" ? "url" : rest.inputMode}
      autoComplete={rest.autoComplete ?? "off"}
      onChange={(e) => onValue(m.format(e.target.value))}
      onKeyDown={(e) => {
        rest.onKeyDown?.(e);
        if (e.ctrlKey || e.metaKey || e.altKey || e.key.length !== 1) return;
        const ok = m.numeric ? /\d/.test(e.key) : m.allow ? m.allow.test(e.key) : true;
        if (!ok) e.preventDefault();
      }}
      onBlur={(e) => {
        if (mask === "url") {
          const v = value.trim();
          if (v && !/^https?:\/\//.test(v) && /\./.test(v)) onValue("https://" + v);
        }
        onBlur?.(e);
      }}
    />
  );
});
