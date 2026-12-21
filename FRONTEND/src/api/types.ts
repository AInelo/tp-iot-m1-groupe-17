export type Etat = 'OK' | 'ALERTE' | 'PANNE'
export type CodePanne =
  | 'CAPTEUR_HS'
  | 'SURCHAUFFE'
  | 'VIBRATION'
  | 'BATTERIE_FAIBLE'
  | 'PRESSION_BASSE'
export type Action = 'avancer' | 'reculer' | 'gauche' | 'droite' | 'stop'

export interface Mesure {
  id: number
  device_id: string
  source: string | null
  transport: 'mqtt' | 'http' | null
  seq: number | null
  recu_a: string
  temperature_c: number | null
  vibration_g: number | null
  pression_pct: number | null
  batterie_v: number | null
  etat: Etat
  pannes: CodePanne[]
  message: string
  moteurs_actifs: boolean
  pwm: [number, number] | null
}

export interface EtatVehicule {
  device_id: string
  mesure: Mesure | null
  age_s: number | null
  en_ligne: boolean
  connexion: { statut: 'en_ligne' | 'hors_ligne'; depuis: string } | null
  messages: string[]
  pwm_autorise: number
}

export interface Alerte {
  id: number
  device_id: string
  cree_a: string
  type: 'PANNE' | 'RAPPEL' | 'RESOLU'
  pannes: CodePanne[]
  message: string
  envoyee: boolean
}

export interface CommandeEnregistree {
  id: string
  device_id: string
  cree_a: string
  action: Action
  vitesse_pct: number
  duree_ms: number
  ajustements: string[]
  statut: string
  raison: string | null
  acquittee_a: string | null
}

export interface ReponseCommande {
  id: string
  action: Action
  vitesse_pct: number
  duree_ms: number
  device_id: string
  ajustements: string[]
  envoyee: boolean
  pwm_estime: number
}

export interface Limites {
  alimentation: {
    tension_max_v: number
    tension_nominale_v: number
    alerte_v: number
    arret_v: number
    moyenne_mesure_ms: number
  }
  pont_diviseur_batterie: { r_haut_ohm: number; r_bas_ohm: number }
  moteurs: {
    tension_max_v: number
    chute_l298n_v: number
    pwm_max: number
    pwm_min_demarrage: number
    rampe_pwm_par_s: number
    pause_inversion_ms: number
  }
  l298n: { courant_max_par_pont_a: number; tension_puissance_max_v: number }
  esp32: {
    tension_entree_max_v: number
    adc_max_fiable_v: number
    courant_gpio_max_ma: number
    temperature_max_c: number
  }
  led: { resistance_min_ohm: number }
  capteurs: { ds18b20_min_c: number; ds18b20_max_c: number; mpu6050_plage_g: number }
  commandes: {
    actions: Action[]
    vitesse_max_pct: number
    duree_max_ms: number
    duree_defaut_ms: number
    intervalle_min_ms: number
    arret_si_hors_ligne: boolean
  }
  calcule: { pwm_autorise_piles_max: number; erreurs_coherence: string[] }
}

export interface Seuils {
  periode_envoi_ms: number
  temperature: { max_c: number; invalide_c: number; message: string }
  vibration: { max_g: number; message: string }
  pression: { min_pct: number; message: string }
  batterie: { message: string }
  capteur_hs: { message: string }
}
