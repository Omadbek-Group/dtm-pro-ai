/* Tungi rejim: har bir rangli qoidadan keyin uning `html.tungi` nusxasi qo‘yiladi, faqat ranglari o‘giriladi.
   Shuning uchun CSS fayllarda ranglar odatdagidek yoziladi, yangi uslublar ham o‘zi tungi bo‘ladi. Istisnolar: src/tungi.css.
   `:where` aniqlikni oshirmaydi: nusxa asl qoida bilan bir xil kuchda qoladi. */
const TEXT = ['ink', 'ink2', 'navy', 'navy2', 'brand', 'brand2', 'mark', 'green', 'amber', 'red', 'teal', 'mute', 'muted'];   // asosan yozuv rangi
const SOFT = ['bg', 'pink', 'brandsoft', 'marksoft', 'greensoft', 'ambersoft', 'redsoft', 'tealsoft'];                       // asosan fon rangi
const SKIP = /varaqa|\.film|\.yil|view-transition|\.tungi/;      // qog‘ozdagi natija varaqasi, kirish videosi va Yilnoma o‘zgarmaydi

const clamp = (x) => Math.min(1, Math.max(0, x));

function parse(hex) {
  let h = hex.slice(1);
  if (h.length < 5) h = [...h].map((c) => c + c).join('');
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const lin = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  const max = Math.max(r, g, b); const min = Math.min(r, g, b); const d = max - min; const l = (max + min) / 2;
  const hue = !d ? 0 : max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return { h: hue * 60, s: d ? d / (1 - Math.abs(2 * l - 1)) : 0, l, chroma: d, lum: 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b), a: h.length === 8 ? parseInt(h.slice(6), 16) / 255 : 1, alpha: h.slice(6) };
}

function hsl(h, s, l, alpha) {
  const f = (n) => { const k = (n + h / 30) % 12; return Math.round(255 * clamp(l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); };
  return '#' + f(0) + f(8) + f(4) + alpha;
}

const NIGHT = 228;      // sahifa va kartalar shu ko‘k-qora rangda

export const back = (hex) => {
  const c = parse(hex);
  if (c.a < 0.5) return hex;                                                   // shaffof qatlam to‘q fonda ham o‘z ishini qiladi
  if (c.lum > 0.42) return c.chroma < 0.05 ? hsl(NIGHT, 0.36, 0.105 + (c.l > 0.995 ? 0.045 : 0), c.alpha)      // oq — karta, kulrang — sahifa foni
    : hsl(c.h, Math.min(c.s, 0.75) * 0.5, Math.min(0.2, 0.17 + (1 - c.l) * 0.34), c.alpha);
  return c.lum < 0.03 ? hsl(c.h, Math.min(c.s, 0.5), 0.23, c.alpha) : hex;      // to‘q ko‘k blok fondan ajralib tursin
};
export const text = (hex) => {
  const c = parse(hex);
  if (c.lum > 0.42 || c.a < 0.5) return hex;
  return c.chroma < 0.3 ? hsl(NIGHT, 0.35, c.lum < 0.03 ? 0.93 : 0.74, c.alpha) : hsl(c.h, Math.min(c.s, 0.9), 0.76, c.alpha);
};
export const edge = (hex) => {
  const c = parse(hex);
  if (c.a < 0.5) return hex;
  return c.lum > 0.42 ? hsl(c.chroma < 0.09 ? NIGHT : c.h, 0.24, 0.27, c.alpha) : text(hex);
};

const HEX = /#[0-9a-f]{3,8}\b/gi;
const suffix = (value, names, end) => value.replace(/var\(--([a-z0-9]+)/g, (m, n) => (names.includes(n) ? `var(--${n === 'muted' ? 'mute' : n}-${end}` : m));

function night(prop, value) {
  if (prop === '--c') return value;                                             // yangi yil bezaklari o‘z rangida qoladi
  if (prop === '--line') return value.replace(HEX, edge);
  if (TEXT.includes(prop.slice(2)) && prop.startsWith('--')) return value.replace(HEX, text);
  if (/^background(-color|-image)?$/.test(prop) || prop.startsWith('--')) return suffix(value.replace(HEX, back), TEXT, 'fon');
  if (/^(color|fill|stroke|caret-color|text-decoration(-color)?)$/.test(prop)) return suffix(value.replace(HEX, text), SOFT, 'yozuv');
  if (/^(border|outline)(-|$)/.test(prop)) return value.replace(HEX, edge);
  return value;
}

export default function tungi() {
  return {
    postcssPlugin: 'tungi',
    OnceExit(root) {
      const rules = [];
      root.walkRules((r) => { if (!SKIP.test(r.selector) && !(r.parent.type === 'atrule' && /keyframes|property/.test(r.parent.name))) rules.push(r); });
      for (const rule of rules) {
        const isRoot = rule.selector === ':root';
        const out = [];
        for (const d of rule.nodes) {
          if (d.type !== 'decl') continue;
          const name = d.prop.slice(2);
          if (isRoot && d.prop.startsWith('--')) {
            if (TEXT.includes(name) && d.value.startsWith('#')) out.push([d.prop, text(d.value)], [d.prop + '-fon', back(d.value)]);
            else if (SOFT.includes(name)) out.push([d.prop, back(d.value)], [d.prop + '-yozuv', d.value]);
            else if (name === 'line') out.push([d.prop, edge(d.value)]);
            continue;
          }
          const v = night(d.prop, d.value);
          if (v !== d.value) out.push([d.prop, v, d.important]);
        }
        if (!out.length) continue;
        const copy = rule.clone({ selector: rule.selectors.map((s) => (/^(html|:root)/.test(s) ? s.replace(/^(html|:root)/, '$1:where(.tungi)') : `:where(html.tungi) ${s}`)).join(', '), nodes: [] });
        out.forEach(([prop, value, important]) => copy.append({ prop, value, important }));
        rule.after(copy);
      }
    },
  };
}
