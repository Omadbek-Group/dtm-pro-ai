"""Tungi rejim (frontend/tungi.js): o‘girilgan yozuv o‘girilgan fonda o‘qilishi kerak."""
import shutil
import subprocess
from pathlib import Path

import pytest

TUNGI = Path(__file__).parents[2] / "frontend" / "tungi.js"

RUN = """
import { back, text } from './tungi.mjs';
const lum = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255)
  .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)).reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const words = ['#131d4b', '#4a536b', '#5f6983', '#2f4be0', '#c42f4b', '#269568', '#b67a22', '#d04444', '#138a8a', '#000'];
const papers = ['#fff', '#f3f5f8', '#fde3e8', '#eceffd', '#e4f8ef', '#fff4df', '#ffd873', '#dfe7ff'];
for (const w of words) for (const p of papers) {
  const r = ratio(text(w), back(p));
  if (r < 4.5) throw new Error(`${w} ${p} ustida o‘qilmaydi: ${r.toFixed(2)}`);
}
if (ratio('#ffffff', back('#2f4be0')) < 4.5 || back('#ffffff14') !== '#ffffff14') throw new Error('tugma yoki shaffof qatlam buzildi');
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node yo‘q")
def test_night_text_is_readable(tmp_path):
    shutil.copy(TUNGI, tmp_path / "tungi.mjs")
    (tmp_path / "run.mjs").write_text(RUN, encoding="utf-8")
    r = subprocess.run(["node", "run.mjs"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
