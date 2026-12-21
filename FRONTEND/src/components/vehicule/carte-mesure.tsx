import { Badge } from '@/components/ui/badge'
import {
  Card,
  CardAction,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { cn } from '@/lib/utils'

type Niveau = 'ok' | 'alerte' | 'panne' | 'inconnu'

const NIVEAUX: Record<Niveau, { libelle: string; couleur: string }> = {
  ok: { libelle: 'Normal', couleur: 'var(--etat-ok)' },
  alerte: { libelle: 'Alerte', couleur: 'var(--etat-alerte)' },
  panne: { libelle: 'Panne', couleur: 'var(--etat-panne)' },
  inconnu: { libelle: 'En attente', couleur: '#a1a1aa' },
}

/**
 * Carte d'une mesure (style « section cards » de shadcn/ui) :
 * nom et état en haut, valeur en grand, jauge et seuil en pied de carte.
 * La jauge va de `min` à `max` ; le trait vertical marque le seuil.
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
  const { libelle, couleur } = NIVEAUX[niveau]

  return (
    <Card className='@container/card from-primary/5 to-card bg-gradient-to-t shadow-xs'>
      <CardHeader>
        <CardDescription className='flex items-center gap-2'>
          <Icone className='size-4' />
          {titre}
        </CardDescription>
        <CardTitle className='text-3xl font-semibold tabular-nums @[250px]/card:text-4xl'>
          {valeur == null ? '—' : valeur.toFixed(decimales)}
          <span className='text-muted-foreground ml-1 text-lg font-normal'>{unite}</span>
        </CardTitle>
        <CardAction>
          <Badge variant='outline' className='gap-1.5'>
            <span
              className={cn('size-2 rounded-full', niveau !== 'ok' && niveau !== 'inconnu' && 'animate-pulse')}
              style={{ backgroundColor: couleur }}
            />
            {libelle}
          </Badge>
        </CardAction>
      </CardHeader>
      <CardFooter className='flex-col items-start gap-2 text-sm'>
        <div className='bg-muted relative h-1.5 w-full rounded-full'>
          {valeur != null && (
            <div
              className='absolute inset-y-0 left-0 rounded-full transition-[width] duration-500'
              style={{ width: `${pos(valeur)}%`, backgroundColor: couleur }}
            />
          )}
          {seuil != null && (
            <div
              className='bg-foreground/70 absolute -inset-y-1 w-0.5 rounded-full'
              style={{ left: `${pos(seuil)}%` }}
              title={`Seuil : ${sens === 'min' ? '≥' : '≤'} ${seuil} ${unite}`}
            />
          )}
        </div>
        <div className='text-muted-foreground'>{detail}</div>
      </CardFooter>
    </Card>
  )
}
