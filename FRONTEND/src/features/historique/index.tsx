import { useState } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useHistorique, useLimites, useSeuils } from '@/api/hooks'
import type { Mesure } from '@/api/types'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { dateCourte } from '@/components/vehicule/etat'
import { Page } from '@/components/vehicule/page'

type Cle = 'temperature_c' | 'vibration_g' | 'pression_pct' | 'batterie_v'

function Courbe({
  donnees,
  cle,
  titre,
  unite,
  seuils,
}: {
  donnees: Mesure[]
  cle: Cle
  titre: string
  unite: string
  seuils: { valeur: number; libelle: string; couleur: string }[]
}) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>
          {titre} <span className='text-muted-foreground font-normal'>({unite})</span>
        </CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width='100%' height={220}>
          <LineChart data={donnees} margin={{ left: -10, right: 10 }}>
            <CartesianGrid strokeDasharray='3 3' stroke='var(--border)' />
            <XAxis dataKey='recu_a' tickFormatter={dateCourte} minTickGap={40} fontSize={11} />
            <YAxis fontSize={11} domain={['auto', 'auto']} />
            <Tooltip
              labelFormatter={(v) => dateCourte(String(v))}
              formatter={(v) => [`${v} ${unite}`, titre]}
            />
            {seuils.map((s) => (
              <ReferenceLine
                key={s.libelle}
                y={s.valeur}
                stroke={s.couleur}
                strokeDasharray='6 3'
                label={{ value: s.libelle, fontSize: 10, fill: s.couleur, position: 'insideTopRight' }}
              />
            ))}
            <Line
              type='monotone'
              dataKey={cle}
              stroke='var(--primary)'
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
              connectNulls={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}

export default function Historique() {
  const [limite, setLimite] = useState(300)
  const { data = [] } = useHistorique(limite)
  const { data: s } = useSeuils()
  const { data: lim } = useLimites()
  const pannes = data.filter((m) => m.etat === 'PANNE').length

  return (
    <Page
      titre='Historique'
      description={`${data.length} mesures, dont ${pannes} en panne. Les pointillés sont les seuils.`}
      actions={
        <Select value={String(limite)} onValueChange={(v) => setLimite(Number(v))}>
          <SelectTrigger className='w-48'>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {[60, 300, 1000, 2000].map((n) => (
              <SelectItem key={n} value={String(n)}>
                {n} dernières mesures
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      }
    >
      <div className='grid gap-4 lg:grid-cols-2'>
        <Courbe
          donnees={data}
          cle='temperature_c'
          titre='Température'
          unite='°C'
          seuils={s ? [{ valeur: s.temperature.max_c, libelle: 'panne', couleur: 'var(--etat-panne)' }] : []}
        />
        <Courbe
          donnees={data}
          cle='vibration_g'
          titre='Vibrations'
          unite='g'
          seuils={s ? [{ valeur: s.vibration.max_g, libelle: 'panne', couleur: 'var(--etat-panne)' }] : []}
        />
        <Courbe
          donnees={data}
          cle='pression_pct'
          titre='Pression'
          unite='%'
          seuils={s ? [{ valeur: s.pression.min_pct, libelle: 'alerte', couleur: 'var(--etat-alerte)' }] : []}
        />
        <Courbe
          donnees={data}
          cle='batterie_v'
          titre='Batterie'
          unite='V'
          seuils={
            lim
              ? [
                  { valeur: lim.alimentation.alerte_v, libelle: 'alerte', couleur: 'var(--etat-alerte)' },
                  { valeur: lim.alimentation.arret_v, libelle: 'arrêt', couleur: 'var(--etat-panne)' },
                ]
              : []
          }
        />
      </div>
    </Page>
  )
}
