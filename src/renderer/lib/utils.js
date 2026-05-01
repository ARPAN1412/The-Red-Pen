import { clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs) {
  return twMerge(clsx(inputs))
}

export function formatCriterionLabel(value) {
  return value.charAt(0).toUpperCase() + value.slice(1)
}

export function formatTimestamp(value) {
  try {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: 'medium',
      timeStyle: 'short'
    }).format(new Date(value))
  } catch {
    return value
  }
}

export function scoreTone(score) {
  if (score >= 8) {
    return 'text-pine'
  }

  if (score >= 6) {
    return 'text-gold'
  }

  return 'text-ember'
}
