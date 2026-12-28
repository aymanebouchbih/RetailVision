import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";
import { twMerge } from "tailwind-merge";
import { clsx } from "clsx";

const styles = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-lg transition-colors disabled:opacity-40 disabled:pointer-events-none focus-visible:ring-2",
  {
    variants: {
      variant: {
        default: "bg-indigo-600 text-white hover:bg-indigo-500 px-4 h-10",
        outline: "border px-3 h-10",
        ghost: "hover:bg-indigo-400/10 size-9",
      },
    },
    defaultVariants: { variant: "default" },
  },
);
export function Button({
  asChild,
  variant,
  className,
  ...props
}: React.ComponentProps<"button"> &
  VariantProps<typeof styles> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : "button";
  return (
    <Comp
      className={twMerge(clsx(styles({ variant }), className))}
      {...props}
    />
  );
}
