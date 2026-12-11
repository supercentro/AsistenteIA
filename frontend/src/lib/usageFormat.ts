import { strings } from './strings.es'

/** Whole numbers as written in Spanish. */
export function formatCount(value: number): string {
  return value.toLocaleString('es-ES')
}

/** An estimate in US dollars with four decimals, as the command prints it. */
export function formatUsd(value: number): string {
  return `USD ${value.toFixed(4).replace('.', ',')}`
}

export function formatMs(value: number): string {
  return `${formatCount(value)} ms`
}

/** A figure that is not known is said so, never written as zero. */
export function orUnknown(value: number | null, format: (value: number) => string): string {
  return value === null ? strings.usage.unknown : format(value)
}
