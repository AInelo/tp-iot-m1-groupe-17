import { create } from 'zustand'
import { persist } from 'zustand/middleware'

/** Réglages du tableau de bord, gardés dans le navigateur (localStorage). */
interface Reglages {
  apiUrl: string
  deviceId: string
  /** Clé opérateur pour envoyer des commandes. Reste dans CE navigateur, jamais dans le code. */
  cleOperateur: string
  rafraichissementMs: number
  modifier: (r: Partial<Omit<Reglages, 'modifier'>>) => void
}

export const API_PAR_DEFAUT = import.meta.env.VITE_API_URL ?? 'http://localhost:8017'

export const useReglages = create<Reglages>()(
  persist(
    (set) => ({
      apiUrl: API_PAR_DEFAUT,
      deviceId: 'robot-17',
      cleOperateur: '',
      rafraichissementMs: 1000,
      modifier: (r) => set(r),
    }),
    { name: 'vehicule-iot-reglages' }
  )
)
