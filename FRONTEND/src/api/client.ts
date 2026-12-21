import { useReglages } from '@/stores/reglages'

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message)
  }
}

/** Appel au BACKEND. `operateur: true` ajoute la clé opérateur (commandes moteurs). */
export async function api<T>(
  chemin: string,
  options: { methode?: 'GET' | 'POST'; corps?: unknown; operateur?: boolean } = {}
): Promise<T> {
  const { apiUrl, cleOperateur } = useReglages.getState()
  const entetes: Record<string, string> = {}
  if (options.corps !== undefined) entetes['Content-Type'] = 'application/json'
  if (options.operateur) entetes['X-Cle-Operateur'] = cleOperateur
  let reponse: Response
  try {
    reponse = await fetch(`${apiUrl.replace(/\/$/, '')}${chemin}`, {
      method: options.methode ?? 'GET',
      headers: entetes,
      body: options.corps !== undefined ? JSON.stringify(options.corps) : undefined,
    })
  } catch {
    throw new ApiError(0, `BACKEND injoignable (${apiUrl}) : est-il lancé ?`)
  }
  if (!reponse.ok) {
    let message = `Erreur ${reponse.status}`
    try {
      const j = await reponse.json()
      message =
        typeof j.detail === 'string'
          ? j.detail
          : Array.isArray(j.detail)
            ? j.detail.map((d: { msg: string }) => d.msg).join(' ; ')
            : message
    } catch {
      /* corps non JSON */
    }
    throw new ApiError(reponse.status, message)
  }
  return reponse.json() as Promise<T>
}
