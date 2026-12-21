import { useState } from 'react'
import { toast } from 'sonner'
import { useSante } from '@/api/hooks'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Page } from '@/components/vehicule/page'
import { API_PAR_DEFAUT, useReglages } from '@/stores/reglages'

export default function Parametres() {
  const r = useReglages()
  const [apiUrl, setApiUrl] = useState(r.apiUrl)
  const [deviceId, setDeviceId] = useState(r.deviceId)
  const [cle, setCle] = useState(r.cleOperateur)
  const [rythme, setRythme] = useState(r.rafraichissementMs)
  const { data: sante, error } = useSante()

  const enregistrer = (ev: React.FormEvent) => {
    ev.preventDefault()
    if (!/^[a-z0-9-]{1,32}$/.test(deviceId)) {
      toast.error('Identifiant : lettres minuscules, chiffres et tirets (32 au plus).')
      return
    }
    r.modifier({ apiUrl: apiUrl.trim() || API_PAR_DEFAUT, deviceId, cleOperateur: cle.trim(), rafraichissementMs: Math.max(500, rythme) })
    toast.success('Paramètres enregistrés dans ce navigateur.')
  }

  return (
    <Page titre='Paramètres' description='Gardés dans ce navigateur uniquement (localStorage).'>
      <div className='grid gap-4 lg:grid-cols-2'>
        <Card>
          <CardHeader>
            <CardTitle>Connexion</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={enregistrer} className='space-y-4'>
              <div className='space-y-2'>
                <Label htmlFor='api'>URL du BACKEND</Label>
                <Input id='api' value={apiUrl} onChange={(e) => setApiUrl(e.target.value)} placeholder={API_PAR_DEFAUT} />
              </div>
              <div className='space-y-2'>
                <Label htmlFor='device'>Identifiant du robot</Label>
                <Input id='device' value={deviceId} onChange={(e) => setDeviceId(e.target.value)} />
              </div>
              <div className='space-y-2'>
                <Label htmlFor='cle'>Clé opérateur (commandes moteurs)</Label>
                <Input id='cle' type='password' autoComplete='off' value={cle} onChange={(e) => setCle(e.target.value)} />
                <p className='text-muted-foreground text-xs'>
                  La valeur de <code>CLE_OPERATEUR</code> dans <code>BACKEND/.env</code>. Ne jamais l'écrire dans le code.
                </p>
              </div>
              <div className='space-y-2'>
                <Label htmlFor='rythme'>Rafraîchissement (ms)</Label>
                <Input id='rythme' type='number' min={500} step={500} value={rythme} onChange={(e) => setRythme(Number(e.target.value))} />
              </div>
              <Button type='submit'>Enregistrer</Button>
            </form>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>État du BACKEND</CardTitle>
            <CardDescription>{r.apiUrl}</CardDescription>
          </CardHeader>
          <CardContent className='space-y-2 text-sm'>
            {error ? (
              <p className='text-[var(--etat-panne)]'>{error.message}</p>
            ) : (
              <>
                <p>API : {sante?.ok ? '✅ joignable' : '…'}</p>
                <p>
                  Courtier MQTT :{' '}
                  {!sante ? '…' : !sante.mqtt_actif ? 'désactivé (MQTT_ACTIF=0)' : sante.mqtt ? '✅ connecté' : '❌ non connecté (docker compose up -d ?)'}
                </p>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </Page>
  )
}
