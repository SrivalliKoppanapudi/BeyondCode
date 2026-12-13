import type { ComponentProps } from 'react';
import { Slot } from '@radix-ui/react-slot';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';
import { recordUiEvent } from '@/lib/telemetry';
// shadcn/ui Button pattern, kept as owned source and bound to our semantic tokens.
const buttonVariants = cva(
  'inline-flex items-center justify-center gap-2 rounded-lg text-sm font-medium transition-colors disabled:pointer-events-none disabled:opacity-60',
  {
    variants: {
      variant: {
        default: 'bg-primary text-[var(--on-primary)] hover:bg-primary-hover',
        outline: 'border border-control bg-surface hover:bg-muted',
        ghost: 'hover:bg-muted text-secondary',
        destructive: 'bg-red-700 text-white hover:bg-red-800',
      },
      size: {
        default: 'min-h-11 px-4 py-2',
        sm: 'min-h-11 px-3 py-2',
        icon: 'h-11 w-11 shrink-0',
      },
    },
    defaultVariants: { variant: 'default', size: 'default' },
  },
);
export function Button({
  className,
  variant,
  size,
  asChild = false,
  onClick,
  ...props
}: ComponentProps<'button'> &
  VariantProps<typeof buttonVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot : 'button';
  return (
    <Comp
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
      onClick={(event) => {
        const start = performance.now();
        onClick?.(event);
        recordUiEvent({
          operation: 'interaction',
          outcome: 'activated',
          duration: Math.round(performance.now() - start),
        });
      }}
    />
  );
}
