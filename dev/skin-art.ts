// Draws the Zero Sparse skin decals (transparent PNGs). Open /dev/skin-art.html?save=1 on the dev server
// to write them to .shots/skin/. Brand: the "ZS" mark (rounded square, teal-to-violet gradient, as in the
// Bright palette) and the word mark in Syne ExtraBold; the tag line in IBM Plex Mono.

const TEAL = '#067884';
const VIOLET = '#6c33f5';
const BLUE = '#4d9fff'; // Night palette accent
const WHITE = '#ffffff';

function canvas(w: number, h: number) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  document.getElementById('out')!.appendChild(c);
  return { c, g: c.getContext('2d')! };
}

function roundRect(g: CanvasRenderingContext2D, x: number, y: number, w: number, h: number, r: number) {
  g.beginPath();
  g.moveTo(x + r, y);
  g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r);
  g.arcTo(x, y, x + w, y, r);
  g.closePath();
}

/** The ZS square at (x, y), size s. */
function mark(g: CanvasRenderingContext2D, x: number, y: number, s: number) {
  const grad = g.createLinearGradient(x, y, x + s, y + s);
  grad.addColorStop(0, TEAL);
  grad.addColorStop(1, VIOLET);
  roundRect(g, x, y, s, s, s * 0.18);
  g.fillStyle = grad;
  g.fill();
  g.lineWidth = s * 0.05;
  g.strokeStyle = WHITE;
  g.stroke();
  g.fillStyle = WHITE;
  g.font = `700 ${s * 0.5}px Syne`;
  g.textAlign = 'center';
  g.textBaseline = 'middle';
  g.fillText('ZS', x + s / 2, y + s * 0.53);
}

function spaced(g: CanvasRenderingContext2D, text: string, x: number, y: number, spacing: number) {
  // letter by letter (canvas letterSpacing is not in every browser), centred text measured first
  let cx = x;
  if (g.textAlign === 'center') {
    const w = [...text].reduce((a, ch) => a + g.measureText(ch).width + spacing, -spacing);
    cx = x - w / 2;
    g.textAlign = 'left';
  }
  for (const ch of text) {
    g.fillText(ch, cx, y);
    cx += g.measureText(ch).width + spacing;
  }
}

function fitFont(g: CanvasRenderingContext2D, font: (px: number) => string, text: string, maxW: number, px: number, spacingEm: number) {
  for (; px > 8; px -= 2) {
    g.font = font(px);
    const w = g.measureText(text).width + spacingEm * px * (text.length - 1);
    if (w <= maxW) return px;
  }
  return px;
}

async function main() {
  await Promise.all([
    document.fonts.load('800 100px Syne'),
    document.fonts.load('700 100px Syne'),
    document.fonts.load('600 100px "IBM Plex Mono"'),
  ]);
  const out: Record<string, HTMLCanvasElement> = {};

  // 1. the mark alone
  {
    const { c, g } = canvas(512, 512);
    mark(g, 24, 24, 464);
    out['mark'] = c;
  }
  // 2. word mark: ZS square + ZERO SPARSE (for the rear deck)
  {
    const { c, g } = canvas(2048, 320);
    mark(g, 16, 16, 288);
    g.fillStyle = WHITE;
    g.textAlign = 'left';
    g.textBaseline = 'middle';
    const px = fitFont(g, (p) => `800 ${p}px Syne`, 'ZERO SPARSE', 2048 - 360, 220, 0.12);
    g.font = `800 ${px}px Syne`;
    spaced(g, 'ZERO SPARSE', 352, 172, px * 0.12);
    out['wordmark'] = c;
  }
  // 3. the address (for the pod shoulders)
  {
    const { c, g } = canvas(2048, 224);
    g.fillStyle = WHITE;
    g.textAlign = 'left';
    g.textBaseline = 'middle';
    const px = fitFont(g, (p) => `800 ${p}px Syne`, 'ZEROSPARSE.COM', 2000, 180, 0.08);
    g.font = `800 ${px}px Syne`;
    spaced(g, 'ZEROSPARSE.COM', 24, 104, px * 0.08);
    g.fillStyle = BLUE;
    g.fillRect(24, 200, 2000, 14);
    out['url'] = c;
  }
  // 4. tag line in a box, as on the site (for the tail)
  {
    const { c, g } = canvas(2048, 256);
    roundRect(g, 12, 12, 2024, 232, 26);
    g.fillStyle = 'rgba(4, 8, 15, 0.85)';
    g.fill();
    g.lineWidth = 12;
    g.strokeStyle = BLUE;
    g.stroke();
    g.fillStyle = BLUE;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    const px = fitFont(g, (p) => `600 ${p}px "IBM Plex Mono"`, 'ARCADE & CODING', 1800, 150, 0.16);
    g.font = `600 ${px}px "IBM Plex Mono"`;
    spaced(g, 'ARCADE & CODING', 1024, 132, px * 0.16);
    out['tag'] = c;
  }

  if (new URLSearchParams(location.search).has('save')) {
    for (const [name, c] of Object.entries(out)) {
      await fetch(`/__shot?name=${name}&dir=skin`, { method: 'POST', body: c.toDataURL('image/png') });
    }
    document.title = 'saved';
  } else document.title = 'drawn';
}

main();
