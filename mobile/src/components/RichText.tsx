import React from 'react';
import { Linking, StyleProp, Text, TextStyle, View } from 'react-native';
import { colors, fonts } from '@/theme';

/**
 * Rendu natif du HTML léger produit par l'API :
 *  - en ligne (blocs Lib) : <strong>, <em>, <mark class="nl-art|nl-hl">,
 *    <span class="nl-lead">, <br>, <a> ;
 *  - en blocs (articles NAVIRE) : <p>, <h1-4>, <ul>/<ol>/<li>, <blockquote>.
 * Pas de WebView : le texte reste du texte natif (sélection, taille système).
 */

type Node = { tag: string; cls?: string; href?: string; children: Node[] } | string;

const ENT: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', laquo: '«', raquo: '»', rsquo: '’', lsquo: '‘', hellip: '…', ndash: '–', mdash: '—', eacute: 'é', egrave: 'è', agrave: 'à', ccedil: 'ç' };

function decode(s: string) {
  return s.replace(/&(#x?[0-9a-f]+|[a-z]+);/gi, (m, e: string) => {
    if (e[0] === '#') {
      const n = e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
      return Number.isFinite(n) ? String.fromCodePoint(n) : m;
    }
    return ENT[e.toLowerCase()] ?? m;
  });
}

const VOID = new Set(['br', 'hr', 'img']);

export function parseHtml(html: string): Node[] {
  const root: Node = { tag: 'root', children: [] };
  const stack: Exclude<Node, string>[] = [root as Exclude<Node, string>];
  const re = /<\/?([a-zA-Z0-9]+)([^>]*)>|([^<]+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(html))) {
    const top = stack[stack.length - 1];
    if (m[3] != null) { top.children.push(decode(m[3])); continue; }
    const tag = m[1].toLowerCase();
    const closing = m[0][1] === '/';
    if (closing) {
      for (let i = stack.length - 1; i > 0; i--) {
        if (stack[i].tag === tag) { stack.length = i; break; }
      }
      continue;
    }
    const attrs = m[2] || '';
    const cls = /class\s*=\s*"([^"]*)"/i.exec(attrs)?.[1];
    const href = /href\s*=\s*"([^"]*)"/i.exec(attrs)?.[1];
    const node = { tag, cls, href, children: [] as Node[] };
    top.children.push(node);
    if (!VOID.has(tag) && !m[0].endsWith('/>')) stack.push(node);
  }
  return root.children;
}

export type RichTheme = {
  base: TextStyle;
  lead?: TextStyle;
  art?: TextStyle;
  hl?: TextStyle;
  link?: TextStyle;
};

const defaultTheme: RichTheme = {
  base: { fontFamily: fonts.regular, fontSize: 15, lineHeight: 24, color: colors.text2 },
  lead: { fontFamily: fonts.bold, color: colors.text },
  art: { color: colors.blueHi, backgroundColor: colors.blueSoft },
  hl: { color: colors.text, backgroundColor: 'rgba(255,209,102,0.16)' },
  link: { color: colors.blue, textDecorationLine: 'underline' },
};

function inline(nodes: Node[], th: RichTheme, key = 'k'): React.ReactNode[] {
  return nodes.map((n, i) => {
    const k = `${key}-${i}`;
    if (typeof n === 'string') return n;
    const kids = inline(n.children, th, k);
    switch (n.tag) {
      case 'br': return '\n';
      case 'strong': case 'b': return <Text key={k} style={{ fontFamily: th.lead?.fontFamily ?? fonts.bold, color: colors.text }}>{kids}</Text>;
      case 'em': case 'i': return <Text key={k} style={{ fontStyle: 'italic' }}>{kids}</Text>;
      case 'u': return <Text key={k} style={{ textDecorationLine: 'underline' }}>{kids}</Text>;
      case 'mark': return <Text key={k} style={n.cls?.includes('nl-art') ? th.art : th.hl}>{kids}</Text>;
      case 'span': return <Text key={k} style={n.cls?.includes('nl-lead') ? th.lead : undefined}>{kids}</Text>;
      case 'a': return <Text key={k} style={th.link} onPress={() => n.href && Linking.openURL(n.href)}>{kids}</Text>;
      default: return <Text key={k}>{kids}</Text>;
    }
  });
}

/** Paragraphe en ligne (un bloc Lib). */
export function InlineHtml({ html, style, theme, numberOfLines, selectable = true }: {
  html: string; style?: StyleProp<TextStyle>; theme?: Partial<RichTheme>; numberOfLines?: number; selectable?: boolean;
}) {
  const th = { ...defaultTheme, ...theme };
  return (
    <Text selectable={selectable} numberOfLines={numberOfLines} style={[th.base, style]}>
      {inline(parseHtml(html), th)}
    </Text>
  );
}

const BLOCK = new Set(['p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'ul', 'ol', 'li', 'blockquote', 'section', 'figure', 'hr', 'table']);

function isBlock(n: Node) { return typeof n !== 'string' && BLOCK.has(n.tag); }

/** Contenu en blocs (corps d'un article). */
export function BlockHtml({ html, theme }: { html: string; theme?: Partial<RichTheme> }) {
  const th = { ...defaultTheme, ...theme };
  const out: React.ReactNode[] = [];
  let run: Node[] = [];
  let i = 0;

  const flushRun = () => {
    const text = run.filter((x) => typeof x !== 'string' || x.trim()).length;
    if (text) out.push(<Text key={`r${i++}`} selectable style={[th.base, { marginBottom: 14 }]}>{trimNodes(inline(run, th, `r${i}`))}</Text>);
    run = [];
  };

  const walk = (nodes: Node[], depth = 0, ordered = false) => {
    let li = 0;
    for (const n of nodes) {
      if (!isBlock(n)) { run.push(n); continue; }
      flushRun();
      const el = n as Exclude<Node, string>;
      const k = `b${i++}`;
      if (/^h[1-5]$/.test(el.tag)) {
        const size = el.tag === 'h1' ? 22 : el.tag === 'h2' ? 19 : 17;
        out.push(<Text key={k} selectable style={{ fontFamily: fonts.bold, fontSize: size, lineHeight: size * 1.3, color: colors.text, marginTop: 10, marginBottom: 10, letterSpacing: -0.3 }}>{trimNodes(inline(el.children, th, k))}</Text>);
      } else if (el.tag === 'ul' || el.tag === 'ol') {
        walk(el.children, depth + 1, el.tag === 'ol');
      } else if (el.tag === 'li') {
        li += 1;
        out.push(
          <View key={k} style={{ flexDirection: 'row', gap: 10, marginBottom: 8, paddingLeft: (depth - 1) * 14 }}>
            <Text style={[th.base, { color: colors.blue }]}>{ordered ? `${li}.` : '•'}</Text>
            <Text selectable style={[th.base, { flex: 1 }]}>{trimNodes(inline(el.children, th, k))}</Text>
          </View>,
        );
      } else if (el.tag === 'blockquote') {
        out.push(
          <View key={k} style={{ borderLeftWidth: 2, borderLeftColor: colors.blue, paddingLeft: 14, marginBottom: 14 }}>
            <Text selectable style={[th.base, { fontStyle: 'italic', color: colors.text }]}>{trimNodes(inline(el.children, th, k))}</Text>
          </View>,
        );
      } else if (el.tag === 'hr') {
        out.push(<View key={k} style={{ height: 1, backgroundColor: colors.line2, marginVertical: 18 }} />);
      } else if (el.children.some(isBlock)) {
        walk(el.children, depth);
      } else {
        out.push(<Text key={k} selectable style={[th.base, { marginBottom: 14 }]}>{trimNodes(inline(el.children, th, k))}</Text>);
      }
    }
  };

  walk(parseHtml(html));
  flushRun();
  return <View>{out}</View>;
}

/** Retire les retours à la ligne en tête / fin d'un bloc (« <br><br></strong></h3> »). */
function trimNodes(nodes: React.ReactNode[]): React.ReactNode[] {
  const a = [...nodes];
  while (a.length && typeof a[0] === 'string' && !(a[0] as string).trim()) a.shift();
  while (a.length && typeof a[a.length - 1] === 'string' && !(a[a.length - 1] as string).trim()) a.pop();
  if (typeof a[0] === 'string') a[0] = (a[0] as string).replace(/^\s+/, '');
  if (typeof a[a.length - 1] === 'string') a[a.length - 1] = (a[a.length - 1] as string).replace(/\s+$/, '');
  return a;
}
