import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ThemeSwitch } from '@/components/theme-switch'

/** Squelette commun des pages : en-tête, titre, contenu. */
export function Page({
  titre,
  description,
  actions,
  children,
}: {
  titre: string
  description?: string
  actions?: React.ReactNode
  children: React.ReactNode
}) {
  return (
    <>
      <Header>
        <div className='ml-auto flex items-center gap-2'>
          <ThemeSwitch />
        </div>
      </Header>
      <Main>
        <div className='mb-6 flex flex-wrap items-end justify-between gap-3'>
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>{titre}</h1>
            {description && <p className='text-muted-foreground'>{description}</p>}
          </div>
          {actions}
        </div>
        {children}
      </Main>
    </>
  )
}
