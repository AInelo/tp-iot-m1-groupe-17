import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarRail,
} from '@/components/ui/sidebar'
import { NavGroup } from '@/components/layout/nav-group'
import { useEtat } from '@/api/hooks'
import { cn } from '@/lib/utils'
import { useSidebarData } from './hooks/use-sidebar-data'

function PastilleConnexion() {
  const { data, isError } = useEtat()
  const enLigne = !!data?.en_ligne
  const texte = isError ? 'BACKEND injoignable' : enLigne ? `${data.device_id} en ligne` : `${data?.device_id ?? 'robot'} hors ligne`
  return (
    <div className='flex items-center gap-2 rounded-[10px] bg-white/10 px-3 py-2 text-xs text-white group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0'>
      <span
        className={cn(
          'size-2.5 shrink-0 rounded-full',
          isError ? 'bg-zinc-400' : enLigne ? 'animate-pulse bg-emerald-400' : 'bg-red-400'
        )}
      />
      <span className='truncate group-data-[collapsible=icon]:hidden'>{texte}</span>
    </div>
  )
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const sidebarData = useSidebarData()

  return (
    <Sidebar collapsible='icon' variant='floating' {...props}>
      <SidebarHeader className='m-2 flex flex-row items-center justify-center gap-2 rounded-[10px] bg-white p-3'>
        <img src='/robot.svg' alt='' className='h-10 w-10 shrink-0 object-contain' />
        <span className='text-sm leading-tight font-semibold text-[var(--brand)] group-data-[collapsible=icon]:hidden'>
          Véhicule IoT
          <span className='block text-xs font-normal text-zinc-500'>Groupe 17 · IFRI</span>
        </span>
      </SidebarHeader>
      <SidebarContent className='bg-[var(--brand)]'>
        {sidebarData.navGroups.map((group) => (
          <NavGroup key={group.title} {...group} />
        ))}
      </SidebarContent>
      <SidebarFooter className='bg-[var(--brand)]'>
        <PastilleConnexion />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
