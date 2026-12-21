import {
  IconActivity,
  IconBattery2,
  IconGauge,
  IconTemperature,
} from '@tabler/icons-react'
import { useEtat, useHistorique, useLimites, useSeuils } from '@/api/hooks'
import type { CodePanne, EtatVehicule } from '@/api/types'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { CarteMesure } from '@/components/vehicule/carte-mesure'
import { BadgeEtat, COULEUR_ETAT, LIBELLES_PANNES, dateLongue } from '@/components/vehicule/etat'
import { Page } from '@/components/vehicule/page'
import { VueRobot } from '@/components/vehicule/vue-robot'
import { COULEUR_CONNEXION, connexion } from '@/components/vehicule/connexion'
import { cn } from '@/lib/utils'
import { GrapheBatterie } from '@/components/vehicule/graphe-batterie'
import { GrapheTemperature } from '@/components/vehicule/graphe-temperature'

type Niveau = 'ok' | 'alerte' | 'panne' | 'inconnu'

function niveau(e: EtatVehicule | undefined, code: CodePanne, valeur: number | null | undefined): Niveau {
  if (!e?.mesure || valeur == null) return e?.mesure ? 'panne' : 'inconnu'
  if (!e.mesure.pannes.includes(code)) return 'ok'
  return code === 'PRESSION_BASSE' || (code === 'BATTERIE_FAIBLE' && e.mesure.moteurs_actifs) ? 'alerte' : 'panne'
}

export default function Direct() {
  const { data: e, isLoading, error } = useEtat()
  const cx = connexion(e, !!error)
  const { data: seuils } = useSeuils()
  const { data: lim } = useLimites()
  const m = e?.mesure
  const { data: historique = [] } = useHistorique(60)

  return (
    <Page
      titre='Direct'
      description='Les mesures envoyées par le robot, rafraîchies chaque seconde.'
      actions={
        e && (
          <div className='flex flex-wrap items-center gap-3 text-sm'>
            <span className='inline-flex items-center gap-2 rounded-full border px-3 py-1 font-medium'>
              <span className={cn('size-2 rounded-full', COULEUR_CONNEXION[cx.niveau], cx.niveau === 'esp32' && 'animate-pulse')} />
              {cx.texte}
            </span>
            <BadgeEtat etat={e.en_ligne ? (m?.etat ?? 'OK') : 'HORS LIGNE'} className='px-3 py-1 text-sm' />
            {m && (
              <span className='text-muted-foreground'>
                {dateLongue(m.recu_a)} · {m.source} via {m.transport}
              </span>
            )}
          </div>
        )
      }
    >
      {error && (
        <Alert variant='destructive' className='mb-6'>
          <AlertTitle>Pas de données</AlertTitle>
          <AlertDescription>{error.message}</AlertDescription>
        </Alert>
      )}
      {isLoading && <Skeleton className='h-40 w-full' />}
      {e && !m && (
        <Alert className='mb-6'>
          <AlertTitle>Aucune mesure pour {e.device_id}</AlertTitle>
          <AlertDescription>
            Allumer le robot, ou lancer le robot virtuel : <code>python EMULATION/robot_virtuel.py</code>
          </AlertDescription>
        </Alert>
      )}

      {m && m.etat !== 'OK' && (
        <Alert
          className='mb-6 border-2'
          style={{ borderColor: COULEUR_ETAT[m.etat], color: COULEUR_ETAT[m.etat] }}
        >
          <AlertTitle className='text-base'>
            {m.etat === 'PANNE' ? 'PANNE : moteurs arrêtés' : 'ALERTE'} ·{' '}
            {m.pannes.map((p) => LIBELLES_PANNES[p]).join(', ')}
          </AlertTitle>
          <AlertDescription>
            <ul className='list-disc pl-4'>
              {e!.messages.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      )}

      {e && (
        <div className='grid gap-4 sm:grid-cols-2 xl:grid-cols-4'>
          <CarteMesure
            titre='Température moteur'
            icone={IconTemperature}
            valeur={m?.temperature_c}
            unite='°C'
            min={0}
            max={90}
            seuil={seuils?.temperature.max_c}
            sens='max'
            niveau={niveau(e, m?.temperature_c === -127 ? 'CAPTEUR_HS' : 'SURCHAUFFE', m?.temperature_c)}
            detail={seuils && `Panne au-dessus de ${seuils.temperature.max_c} °C`}
          />
          <CarteMesure
            titre='Vibrations'
            icone={IconActivity}
            valeur={m?.vibration_g}
            unite='g'
            decimales={2}
            min={0}
            max={3}
            seuil={seuils?.vibration.max_g}
            sens='max'
            niveau={niveau(e, 'VIBRATION', m?.vibration_g)}
            detail={seuils && `Panne au-dessus de ${seuils.vibration.max_g} g`}
          />
          <CarteMesure
            titre='Pression'
            icone={IconGauge}
            valeur={m?.pression_pct}
            unite='%'
            decimales={0}
            min={0}
            max={100}
            seuil={seuils?.pression.min_pct}
            sens='min'
            niveau={niveau(e, 'PRESSION_BASSE', m?.pression_pct)}
            detail={seuils && `Alerte en dessous de ${seuils.pression.min_pct} %`}
          />
          <CarteMesure
            titre='Batterie (6 piles AA)'
            icone={IconBattery2}
            valeur={m?.batterie_v}
            unite='V'
            decimales={2}
            min={5}
            max={lim?.alimentation.tension_max_v ?? 10}
            seuil={lim?.alimentation.alerte_v}
            sens='min'
            niveau={niveau(e, 'BATTERIE_FAIBLE', m?.batterie_v)}
            detail={
              lim &&
              `Alerte sous ${lim.alimentation.alerte_v} V, arrêt sous ${lim.alimentation.arret_v} V`
            }
          />
        </div>
      )}

      {m && (
        <div className='mt-4 grid gap-4 lg:grid-cols-3'>
          <Card>
            <CardHeader>
              <CardTitle>Moteurs</CardTitle>
            </CardHeader>
            <CardContent>
              <VueRobot pwm={m.pwm} pwmMax={e!.pwm_autorise} panne={!m.moteurs_actifs} />
              <p className='text-muted-foreground mt-2 text-center text-xs'>
                {m.moteurs_actifs
                  ? `PWM plafonné à ${e!.pwm_autorise} pour ne pas dépasser ${lim?.moteurs.tension_max_v ?? 6} V aux moteurs`
                  : 'Moteurs bloqués par le robot tant que la panne dure'}
              </p>
            </CardContent>
          </Card>
          <Card className='lg:col-span-2'>
            <CardHeader>
              <CardTitle>Tendance sur les 60 dernières mesures</CardTitle>
            </CardHeader>
            <CardContent className='space-y-4'>
              <div>
                <p className='mb-1 text-sm font-medium'>Température moteur</p>
                <GrapheTemperature donnees={historique} seuil={seuils?.temperature.max_c ?? 60} />
              </div>
              <div>
                <p className='mb-1 text-sm font-medium'>Tension des piles</p>
                <GrapheBatterie
                  donnees={historique}
                  alerte={lim?.alimentation.alerte_v ?? 7}
                  arret={lim?.alimentation.arret_v ?? 6.6}
                  max={lim?.alimentation.tension_max_v ?? 9.9}
                />
              </div>
              <p className='text-muted-foreground text-xs'>
                Mesure n° {m.seq ?? '—'} · dernière reçue il y a {e!.age_s?.toFixed(1)} s ·
                connexion MQTT : {e!.connexion?.statut ?? 'inconnue'}
              </p>
            </CardContent>
          </Card>
        </div>
      )}
    </Page>
  )
}
