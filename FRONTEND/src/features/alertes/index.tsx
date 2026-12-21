import { useAlertes } from '@/api/hooks'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { LIBELLES_PANNES, dateLongue } from '@/components/vehicule/etat'
import { Page } from '@/components/vehicule/page'

const COULEUR = { PANNE: 'var(--etat-panne)', RAPPEL: 'var(--etat-alerte)', RESOLU: 'var(--etat-ok)' }

export default function Alertes() {
  const { data = [], isLoading } = useAlertes(200)
  return (
    <Page
      titre='Alertes'
      description='Une alerte par nouvelle panne, un rappel si elle dure, puis « résolu ». Les mêmes partent sur Telegram si un jeton est configuré.'
    >
      <Card>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Type</TableHead>
                <TableHead>Pannes</TableHead>
                <TableHead>Message</TableHead>
                <TableHead>Telegram</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {data.map((a) => (
                <TableRow key={a.id}>
                  <TableCell className='whitespace-nowrap'>{dateLongue(a.cree_a)}</TableCell>
                  <TableCell>
                    <span className='rounded px-2 py-0.5 text-xs font-semibold text-white' style={{ backgroundColor: COULEUR[a.type] }}>
                      {a.type}
                    </span>
                  </TableCell>
                  <TableCell>{a.pannes.map((p) => LIBELLES_PANNES[p]).join(', ')}</TableCell>
                  <TableCell className='max-w-md text-xs whitespace-pre-line'>{a.message}</TableCell>
                  <TableCell>
                    <Badge variant={a.envoyee ? 'default' : 'outline'}>{a.envoyee ? 'envoyée' : 'journal'}</Badge>
                  </TableCell>
                </TableRow>
              ))}
              {!isLoading && data.length === 0 && (
                <TableRow>
                  <TableCell colSpan={5} className='text-muted-foreground py-10 text-center'>
                    Aucune alerte pour l'instant.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </Page>
  )
}
