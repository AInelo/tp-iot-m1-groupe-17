import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useReglages } from '@/stores/reglages'
import { api } from './client'
import type {
  Action,
  Alerte,
  CommandeEnregistree,
  EtatVehicule,
  Limites,
  Mesure,
  ReponseCommande,
  Seuils,
} from './types'

function useRythme() {
  return useReglages((s) => s.rafraichissementMs)
}

export function useEtat() {
  const deviceId = useReglages((s) => s.deviceId)
  return useQuery({
    queryKey: ['etat', deviceId],
    queryFn: () => api<EtatVehicule>(`/api/etat?device_id=${deviceId}`),
    refetchInterval: useRythme(),
  })
}

export function useHistorique(limite: number) {
  const deviceId = useReglages((s) => s.deviceId)
  return useQuery({
    queryKey: ['historique', deviceId, limite],
    queryFn: () => api<Mesure[]>(`/api/historique?device_id=${deviceId}&limite=${limite}`),
    refetchInterval: Math.max(useRythme(), 2000),
  })
}

export function useAlertes(limite = 100) {
  const deviceId = useReglages((s) => s.deviceId)
  return useQuery({
    queryKey: ['alertes', deviceId, limite],
    queryFn: () => api<Alerte[]>(`/api/alertes?device_id=${deviceId}&limite=${limite}`),
    refetchInterval: Math.max(useRythme(), 2000),
  })
}

export function useCommandes(limite = 15) {
  const deviceId = useReglages((s) => s.deviceId)
  return useQuery({
    queryKey: ['commandes', deviceId, limite],
    queryFn: () => api<CommandeEnregistree[]>(`/api/commandes?device_id=${deviceId}&limite=${limite}`),
    refetchInterval: useRythme(),
  })
}

export function useLimites() {
  return useQuery({ queryKey: ['limites'], queryFn: () => api<Limites>('/api/limites'), staleTime: 60_000 })
}

export function useSeuils() {
  return useQuery({ queryKey: ['seuils'], queryFn: () => api<Seuils>('/api/seuils'), staleTime: 60_000 })
}

export function useSante() {
  return useQuery({
    queryKey: ['sante'],
    queryFn: () => api<{ ok: boolean; mqtt: boolean; mqtt_actif: boolean }>('/api/health'),
    refetchInterval: 5000,
  })
}

export function useCommander() {
  const deviceId = useReglages((s) => s.deviceId)
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (c: { action: Action; vitesse_pct?: number; duree_ms?: number }) =>
      api<ReponseCommande>('/api/commandes', {
        methode: 'POST',
        corps: { device_id: deviceId, ...c },
        operateur: true,
      }),
    onSettled: () => qc.invalidateQueries({ queryKey: ['commandes'] }),
  })
}
