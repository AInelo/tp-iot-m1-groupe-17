import type { EtatVehicule } from '@/api/types'

export type NiveauConnexion = 'esp32' | 'autre' | 'hors_ligne' | 'injoignable'

const NOMS_SOURCES: Record<string, string> = {
  emulation: 'Robot virtuel',
  simulateur: 'Simulateur',
  wokwi: 'Wokwi',
}

/** Qui est connecté au serveur : le vrai ESP32, un robot simulé, ou personne. */
export function connexion(e: EtatVehicule | undefined, injoignable: boolean): { niveau: NiveauConnexion; texte: string } {
  if (injoignable) return { niveau: 'injoignable', texte: 'BACKEND injoignable' }
  const source = e?.mesure?.source ?? null
  if (e?.en_ligne && source === 'esp32') return { niveau: 'esp32', texte: "Connecté à l'ESP32" }
  if (e?.en_ligne) return { niveau: 'autre', texte: `${NOMS_SOURCES[source ?? ''] ?? source ?? 'Robot'} connecté` }
  return { niveau: 'hors_ligne', texte: 'ESP32 non connecté' }
}

export const COULEUR_CONNEXION: Record<NiveauConnexion, string> = {
  esp32: 'bg-emerald-400',
  autre: 'bg-sky-400',
  hors_ligne: 'bg-red-400',
  injoignable: 'bg-zinc-400',
}
