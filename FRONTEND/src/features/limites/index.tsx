import { useLimites, useSeuils } from '@/api/hooks'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableRow } from '@/components/ui/table'
import { Page } from '@/components/vehicule/page'

function Bloc({ titre, description, lignes }: { titre: string; description?: string; lignes: [string, React.ReactNode, string?][] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{titre}</CardTitle>
        {description && <CardDescription>{description}</CardDescription>}
      </CardHeader>
      <CardContent>
        <Table>
          <TableBody>
            {lignes.map(([nom, valeur, pourquoi]) => (
              <TableRow key={nom}>
                <TableCell className='font-medium'>{nom}</TableCell>
                <TableCell className='text-right font-mono tabular-nums'>{valeur}</TableCell>
                <TableCell className='text-muted-foreground text-xs'>{pourquoi}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  )
}

export default function Limites() {
  const { data: l, error } = useLimites()
  const { data: s } = useSeuils()
  if (error) return <Page titre='Limites matérielles'><Alert variant='destructive'><AlertTitle>Erreur</AlertTitle><AlertDescription>{error.message}</AlertDescription></Alert></Page>
  if (!l) return <Page titre='Limites matérielles'>Chargement…</Page>
  const vAdc = (l.alimentation.tension_max_v * l.pont_diviseur_batterie.r_bas_ohm) /
    (l.pont_diviseur_batterie.r_haut_ohm + l.pont_diviseur_batterie.r_bas_ohm)

  return (
    <Page
      titre='Limites matérielles'
      description='Lecture seule : la source unique est shared/limites.json, appliquée par le PC, le BACKEND et le robot.'
    >
      {l.calcule.erreurs_coherence.length > 0 && (
        <Alert variant='destructive' className='mb-4'>
          <AlertTitle>limites.json incohérent</AlertTitle>
          <AlertDescription>{l.calcule.erreurs_coherence.join(' ; ')}</AlertDescription>
        </Alert>
      )}
      <div className='grid gap-4 lg:grid-cols-2'>
        <Bloc
          titre='Alimentation : 6 piles AA salines'
          lignes={[
            ['Tension maximale', `${l.alimentation.tension_max_v} V`, 'piles neuves, à vide'],
            ['Tension nominale', `${l.alimentation.tension_nominale_v} V`],
            ['Alerte', `< ${l.alimentation.alerte_v} V`, 'régulateur 5 V du L298N à la limite'],
            ['Arrêt des moteurs', `< ${l.alimentation.arret_v} V`, "sinon l'ESP32 redémarre"],
            ['Mesure moyennée sur', `${l.alimentation.moyenne_mesure_ms} ms`, 'ignore les creux au démarrage des moteurs'],
            ['Pont diviseur', `${l.pont_diviseur_batterie.r_haut_ohm / 1000} k / ${l.pont_diviseur_batterie.r_bas_ohm / 1000} k`, `${vAdc.toFixed(2)} V au plus sur GPIO 35 (max ${l.esp32.tension_entree_max_v} V)`],
          ]}
        />
        <Bloc
          titre='Moteurs et L298N'
          lignes={[
            ['Tension max aux moteurs', `${l.moteurs.tension_max_v} V`, 'moteurs jaunes 3 à 6 V'],
            ['Chute du L298N', `${l.moteurs.chute_l298n_v} V`],
            ['PWM autorisé (piles neuves)', `${l.calcule.pwm_autorise_piles_max} / ${l.moteurs.pwm_max}`, 'recalculé selon la batterie'],
            ['PWM minimal de démarrage', l.moteurs.pwm_min_demarrage, 'en dessous, le moteur chauffe sans tourner'],
            ['Rampe', `${l.moteurs.rampe_pwm_par_s} PWM/s`, 'limite les pointes de courant'],
            ['Pause avant inversion', `${l.moteurs.pause_inversion_ms} ms`],
            ['Courant max par pont', `${l.l298n.courant_max_par_pont_a} A`],
          ]}
        />
        <Bloc
          titre='Commandes'
          lignes={[
            ['Actions', l.commandes.actions.join(', ')],
            ['Vitesse max', `${l.commandes.vitesse_max_pct} %`],
            ['Durée max', `${l.commandes.duree_max_ms} ms`, 'arrêt automatique ensuite'],
            ['Durée par défaut', `${l.commandes.duree_defaut_ms} ms`],
            ['Intervalle minimal', `${l.commandes.intervalle_min_ms} ms`],
            ['Arrêt si hors ligne', l.commandes.arret_si_hors_ligne ? 'oui' : 'non'],
          ]}
        />
        <Bloc
          titre='ESP32, LED et capteurs'
          lignes={[
            ['Entrée max', `${l.esp32.tension_entree_max_v} V`],
            ['ADC fiable jusqu’à', `${l.esp32.adc_max_fiable_v} V`],
            ['Courant par GPIO', `${l.esp32.courant_gpio_max_ma} mA`],
            ['Résistance LED min', `${l.led.resistance_min_ohm} Ω`],
            ['DS18B20', `${l.capteurs.ds18b20_min_c} à ${l.capteurs.ds18b20_max_c} °C`],
            ['MPU6050', `± ${l.capteurs.mpu6050_plage_g} g`],
          ]}
        />
        {s && (
          <Bloc
            titre='Seuils de panne (shared/seuils.json)'
            description={`Envoi des mesures toutes les ${s.periode_envoi_ms / 1000} s et à chaque changement d'état`}
            lignes={[
              ['Surchauffe', `> ${s.temperature.max_c} °C`, s.temperature.message],
              ['Vibrations', `> ${s.vibration.max_g} g`, s.vibration.message],
              ['Pression basse', `< ${s.pression.min_pct} %`, s.pression.message],
              ['Batterie faible', `< ${l.alimentation.alerte_v} V`, s.batterie.message],
              ['Capteur hors service', `${s.temperature.invalide_c} °C ou absent`, s.capteur_hs.message.replace('{capteur}', '…')],
            ]}
          />
        )}
      </div>
    </Page>
  )
}
