import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'

type Niveau = 'ok' | 'alerte' | 'panne' | 'inconnu'

const STYLE: Record<Niveau, string> = {
  ok: 'border-l-[var(--etat-ok)]',
  alerte: 'border-l-[var(--etat-alerte)]',
  panne: 'border-l-[var(--etat-panne)]',
  inconnu: 'border-l-zinc-300',
}

/**
 * Une mesure, sa jauge et son seuil.
 * La jauge va de `min` à `max` ; le trait vertical marque le seuil de panne.
 */
export function CarteMesure({
  titre,
  icone: Icone,
  valeur,
  unite,
  decimales = 1,
  min,
  max,
  seuil,
  sens,
  niveau,
  detail,
}: {
  titre: string
  icone: React.ElementType
  valeur: number | null | undefined
  unite: string
  decimales?: number
  min: number
  max: number
  seuil?: number
  sens?: 'max' | 'min'
  niveau: Niveau
  detail?: string
}) {
  const pos = (v: number) => Math.max(0, Math.min(100, ((v - min) / (max - min)) * 100))
  return (
    <Card className={cn('gap-3 border-l-4', STYLE[niveau])}>
      <CardHeader className='flex flex-row items-center justify-between'>
        <CardTitle className='text-muted-foreground text-sm font-medium'>{titre}</CardTitle>
        <Icone className='text-muted-foreground size-5' />
      </CardHeader>
      <CardContent className='space-y-3'>
        <div className='text-3xl font-bold tabular-nums'>
          {valeur == null ? '—' : valeur.toFixed(decimales)}
          <span className='text-muted-foreground ml-1 text-base font-normal'>{unite}</span>
        </div>
        <div className='bg-muted relative h-2 rounded-full'>
          {valeur != null && (
            <div
              className='absolute inset-y-0 left-0 rounded-full transition-[width] duration-500'
              style={{
                width: `${pos(valeur)}%`,
                backgroundColor:
                  niveau === 'inconnu' ? '#a1a1aa' : `var(--etat-${niveau === 'ok' ? 'ok' : niveau})`,
              }}
            />
          )}
          {seuil != null && (
            <div
              className='bg-foreground absolute -inset-y-1 w-0.5'
              style={{ left: `${pos(seuil)}%` }}
              title={`Seuil : ${sens === 'min' ? '≥' : '≤'} ${seuil} ${unite}`}
            />
          )}
        </div>
        <p className='text-muted-foreground text-xs'>{detail}</p>
      </CardContent>
    </Card>
  )
}
