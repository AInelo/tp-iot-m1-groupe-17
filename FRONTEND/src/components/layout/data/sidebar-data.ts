import {
  IconAdjustmentsHorizontal,
  IconAlertTriangle,
  IconChartLine,
  IconGauge,
  IconShieldCheck,
  IconSteeringWheel,
} from '@tabler/icons-react'
import { type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  navGroups: [
    {
      title: 'Surveillance',
      items: [
        { title: 'Direct', url: '/', icon: IconGauge },
        { title: 'Historique', url: '/historique', icon: IconChartLine },
        { title: 'Alertes', url: '/alertes', icon: IconAlertTriangle },
      ],
    },
    {
      title: 'Commande',
      items: [
        { title: 'Pilotage', url: '/pilotage', icon: IconSteeringWheel },
        { title: 'Limites matérielles', url: '/limites', icon: IconShieldCheck },
        { title: 'Paramètres', url: '/parametres', icon: IconAdjustmentsHorizontal },
      ],
    },
  ],
}
