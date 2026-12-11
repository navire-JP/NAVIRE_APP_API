import React from 'react';
import Svg, { Circle, Path, Rect } from 'react-native-svg';
import { colors } from '@/theme';

/** Icônes au trait, 24 × 24, dans le style des embeds (traits 1,8, bouts arrondis). */
const P: Record<string, (c: string) => React.ReactNode> = {
  home: () => <><Path d="M3 10.5 12 3l9 7.5" /><Path d="M5 9.5V20a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V9.5" /></>,
  book: () => <><Path d="M4 19.5V5a2 2 0 0 1 2-2h13v16H6.5A2.5 2.5 0 0 0 4 21.5v-2Z" /><Path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H19" /></>,
  sparkle: () => <Path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7Z" />,
  news: () => <><Rect x={3} y={4} width={18} height={16} rx={2} /><Path d="M7 8h10M7 12h10M7 16h6" /></>,
  user: () => <><Circle cx={12} cy={8} r={4} /><Path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" /></>,
  search: () => <><Circle cx={11} cy={11} r={7} /><Path d="m20 20-3.5-3.5" /></>,
  back: () => <Path d="M15 5l-7 7 7 7" />,
  chevron: () => <Path d="m9 5 7 7-7 7" />,
  down: () => <Path d="m6 9 6 6 6-6" />,
  close: () => <Path d="M6 6l12 12M18 6 6 18" />,
  bookmark: () => <Path d="M6 3h12v18l-6-4-6 4V3Z" />,
  send: () => <><Path d="M12 19V5" /><Path d="m5 12 7-7 7 7" /></>,
  trophy: () => <><Path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4Z" /><Path d="M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4" /></>,
  logout: () => <><Path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4" /><Path d="M10 17l-5-5 5-5M5 12h11" /></>,
  list: () => <Path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01" />,
  external: () => <><Path d="M14 4h6v6" /><Path d="M20 4 10 14" /><Path d="M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5" /></>,
  clock: () => <><Circle cx={12} cy={12} r={9} /><Path d="M12 7v5l3 2" /></>,
  calendar: () => <><Rect x={3} y={5} width={18} height={16} rx={2} /><Path d="M3 10h18M8 3v4M16 3v4" /></>,
  flame: () => <Path d="M12 3c1 3 4 5 4 9a4 4 0 0 1-8 0c0-1.5.5-2.5 1.5-3.5C9.5 10 10 12 11 12c0-3 0-6 1-9Z" />,
  lock: () => <><Rect x={4} y={11} width={16} height={10} rx={2} /><Path d="M8 11V7a4 4 0 0 1 8 0v4" /></>,
  plus: () => <Path d="M12 5v14M5 12h14" />,
  share: () => <><Path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7L12 6.3" /><Path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1" /></>,
  history: () => <><Path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><Path d="M3 3v5h5M12 7v5l3 2" /></>,
  file: () => <><Path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8l-5-5Z" /><Path d="M14 3v5h5" /></>,
  grid: () => <><Rect x={3} y={3} width={7} height={7} rx={1.5} /><Rect x={14} y={3} width={7} height={7} rx={1.5} /><Rect x={3} y={14} width={7} height={7} rx={1.5} /><Rect x={14} y={14} width={7} height={7} rx={1.5} /></>,
  check: () => <Path d="m5 12 5 5 9-10" />,
  settings: () => <><Circle cx={12} cy={12} r={3} /><Path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" /></>,
  mail: () => <><Rect x={3} y={5} width={18} height={14} rx={2} /><Path d="m3 7 9 6 9-6" /></>,
  eye: () => <><Path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" /><Circle cx={12} cy={12} r={3} /></>,
  target: () => <><Circle cx={12} cy={12} r={9} /><Circle cx={12} cy={12} r={5} /><Circle cx={12} cy={12} r={1} /></>,
  layers: () => <><Path d="m12 3 9 5-9 5-9-5 9-5Z" /><Path d="m3 13 9 5 9-5" /></>,
};

export type IconName = keyof typeof P;

export function Icon({ name, size = 20, color = colors.text, strokeWidth = 1.8, fill = 'none' }: {
  name: IconName; size?: number; color?: string; strokeWidth?: number; fill?: string;
}) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill={fill} stroke={color} strokeWidth={strokeWidth} strokeLinecap="round" strokeLinejoin="round">
      {P[name](color)}
    </Svg>
  );
}
