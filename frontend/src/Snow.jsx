import React from 'react';

/* Haqiqiy qor kristali: olti bir xil shox, har shoxda 60° ostida juft tarmoqlar. Tarmoq: [markazdan masofa, uzunlik] */
const KINDS = [
  { hex: 7, twigs: [[14, 9], [22, 15], [31, 11], [39, 6]] },
  { hex: 11, twigs: [[20, 7], [30, 13], [38, 8]] },
  { hex: 5, twigs: [[11, 5], [18, 11], [25, 17], [33, 12], [40, 6]] },
  { hex: 14, twigs: [[27, 10], [36, 7]] },
];
const n = (v) => v.toFixed(1);
const arm = (twigs) => 'M0 0V-47' + twigs.map(([at, len]) => {
  const [x, y] = [len * 0.866, len * 0.5];
  return `M${n(-x)} ${n(-at - y)}L0 ${-at}L${n(x)} ${n(-at - y)}`;
}).join('');
const hexagon = (r) => 'M' + [0, 1, 2, 3, 4, 5].map((k) => `${n(r * Math.sin(k * Math.PI / 3))} ${n(-r * Math.cos(k * Math.PI / 3))}`).join('L') + 'Z';

const FLAKES = Array.from({ length: 24 }, (_, i) => {
  const near = ((i * 7) % 24) / 23; // 0 — uzoqdagi mayda, 1 — yaqindagi yirik va tezroq
  return {
    kind: i % KINDS.length,
    style: {
      '--x': `${(i * 41 + 3) % 100}%`, '--s': `${Math.round(11 + near * 19)}px`, '--o': (0.45 + near * 0.4).toFixed(2),
      '--t': `${Math.round(24 - near * 11)}s`, '--d': `${-((i * 13) % 24)}s`,
      '--w': `${5 + (i * 3) % 5}s`, '--r': `${14 + (i * 5) % 17}s`, '--dir': i % 2 ? 'normal' : 'reverse',
    },
  };
});

export default function Snow() {
  return (
    <div className="snow" aria-hidden="true">
      <svg width="0" height="0">
        {KINDS.map(({ hex, twigs }, k) => (
          <symbol key={k} id={`qor${k}`} viewBox="-50 -50 100 100">
            {[['#6f97d8', 6], ['#f2f8ff', 2.2]].map(([color, width]) => (
              <g key={color} fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round">
                {[0, 60, 120, 180, 240, 300].map((a) => <path key={a} d={arm(twigs)} transform={`rotate(${a})`} />)}
                <path d={hexagon(hex)} />
              </g>
            ))}
          </symbol>
        ))}
      </svg>
      {FLAKES.map((f, i) => <i key={i} style={f.style}><b><svg><use href={`#qor${f.kind}`} /></svg></b></i>)}
    </div>
  );
}
