import { dateLongue } from './etat'

/**
 * Infobulle des graphiques (Recharts injecte active, payload et label).
 * Affiche la valeur survolée, son unité et l'heure de la mesure.
 */
export function BulleGraphe({
  active,
  payload,
  label,
  titre,
  unite,
  decimales = 1,
  couleur,
}: {
  active?: boolean
  payload?: ReadonlyArray<{ value?: unknown }>
  label?: unknown
  titre: string
  unite: string
  decimales?: number
  couleur?: (v: number) => string
}) {
  const v = payload?.[0]?.value
  if (!active || typeof v !== 'number') return null
  return (
    <div className='bg-background/95 min-w-36 rounded-lg border px-3 py-2 text-xs shadow-lg backdrop-blur'>
      <div className='text-muted-foreground mb-1'>{dateLongue(String(label))}</div>
      <div className='flex items-center justify-between gap-4'>
        <span className='flex items-center gap-1.5'>
          <span className='size-2 rounded-full' style={{ backgroundColor: couleur?.(v) ?? 'var(--primary)' }} />
          {titre}
        </span>
        <span className='font-mono text-sm font-semibold tabular-nums'>
          {v.toFixed(decimales)} {unite}
        </span>
      </div>
    </div>
  )
}
