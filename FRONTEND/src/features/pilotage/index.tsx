import { useCallback, useEffect, useState } from 'react'
import { Link } from '@tanstack/react-router'
import {
  IconArrowDown,
  IconArrowLeft,
  IconArrowRight,
  IconArrowUp,
  IconHandStop,
} from '@tabler/icons-react'
import { toast } from 'sonner'
import { useCommander, useCommandes, useEtat, useLimites } from '@/api/hooks'
import type { Action } from '@/api/types'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { BadgeEtat, dateCourte } from '@/components/vehicule/etat'
import { Page } from '@/components/vehicule/page'
import { VueRobot } from '@/components/vehicule/vue-robot'
import { cn } from '@/lib/utils'
import { useReglages } from '@/stores/reglages'

const TOUCHES: Record<string, Action> = {
  ArrowUp: 'avancer',
  z: 'avancer',
  ArrowDown: 'reculer',
  s: 'reculer',
  ArrowLeft: 'gauche',
  q: 'gauche',
  ArrowRight: 'droite',
  d: 'droite',
  ' ': 'stop',
}

/** Même calcul que shared/vehicule_commun/limites.py, pour l'affichage seulement. */
function pwmEstime(vitesse: number, pwmAutorise: number, pwmMin: number) {
  if (vitesse <= 0) return 0
  const bas = Math.min(pwmMin, pwmAutorise)
  return Math.floor(bas + ((pwmAutorise - bas) * Math.min(vitesse, 100)) / 100 + 0.5)
}

export default function Pilotage() {
  const { data: e } = useEtat()
  const { data: lim } = useLimites()
  const { data: historique = [] } = useCommandes(12)
  const commander = useCommander()
  const cle = useReglages((s) => s.cleOperateur)
  const [vitesse, setVitesse] = useState(40)
  const [duree, setDuree] = useState(1000)

  const c = lim?.commandes
  const m = e?.mesure
  const bloque = !e?.en_ligne || (m != null && !m.moteurs_actifs)
  const raisonBlocage = !e?.en_ligne
    ? 'Robot hors ligne : seul STOP est envoyé.'
    : m && !m.moteurs_actifs
      ? `Robot en PANNE (${m.pannes.join(', ')}) : seul STOP est accepté.`
      : null

  const envoyer = useCallback(
    (action: Action) => {
      if (!cle) {
        toast.error('Renseigner la clé opérateur dans Paramètres.')
        return
      }
      commander.mutate(
        action === 'stop' ? { action } : { action, vitesse_pct: vitesse, duree_ms: duree },
        {
          onSuccess: (r) => {
            if (r.ajustements.length) toast.warning(r.ajustements.join(' ; '))
            if (!r.envoyee) toast.error('BACKEND non connecté au courtier MQTT : commande non transmise.')
          },
        }
      )
    },
    [cle, commander, vitesse, duree]
  )

  useEffect(() => {
    const surTouche = (ev: KeyboardEvent) => {
      if ((ev.target as HTMLElement).tagName === 'INPUT' || ev.repeat) return
      const action = TOUCHES[ev.key]
      if (action) {
        ev.preventDefault()
        envoyer(action)
      }
    }
    window.addEventListener('keydown', surTouche)
    return () => window.removeEventListener('keydown', surTouche)
  }, [envoyer])

  const Bouton = ({ action, icone: Icone, className }: { action: Action; icone: React.ElementType; className?: string }) => (
    <Button
      size='lg'
      variant='outline'
      className={cn('h-16 w-16', className)}
      disabled={bloque || commander.isPending}
      onClick={() => envoyer(action)}
      aria-label={action}
    >
      <Icone className='size-7' />
    </Button>
  )

  return (
    <Page
      titre='Pilotage'
      description='Chaque commande est bornée par shared/limites.json, puis par le BACKEND, puis par le robot lui-même.'
      actions={e && <BadgeEtat etat={e.en_ligne ? (m?.etat ?? 'OK') : 'HORS LIGNE'} className='px-3 py-1 text-sm' />}
    >
      {!cle && (
        <Alert className='mb-4'>
          <AlertTitle>Clé opérateur manquante</AlertTitle>
          <AlertDescription>
            <span>
              Les commandes moteurs exigent la clé <code>CLE_OPERATEUR</code> du BACKEND.{' '}
              <Link to='/parametres' className='underline'>La saisir dans Paramètres</Link>.
            </span>
          </AlertDescription>
        </Alert>
      )}
      {raisonBlocage && (
        <Alert variant='destructive' className='mb-4'>
          <AlertTitle>Mouvements bloqués</AlertTitle>
          <AlertDescription>{raisonBlocage}</AlertDescription>
        </Alert>
      )}

      <div className='grid gap-4 lg:grid-cols-3'>
        <Card>
          <CardHeader>
            <CardTitle>Commandes</CardTitle>
            <CardDescription>Clavier : flèches ou Z Q S D, espace = STOP</CardDescription>
          </CardHeader>
          <CardContent className='flex flex-col items-center gap-6'>
            <div className='grid grid-cols-3 gap-2'>
              <span />
              <Bouton action='avancer' icone={IconArrowUp} />
              <span />
              <Bouton action='gauche' icone={IconArrowLeft} />
              <Button
                size='lg'
                className='h-16 w-16 bg-[var(--etat-panne)] text-white hover:bg-[var(--etat-panne)]/90'
                disabled={commander.isPending}
                onClick={() => envoyer('stop')}
                aria-label='stop'
              >
                <IconHandStop className='size-7' />
              </Button>
              <Bouton action='droite' icone={IconArrowRight} />
              <span />
              <Bouton action='reculer' icone={IconArrowDown} />
              <span />
            </div>

            <div className='w-full space-y-2'>
              <div className='flex justify-between'>
                <Label htmlFor='vitesse'>Vitesse</Label>
                <span className='text-sm tabular-nums'>
                  {vitesse} % → PWM {e ? pwmEstime(vitesse, e.pwm_autorise, lim?.moteurs.pwm_min_demarrage ?? 90) : '…'}
                </span>
              </div>
              <input
                id='vitesse'
                type='range'
                min={0}
                max={c?.vitesse_max_pct ?? 100}
                step={5}
                value={vitesse}
                onChange={(ev) => setVitesse(Number(ev.target.value))}
                className='w-full accent-[var(--primary)]'
              />
            </div>
            <div className='w-full space-y-2'>
              <div className='flex justify-between'>
                <Label htmlFor='duree'>Durée de la commande</Label>
                <span className='text-sm tabular-nums'>{(duree / 1000).toFixed(1)} s</span>
              </div>
              <input
                id='duree'
                type='range'
                min={c?.intervalle_min_ms ?? 100}
                max={c?.duree_max_ms ?? 5000}
                step={100}
                value={duree}
                onChange={(ev) => setDuree(Number(ev.target.value))}
                className='w-full accent-[var(--primary)]'
              />
              <p className='text-muted-foreground text-xs'>
                Le robot s'arrête seul à la fin de la durée (au plus {(c?.duree_max_ms ?? 5000) / 1000} s).
              </p>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Robot</CardTitle>
            <CardDescription>
              {m ? `Batterie ${m.batterie_v ?? '—'} V · PWM autorisé ${e?.pwm_autorise}` : 'En attente de mesures'}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <VueRobot pwm={m?.pwm} pwmMax={e?.pwm_autorise ?? 255} panne={m ? !m.moteurs_actifs : false} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Dernières commandes</CardTitle>
            <CardDescription>« executee » ou « ajustee » = acquittée par le robot</CardDescription>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Heure</TableHead>
                  <TableHead>Action</TableHead>
                  <TableHead>Statut</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {historique.map((h) => (
                  <TableRow key={h.id} title={[...h.ajustements, h.raison].filter(Boolean).join(' ; ')}>
                    <TableCell className='tabular-nums'>{dateCourte(h.cree_a)}</TableCell>
                    <TableCell>
                      {h.action}
                      {h.action !== 'stop' && (
                        <span className='text-muted-foreground'> {h.vitesse_pct} %</span>
                      )}
                    </TableCell>
                    <TableCell
                      className={cn(
                        h.statut === 'refusee' || h.statut === 'non_envoyee'
                          ? 'text-[var(--etat-panne)]'
                          : h.statut === 'envoyee' && 'text-muted-foreground'
                      )}
                    >
                      {h.statut}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </Page>
  )
}
