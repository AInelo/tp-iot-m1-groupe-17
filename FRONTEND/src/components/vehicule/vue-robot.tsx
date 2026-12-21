import { cn } from '@/lib/utils'

/**
 * Vue du dessus du robot : chaque côté s'allume selon le PWM (vert = avant, orange = arrière).
 * `pwm` = [gauche, droite], de -255 à 255.
 */
export function VueRobot({
  pwm,
  pwmMax,
  panne,
  className,
}: {
  pwm: [number, number] | null | undefined
  pwmMax: number
  panne?: boolean
  className?: string
}) {
  const [g, d] = pwm ?? [0, 0]
  const roue = (v: number) => (v === 0 ? '#3f3f46' : v > 0 ? '#16a34a' : '#ea580c')
  const fleche = (v: number, x: number) =>
    v !== 0 && (
      <path
        d={v > 0 ? `M${x - 7} 70 L${x} 56 L${x + 7} 70` : `M${x - 7} 130 L${x} 144 L${x + 7} 130`}
        stroke={roue(v)}
        strokeWidth='4'
        fill='none'
        strokeLinecap='round'
      />
    )
  return (
    <div className={cn('flex flex-col items-center gap-2', className)}>
      <svg viewBox='0 0 160 200' className='h-56 w-auto' role='img' aria-label={`Moteurs : gauche ${g}, droite ${d}`}>
        <rect x='38' y='30' width='84' height='140' rx='16' fill={panne ? 'var(--etat-panne)' : 'var(--brand)'} />
        <rect x='60' y='45' width='40' height='26' rx='4' fill='#e4e4e7' />
        <text x='80' y='62' textAnchor='middle' fontSize='10' fill='#18181b'>ESP32</text>
        <rect x='58' y='120' width='44' height='30' rx='4' fill='#b91c1c' />
        <text x='80' y='139' textAnchor='middle' fontSize='9' fill='white'>L298N</text>
        {[40, 130].map((y) => (
          <g key={y}>
            <rect x='16' y={y} width='18' height='34' rx='4' fill={roue(g)} />
            <rect x='126' y={y} width='18' height='34' rx='4' fill={roue(d)} />
          </g>
        ))}
        {fleche(g, 25)}
        {fleche(d, 135)}
        <polygon points='80,18 72,30 88,30' fill='var(--brand)' />
      </svg>
      <div className='text-muted-foreground grid w-full grid-cols-2 gap-2 text-center text-xs tabular-nums'>
        <span>gauche {g} / {pwmMax}</span>
        <span>droite {d} / {pwmMax}</span>
      </div>
    </div>
  )
}
