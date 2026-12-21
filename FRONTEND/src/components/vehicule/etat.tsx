import type { CodePanne, Etat } from '@/api/types'
import { cn } from '@/lib/utils'

export const LIBELLES_PANNES: Record<CodePanne, string> = {
  CAPTEUR_HS: 'Capteur hors service',
  SURCHAUFFE: 'Surchauffe',
  VIBRATION: 'Vibrations anormales',
  BATTERIE_FAIBLE: 'Batterie faible',
  PRESSION_BASSE: 'Pression basse',
}

export const COULEUR_ETAT: Record<Etat, string> = {
  OK: 'var(--etat-ok)',
  ALERTE: 'var(--etat-alerte)',
  PANNE: 'var(--etat-panne)',
}

export function BadgeEtat({ etat, className }: { etat: Etat | 'HORS LIGNE'; className?: string }) {
  const couleur = etat === 'HORS LIGNE' ? '#71717a' : COULEUR_ETAT[etat]
  return (
    <span
      className={cn('inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold text-white', className)}
      style={{ backgroundColor: couleur }}
    >
      {etat}
    </span>
  )
}

export function dateCourte(iso: string) {
  return new Date(iso).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export function dateLongue(iso: string) {
  return new Date(iso).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'medium' })
}
