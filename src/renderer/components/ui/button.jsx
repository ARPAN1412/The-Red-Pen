import { cva } from 'class-variance-authority'
import { cn } from '@lib/utils'

const buttonVariants = cva(
  'inline-flex items-center justify-center rounded-full text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slateblue disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variant: {
        default: 'bg-ink px-5 py-3 text-paper hover:bg-slateblue',
        secondary: 'border border-slate-200 bg-white/80 px-5 py-3 text-ink hover:border-slateblue hover:text-slateblue',
        ghost: 'px-4 py-2 text-ink/70 hover:bg-mist hover:text-ink'
      }
    },
    defaultVariants: {
      variant: 'default'
    }
  }
)

export function Button({ className, variant, ...props }) {
  return <button className={cn(buttonVariants({ variant }), className)} {...props} />
}
