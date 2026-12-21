import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { Mesure } from '@/api/types'
import { BulleGraphe } from './bulle-graphe'
import { dateCourte } from './etat'

const VERT = 'var(--etat-ok)'
const ORANGE = 'var(--etat-alerte)'
const ROUGE = 'var(--etat-panne)'

/**
 * Température en aire à zones :
 * - fond vert (normal), orange (dans les 10 °C sous le seuil), rouge (panne) ;
 * - la courbe devient rouge dès qu'elle dépasse le seuil ;
 * - au survol : valeur et heure exactes.
 */
export function GrapheTemperature({ donnees, seuil, hauteur = 180 }: { donnees: Mesure[]; seuil: number; hauteur?: number }) {
  const valeurs = donnees.map((m) => m.temperature_c).filter((v): v is number => v != null && v > -100)
  const bas = Math.floor(Math.min(20, ...valeurs) / 10) * 10
  const haut = Math.ceil(Math.max(seuil + 15, ...valeurs.map((v) => v + 5)) / 10) * 10
  const graduations = Array.from({ length: (haut - bas) / 10 + 1 }, (_, i) => bas + i * 10)
  const vigilance = seuil - 10
  // Le dégradé de la courbe couvre ses propres données (0 = valeur max, 1 = valeur min) :
  // on y place les coupures du seuil et de la zone de vigilance.
  const vMax = valeurs.length ? Math.max(...valeurs) : haut
  const vMin = valeurs.length ? Math.min(...valeurs) : bas
  const position = (x: number) =>
    vMax === vMin ? (vMax > x ? 1 : 0) : Math.min(1, Math.max(0, (vMax - x) / (vMax - vMin)))
  const pSeuil = position(seuil)
  const pVigilance = position(vigilance)
  const couleurDe = (v: number) => (v > seuil ? ROUGE : v > vigilance ? ORANGE : VERT)
  // Segments de couleur réellement présents (on écarte ceux de largeur nulle)
  const segments = (
    [
      [0, pSeuil, ROUGE],
      [pSeuil, pVigilance, ORANGE],
      [pVigilance, 1, VERT],
    ] as const
  ).filter(([debut, fin]) => fin > debut)

  return (
    <ResponsiveContainer width='100%' height={hauteur}>
      <AreaChart data={donnees} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
        <defs>
          <linearGradient id='temp-trait' x1='0' y1='0' x2='0' y2='1'>
            {segments.length === 0 ? (
              <stop offset={0} stopColor={couleurDe(vMax)} />
            ) : (
              segments.map(([debut, fin, couleur]) => [
                <stop key={`${couleur}-d`} offset={debut} stopColor={couleur} />,
                <stop key={`${couleur}-f`} offset={fin} stopColor={couleur} />,
              ])
            )}
          </linearGradient>
          <linearGradient id='temp-remplissage' x1='0' y1='0' x2='0' y2='1'>
            <stop offset='0%' stopColor='var(--muted-foreground)' stopOpacity={0.25} />
            <stop offset='100%' stopColor='var(--muted-foreground)' stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <ReferenceArea y1={bas} y2={vigilance} fill={VERT} fillOpacity={0.06} />
        <ReferenceArea y1={vigilance} y2={seuil} fill={ORANGE} fillOpacity={0.08} />
        <ReferenceArea y1={seuil} y2={haut} fill={ROUGE} fillOpacity={0.1} />
        <CartesianGrid vertical={false} strokeDasharray='3 3' stroke='var(--border)' />
        <XAxis dataKey='recu_a' tickFormatter={dateCourte} minTickGap={60} fontSize={10} tickLine={false} axisLine={false} />
        <YAxis domain={[bas, haut]} ticks={graduations} allowDataOverflow fontSize={10} tickLine={false} axisLine={false} unit='°' />
        <ReferenceLine
          y={seuil}
          stroke={ROUGE}
          strokeDasharray='6 4'
          label={{ value: `panne > ${seuil} °C`, position: 'insideTopRight', fontSize: 10, fill: ROUGE }}
        />
        <Tooltip
          cursor={{ stroke: 'var(--muted-foreground)', strokeDasharray: '3 3' }}
          content={<BulleGraphe titre='Température' unite='°C' couleur={couleurDe} />}
        />
        <Area
          type='monotone'
          dataKey='temperature_c'
          stroke='url(#temp-trait)'
          strokeWidth={2.5}
          fill='url(#temp-remplissage)'
          baseValue={bas}
          dot={false}
          activeDot={(p: { cx?: number; cy?: number; value?: unknown }) => {
            // Pour une aire, Recharts donne parfois [base, valeur]
            const v = Array.isArray(p.value) ? p.value[p.value.length - 1] : p.value
            return (
              <circle cx={p.cx} cy={p.cy} r={5} strokeWidth={2} stroke='var(--background)' fill={typeof v === 'number' ? couleurDe(v) : VERT} />
            )
          }}
          isAnimationActive={false}
          connectNulls={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  )
}
