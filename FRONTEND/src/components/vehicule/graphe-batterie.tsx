import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { Mesure } from '@/api/types'
import { BulleGraphe } from './bulle-graphe'
import { dateCourte } from './etat'

/**
 * Tension des piles : aire lissée en dégradé, lignes d'alerte et d'arrêt,
 * valeur exacte au survol (infobulle + point actif).
 */
export function GrapheBatterie({
  donnees,
  alerte,
  arret,
  max,
  hauteur = 180,
}: {
  donnees: Mesure[]
  alerte: number
  arret: number
  max: number
  hauteur?: number
}) {
  const valeurs = donnees.map((m) => m.batterie_v).filter((v): v is number => v != null)
  const bas = Math.floor(Math.min(arret - 0.4, ...valeurs) * 2) / 2
  const haut = Math.ceil(Math.max(max, ...valeurs) * 2) / 2
  const couleurDe = (v: number) =>
    v < arret ? 'var(--etat-panne)' : v < alerte ? 'var(--etat-alerte)' : 'var(--primary)'

  return (
    <ResponsiveContainer width='100%' height={hauteur}>
      <AreaChart data={donnees} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id='batterie-remplissage' x1='0' y1='0' x2='0' y2='1'>
            <stop offset='0%' stopColor='var(--primary)' stopOpacity={0.4} />
            <stop offset='100%' stopColor='var(--primary)' stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} strokeDasharray='3 3' stroke='var(--border)' />
        <XAxis dataKey='recu_a' tickFormatter={dateCourte} minTickGap={60} fontSize={10} tickLine={false} axisLine={false} />
        <YAxis domain={[bas, haut]} fontSize={10} tickLine={false} axisLine={false} tickFormatter={(v: number) => v.toFixed(1)} unit='V' />
        <ReferenceLine
          y={alerte}
          stroke='var(--etat-alerte)'
          strokeDasharray='6 4'
          label={{ value: `alerte ${alerte} V`, position: 'insideTopRight', fontSize: 10, fill: 'var(--etat-alerte)' }}
        />
        <ReferenceLine
          y={arret}
          stroke='var(--etat-panne)'
          strokeDasharray='6 4'
          label={{ value: `arrêt ${arret} V`, position: 'insideBottomLeft', fontSize: 10, fill: 'var(--etat-panne)' }}
        />
        <Tooltip
          cursor={{ stroke: 'var(--muted-foreground)', strokeDasharray: '3 3' }}
          content={<BulleGraphe titre='Batterie' unite='V' decimales={2} couleur={couleurDe} />}
        />
        <Area
          type='natural'
          dataKey='batterie_v'
          stroke='var(--primary)'
          strokeWidth={2.5}
          fill='url(#batterie-remplissage)'
          baseValue={bas}
          dot={false}
          activeDot={{ r: 5, strokeWidth: 2, stroke: 'var(--background)', fill: 'var(--primary)' }}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
