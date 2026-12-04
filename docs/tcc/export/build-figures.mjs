import { writeFileSync, mkdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import opentype from "opentype.js";
import rough from "roughjs/bundled/rough.esm.js";
import { Resvg } from "@resvg/resvg-js";

const root = dirname(fileURLToPath(import.meta.url));
const fontPath = resolve(root, "node_modules/excalifont/fonts/Excalifont-Regular.ttf");
const outDir = resolve(root, "../figuras");
const font = opentype.loadSync(fontPath);
const family = font.names.fontFamily.en || "Excalifont";

const INK = "#1e1e1e";
const MUTED = "#343a40";
const BLUE = "#a5d8ff";
const GREEN = "#b2f2bb";
const ORANGE = "#ffd8a8";
const PURPLE = "#d0bfff";
const PINK = "#ffc9de";
const YELLOW = "#fff3bf";
const RED = "#ffc9c9";
const CYAN = "#99e9f2";
const TEAL = "#c3fae8";
const PAPER = "#fffefb";
// Width grows less than the type, so the same diagram prints with larger text
// inside the 15.5 cm column. Height follows the type size.
const SX = 1.34;
const SY = 1.78;
const SF = 1.82;

function xml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}

function measure(text, size) {
  return font.getAdvanceWidth(text, size * SF) / SX;
}

function breakWord(word, size, maxWidth) {
  if (measure(word, size) <= maxWidth) return [word];
  const parts = word.split(/(?<=[–—])/);
  if (parts.length < 2) return [word];
  const lines = [];
  let current = "";
  for (const part of parts) {
    if (current && measure(current + part, size) > maxWidth) {
      lines.push(current);
      current = part;
    } else {
      current += part;
    }
  }
  if (current) lines.push(current);
  return lines;
}

function wrap(text, size, maxWidth) {
  const words = String(text).split(/\s+/).filter(Boolean).flatMap((word) => breakWord(word, size, maxWidth));
  const lines = [];
  let line = "";
  for (const word of words) {
    const candidate = line ? `${line} ${word}` : word;
    if (measure(candidate, size) <= maxWidth) {
      line = candidate;
    } else {
      if (line) lines.push(line);
      line = word;
    }
  }
  if (line) lines.push(line);
  return lines;
}

function roundedPath(x, y, w, h, r) {
  const radius = Math.max(0, Math.min(r, w / 2, h / 2));
  return [
    `M ${x + radius} ${y}`,
    `H ${x + w - radius}`,
    `Q ${x + w} ${y} ${x + w} ${y + radius}`,
    `V ${y + h - radius}`,
    `Q ${x + w} ${y + h} ${x + w - radius} ${y + h}`,
    `H ${x + radius}`,
    `Q ${x} ${y + h} ${x} ${y + h - radius}`,
    `V ${y + radius}`,
    `Q ${x} ${y} ${x + radius} ${y}`,
    "Z",
  ].join(" ");
}

class Scene {
  constructor(w, h) {
    this.w = Math.ceil(w * SX);
    this.h = Math.ceil(h * SY);
    this.gen = rough.generator();
    this.chunks = [];
    this.seed = 7;
  }

  ensure(bottom) {
    const needed = Math.ceil(bottom * SY);
    if (needed > this.h) this.h = needed;
  }

  nextSeed() {
    this.seed += 1;
    return this.seed;
  }

  draw(drawable) {
    const paths = this.gen.toPaths(drawable);
    const dash = drawable.options?.strokeLineDash;
    const parts = paths.map((path) => {
      const dashed = dash && path.stroke !== "none" ? ` stroke-dasharray="${dash.join(" ")}"` : "";
      return `<path d="${path.d}" stroke="${path.stroke}" stroke-width="${path.strokeWidth}" fill="${path.fill}" stroke-linecap="round" stroke-linejoin="round"${dashed}/>`;
    });
    this.chunks.push(parts.join(""));
  }

  style(extra = {}) {
    const { strokeWidth = 2.15, strokeLineDash, ...rest } = extra;
    return {
      roughness: 1.05,
      bowing: 0.85,
      stroke: INK,
      fillStyle: "solid",
      seed: this.nextSeed(),
      ...rest,
      strokeWidth: strokeWidth * SX * 1.2,
      ...(strokeLineDash ? { strokeLineDash: strokeLineDash.map((n) => n * SX) } : {}),
    };
  }

  rounded(x, y, w, h, r, extra = {}) {
    this.draw(this.gen.path(roundedPath(x * SX, y * SY, w * SX, h * SY, r * SX), this.style(extra)));
  }

  ellipse(cx, cy, w, h, extra = {}) {
    this.draw(this.gen.ellipse(cx * SX, cy * SY, w * SX, h * SY, this.style(extra)));
  }

  line(x1, y1, x2, y2, extra = {}) {
    this.draw(this.gen.line(x1 * SX, y1 * SY, x2 * SX, y2 * SY, this.style({ fill: undefined, ...extra })));
  }

  polygon(points, extra = {}) {
    this.draw(this.gen.polygon(points.map(([x, y]) => [x * SX, y * SY]), this.style(extra)));
  }

  text(x, y, value, { size = 22, anchor = "start", fill = INK } = {}) {
    this.chunks.push(
      `<text x="${x * SX}" y="${y * SY}" font-family="${family}" font-size="${size * SF}" fill="${fill}" text-anchor="${anchor}">${xml(value)}</text>`,
    );
  }

  svg() {
    return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${this.w}" height="${this.h}" viewBox="0 0 ${this.w} ${this.h}">
  <rect width="100%" height="100%" fill="${PAPER}"/>
  ${this.chunks.join("\n")}
</svg>`;
  }
}

function card(s, x, y, w, h, label, fill, extra = {}) {
  const size = extra.size ?? 22;
  const source = Array.isArray(label) ? label : [label];
  const lines = source.flatMap((line) => wrap(line, size, w - 36)).filter(Boolean);
  const lh = size + 10;
  const needed = lines.length * lh + (extra.badge ? 28 : 20);
  if (lines.length && h < needed) h = needed;
  s.ensure(y + h + 8);
  s.rounded(x, y, w, h, extra.r ?? 14, {
    fill,
    strokeWidth: extra.strokeWidth ?? 2.2,
    roughness: extra.roughness ?? 1.05,
    strokeLineDash: extra.dash,
    fillStyle: extra.fillStyle ?? "solid",
    hachureGap: extra.hachureGap ?? 7,
    disableMultiStroke: Boolean(extra.dash),
    stroke: extra.stroke ?? INK,
  });
  let ty = y + (h - lines.length * lh) / 2 + size - 1;
  for (const line of lines) {
    s.text(x + w / 2, ty, line, { size, anchor: "middle", fill: extra.color ?? INK });
    ty += lh;
  }
  if (extra.badge) {
    badge(s, x + w / 2, y + h - 2, extra.badge, extra.badgeFill ?? "#fff", w - 8);
  }
  return { x, y, w, h, cx: x + w / 2, cy: y + h / 2, right: x + w, bottom: y + h };
}

function badge(s, cx, cy, label, fill, maxWidth = 320) {
  let size = 18;
  while (size > 13 && measure(label, size) + 18 > maxWidth) size -= 1;
  const w = measure(label, size) + 18;
  const h = 26;
  s.rounded(cx - w / 2, cy - h / 2, w, h, 8, {
    fill,
    strokeWidth: 1.6,
    roughness: 0.7,
  });
  s.text(cx, cy + 5, label, { size, anchor: "middle" });
}

function note(s, x, y, w, text, fill = PINK) {
  const size = 20;
  const lines = wrap(text, size, w - 36);
  const lh = size + 8;
  const h = 28 + lines.length * lh + 16;
  s.rounded(x, y, w, h, 8, { fill, roughness: 0.9, strokeWidth: 1.8 });
  const fold = 16;
  s.polygon(
    [
      [x + w - fold, y],
      [x + w, y + fold],
      [x + w - fold, y + fold],
    ],
    { fill: "#ffa8c5", strokeWidth: 1.4, roughness: 0.6 },
  );
  let ty = y + 32;
  for (const line of lines) {
    s.text(x + 16, ty, line, { size, anchor: "start" });
    ty += lh;
  }
  s.ensure(y + h + 8);
  return h;
}

function frame(s, x, y, w, h, title, color = "#364fc7", titleAt = 16) {
  s.rounded(x, y, w, h, 18, {
    fill: "#fffdf6",
    stroke: color,
    strokeWidth: 2.1,
    roughness: 0.65,
    strokeLineDash: [10, 7],
    disableMultiStroke: true,
  });
  if (title) {
    const size = 20;
    const tw = measure(title, size) + 22;
    s.rounded(x + titleAt, y - 14, tw, 28, 7, {
      fill: "#edf2ff",
      stroke: color,
      strokeWidth: 1.7,
      roughness: 0.55,
    });
    s.text(x + titleAt + tw / 2, y + 6, title, { size, anchor: "middle" });
  }
}

function banner(s, x, y, w, h, text) {
  const size = 20;
  const lines = wrap(text, size, w - 40);
  const lh = size + 8;
  const needed = lines.length * lh + 28;
  if (h < needed) h = needed;
  s.rounded(x, y, w, h, 14, {
    fill: "#fff",
    stroke: "#868e96",
    strokeWidth: 1.8,
    roughness: 0.55,
    strokeLineDash: [8, 6],
    disableMultiStroke: true,
  });
  let ty = y + (h - lines.length * lh) / 2 + size * 0.8;
  for (const line of lines) {
    s.text(x + 18, ty, line, { size, anchor: "start", fill: MUTED });
    ty += lh;
  }
  s.ensure(y + h + 8);
}

function arrow(s, x1, y1, x2, y2, { color = INK, label = "", size = 18, labelWidth = 140 } = {}) {
  const ang = Math.atan2(y2 - y1, x2 - x1);
  const head = 13;
  const xh = x2 - Math.cos(ang) * (head - 2);
  const yh = y2 - Math.sin(ang) * (head - 2);
  s.line(x1, y1, xh, yh, { stroke: color, strokeWidth: 2.1, roughness: 0.9 });
  const a1 = ang + Math.PI * 0.84;
  const a2 = ang - Math.PI * 0.84;
  s.polygon(
    [
      [x2, y2],
      [x2 + head * Math.cos(a1), y2 + head * Math.sin(a1)],
      [x2 + head * Math.cos(a2), y2 + head * Math.sin(a2)],
    ],
    { fill: color, stroke: color, strokeWidth: 1.2, roughness: 0.55 },
  );
  if (label) {
    const mx = (x1 + x2) / 2;
    const my = (y1 + y2) / 2;
    const ox = Math.cos(ang + Math.PI / 2) * 16;
    const oy = Math.sin(ang + Math.PI / 2) * 16;
    const lines = wrap(label, size, labelWidth);
    const lh = size + 2;
    const tw = Math.max(...lines.map((line) => measure(line, size)));
    const blockH = lines.length * lh + 8;
    s.rounded(mx + ox - tw / 2 - 8, my + oy - blockH / 2, tw + 16, blockH, 6, {
      fill: PAPER,
      stroke: PAPER,
      strokeWidth: 0.4,
      roughness: 0.2,
    });
    lines.forEach((line, index) => {
      s.text(mx + ox, my + oy - blockH / 2 + size + index * lh, line, { size, anchor: "middle", fill: MUTED });
    });
  }
}

function polyArrow(s, points, options = {}) {
  for (let i = 0; i < points.length - 2; i += 1) {
    s.line(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1], {
      stroke: options.color ?? INK,
      strokeWidth: 2.1,
      roughness: 0.85,
    });
  }
  const a = points[points.length - 2];
  const b = points[points.length - 1];
  arrow(s, a[0], a[1], b[0], b[1], options);
}

function legend(s, x, y, w, items) {
  const cols = 2;
  const size = 18;
  const colW = w / cols - 78;
  const wrapped = items.map((item) => wrap(item.label, size, colW));
  const rowCount = Math.ceil(items.length / cols);
  const rowHeights = [];
  for (let row = 0; row < rowCount; row += 1) {
    const left = wrapped[row * 2]?.length ?? 1;
    const right = wrapped[row * 2 + 1]?.length ?? 1;
    rowHeights.push(Math.max(left, right, 1) * (size + 6) + 12);
  }
  const h = 40 + rowHeights.reduce((sum, value) => sum + value, 0);
  s.rounded(x, y, w, h, 12, {
    fill: "#fff",
    stroke: "#495057",
    strokeWidth: 1.7,
    roughness: 0.5,
    strokeLineDash: [7, 6],
    disableMultiStroke: true,
  });
  s.text(x + 16, y + 26, "Legenda", { size: 18, anchor: "start", fill: MUTED });
  let cursor = y + 46;
  for (let row = 0; row < rowCount; row += 1) {
    for (let col = 0; col < cols; col += 1) {
      const index = row * cols + col;
      const item = items[index];
      if (!item) continue;
      const ix = x + 18 + col * (w / cols);
      const iy = cursor;
      if (item.kind === "line") {
        s.line(ix, iy + 8, ix + 28, iy + 8, { stroke: item.fill, strokeWidth: 2.6, roughness: 0.4 });
      } else {
        s.rounded(ix, iy, 26, 18, 4, { fill: item.fill, strokeWidth: 1.4, roughness: 0.45 });
      }
      wrapped[index].forEach((line, lineIndex) => {
        s.text(ix + 38, iy + 16 + lineIndex * (size + 6), line, { size, anchor: "start" });
      });
    }
    cursor += rowHeights[row];
  }
  s.ensure(y + h + 20);
  return h;
}

function render(name, scene) {
  const svg = scene.svg();
  const pngPath = resolve(outDir, `${name}.png`);
  const svgPath = resolve(outDir, `${name}.svg`);
  writeFileSync(svgPath, svg);
  const resvg = new Resvg(svg, {
    font: {
      fontFiles: [fontPath],
      loadSystemFonts: false,
      defaultFontFamily: family,
    },
    background: PAPER,
    fitTo: { mode: "width", value: scene.w * 2 },
  });
  writeFileSync(pngPath, resvg.render().asPng());
  console.log(`${name} ${scene.w}x${scene.h} family=${family}`);
}

function figura1() {
  const s = new Scene(1360, 1120);
  banner(s, 36, 28, 620, 96, "Tarefa: levar a tabela SIDRA 5457 até a consulta e a tela, com um único contrato de dados.");
  banner(s, 676, 28, 648, 96, "Recorte: o ETL processa o Sudeste. Agrupamento, predição e chat ficam nos 853 municípios de Minas Gerais.");

  const csv = card(s, 48, 180, 230, 96, ["CSV wide", "SIDRA 5457"], BLUE, { badge: "fonte única", badgeFill: YELLOW });
  const etl = card(s, 440, 180, 200, 96, "ETL", ORANGE, { badge: "Pandas / Polars", badgeFill: "#fff" });
  const store = card(s, 760, 168, 270, 120, ["Parquet e", "PostgreSQL 16"], GREEN, { badge: "pgvector", badgeFill: CYAN });
  arrow(s, csv.right + 6, csv.cy, etl.x - 6, etl.cy, { label: "extrai blocos" });
  arrow(s, etl.right + 6, etl.cy, store.x - 6, store.cy, { label: "persiste" });

  const feat = card(s, 70, 430, 250, 110, ["features", "perfil e lags"], PURPLE, { badge: "9.972 linhas", badgeFill: "#fff" });
  const ml = card(s, 430, 420, 310, 130, ["agrupamento", "e predição"], ORANGE, { badge: "somente MG", badgeFill: YELLOW });
  const query = card(s, 860, 420, 280, 130, ["consulta", "estruturada"], BLUE, { badge: "SQL fechado", badgeFill: GREEN });
  polyArrow(s, [[store.cx, store.bottom + 8], [store.cx, 390], [feat.cx, 390], [feat.cx, feat.y - 6]], { label: "mesmo painel" });
  arrow(s, feat.right + 6, feat.cy, ml.x - 6, ml.cy);
  arrow(s, ml.right + 6, ml.cy, query.x - 6, query.cy, { label: "resultados" });

  const doc = card(s, 980, 640, 300, 100, ["ramo documental", "glossário e perfil"], PINK);
  const ui = card(s, 400, 780, 380, 110, "Streamlit", CYAN, { badge: "não recalcula", badgeFill: YELLOW });
  arrow(s, query.cx, query.bottom + 8, doc.cx, doc.y - 6, { label: "sem ferramenta", color: "#9c36b5" });
  s.line(query.x + 28, query.bottom + 6, query.x + 28, ui.cy, {
    stroke: INK,
    strokeWidth: 2.1,
    roughness: 0.8,
  });
  arrow(s, query.x + 28, ui.cy, ui.right + 8, ui.cy);
  s.text(ui.right - 8, ui.y - 22, "número citado", { size: 16, anchor: "end", fill: MUTED });
  arrow(s, ml.cx, ml.bottom + 8, ui.cx, ui.y - 6, { label: "tabelas prontas" });

  note(s, 48, 620, 330, "O café total já agrega arábica e canephora. Somar as três séries contaria a lavoura duas vezes.");
  const interfaceNote = note(s, 48, 820, 340, "A interface lê as tabelas do ETL, do agrupamento, da predição e da consulta. Ela não reajusta modelos.");
  note(s, 1055, 180, 270, "O índice HNSW fica no PostgreSQL e serve só ao ramo documental.");

  legend(s, 36, Math.max(1000, 820 + interfaceNote + 28), 1288, [
    { fill: BLUE, label: "Fonte ou consulta" },
    { fill: ORANGE, label: "Processamento" },
    { fill: GREEN, label: "Persistência" },
    { fill: PURPLE, label: "Features" },
    { fill: CYAN, label: "Interface" },
    { fill: PINK, label: "Anotação ou ramo textual" },
  ]);
  return s;
}

function figura2() {
  const s = new Scene(1360, 1160);
  banner(s, 36, 24, 640, 88, "Tarefa: transformar o CSV wide em painel município–ano–cultura.");
  banner(s, 696, 24, 628, 88, "Conta: 1.662 municípios × 6 culturas × 26 anos = 259.272 linhas.");

  const wide = card(s, 480, 150, 400, 90, ["CSV wide", "blocos Variável -"], BLUE);
  const longo = card(s, 470, 310, 420, 90, ["painel longo", "município–ano–cultura"], PURPLE);
  arrow(s, wide.cx, wide.bottom + 4, longo.cx, longo.y - 4, { label: "derrete os blocos" });

  const zero = card(s, 48, 480, 280, 100, ["menos vira 0,0", "zero absoluto"], GREEN);
  const na1 = card(s, 390, 480, 300, 100, [".. vira nulo", "não se aplica"], YELLOW);
  const na2 = card(s, 750, 480, 320, 100, ["... vira nulo", "não disponível"], ORANGE);
  arrow(s, longo.x + 70, longo.bottom + 4, zero.cx, zero.y - 4);
  arrow(s, longo.cx, longo.bottom + 4, na1.cx, na1.y - 4);
  arrow(s, longo.right - 70, longo.bottom + 4, na2.cx, na2.y - 4);

  const filtro = card(s, 250, 680, 520, 100, ["filtro regional: Sudeste", "MG, SP, RJ e ES"], ORANGE, { badge: "determinístico", badgeFill: YELLOW });
  arrow(s, zero.cx, zero.bottom + 4, filtro.x + 80, filtro.y - 4);
  arrow(s, na1.cx, na1.bottom + 4, filtro.cx, filtro.y - 4);
  arrow(s, na2.cx, na2.bottom + 4, filtro.right - 80, filtro.y - 4);

  const out = card(s, 860, 680, 450, 100, ["Parquet", "259.272 linhas"], GREEN, { badge: "chave única", badgeFill: CYAN });
  arrow(s, filtro.right + 4, filtro.cy, out.x - 4, out.cy, { label: "grava" });

  note(s, 48, 830, 420, "O símbolo X, valor inibido pelo SIDRA, não entra no mapa de sentinelas desta execução.");
  note(s, 490, 830, 420, "O extrato tem 1.662 municípios, seis a menos que a malha regional de 1.668. A diferença segue sem auditoria.");
  note(s, 930, 830, 390, "O painel do Sudeste não é o recorte analítico. Minas Gerais entra com 853 municípios.");

  legend(s, 36, 990, 1288, [
    { fill: GREEN, label: "Zero absoluto preservado como 0,0" },
    { fill: YELLOW, label: "Não se aplica, vira nulo" },
    { fill: ORANGE, label: "Não disponível ou filtro" },
    { fill: BLUE, label: "Entrada wide" },
    { fill: PURPLE, label: "Painel normalizado" },
    { fill: PINK, label: "Limitação anotada" },
  ]);
  return s;
}

function figura3() {
  const s = new Scene(1360, 1220);
  banner(s, 36, 24, 640, 100, "Tarefa: resumir a série 2000–2025 de cada par município–cultura.");
  banner(s, 696, 24, 628, 100, "A partição principal usa as seis colunas. A sensibilidade fica só com as três relativas.");

  const serie = card(s, 40, 250, 230, 150, ["série anual", "2000–2025"], BLUE);
  const relativas = [
    ["produtividade média", "média do rendimento"],
    ["CAGR", "exp(β) − 1"],
    ["CV", "σ / μ da produção"],
  ];
  const escala = [
    ["área média", "média da área plantada"],
    ["valor médio", "R$ 1.000 correntes"],
    ["volatilidade", "desvio da produção"],
  ];
  const relBoxes = relativas.map((lines, i) =>
    card(s, 380, 168 + i * 120, 250, 100, lines, PURPLE, { size: 20 }),
  );
  const escBoxes = escala.map((lines, i) =>
    card(s, 380, 560 + i * 120, 250, 100, lines, ORANGE, { size: 20 }),
  );
  arrow(s, serie.right + 4, serie.y + 36, relBoxes[0].x - 6, relBoxes[0].cy);
  arrow(s, serie.right + 4, serie.cy, relBoxes[1].x - 6, relBoxes[1].cy, { label: "calcula" });
  arrow(s, serie.right + 4, serie.bottom - 28, relBoxes[2].x - 6, relBoxes[2].cy);
  s.line(serie.cx, serie.bottom + 6, serie.cx, escBoxes[2].cy, {
    stroke: INK,
    strokeWidth: 2.1,
    roughness: 0.7,
  });
  for (const box of escBoxes) {
    arrow(s, serie.cx, box.cy, box.x - 6, box.cy);
  }

  frame(s, 700, 160, 620, 360, "Partição principal", "#2b8a3e");
  card(s, 740, 220, 540, 110, ["seis colunas", "grava a partição usada na tela"], GREEN, { size: 22 });
  note(s, 740, 360, 540, "Área, valor nominal e volatilidade em toneladas puxam a separação para a escala. O valor não foi deflacionado.");
  const railX = 648;
  s.line(railX, relBoxes[0].cy, railX, escBoxes[2].cy, { stroke: "#2b8a3e", strokeWidth: 2.3, roughness: 0.45 });
  for (const box of [...relBoxes, ...escBoxes]) {
    s.line(box.right + 2, box.cy, railX, box.cy, { stroke: "#2b8a3e", strokeWidth: 2, roughness: 0.4 });
  }
  arrow(s, railX, relBoxes[0].cy, 734, 275, { color: "#2b8a3e", label: "as seis" });

  frame(s, 700, 560, 620, 340, "Teste de sensibilidade", "#e67700", 210);
  const sensCard = card(s, 740, 620, 540, 100, ["só produtividade, CAGR e CV", "não grava em clusters"], YELLOW, { size: 20 });
  note(s, 740, 750, 540, "Área, valor e volatilidade saem desta matriz. O teste não substitui a partição principal.");
  arrow(s, relBoxes[2].right + 4, relBoxes[2].cy, sensCard.x - 6, sensCard.cy, { color: "#e67700", label: "só as três" });

  note(s, 40, 930, 620, "Estas features de perfil não entram na matriz de predição. Os lags temporais seguem outro caminho, no módulo de predição.");

  legend(s, 36, 1060, 1288, [
    { fill: PURPLE, label: "Feature relativa, permanece na sensibilidade" },
    { fill: ORANGE, label: "Feature de escala, sai na sensibilidade" },
    { fill: GREEN, label: "Partição principal, seis colunas" },
    { fill: YELLOW, label: "Sensibilidade, três colunas, sem gravar" },
    { kind: "line", fill: "#2b8a3e", label: "Entra na partição principal" },
    { kind: "line", fill: "#e67700", label: "Entra só na sensibilidade" },
  ]);
  return s;
}

function figura4() {
  const s = new Scene(1360, 1240);
  banner(s, 36, 24, 640, 96, "Tarefa: segmentar municípios mineiros, cultura a cultura, e escolher o que a tela mostra.");
  banner(s, 696, 24, 628, 96, "A silhueta é in-sample. A inércia fica no relatório e não escolhe o K.");

  const matriz = card(s, 40, 170, 280, 110, ["matriz de MG", "par município–cultura"], BLUE, { badge: "853 no teto", badgeFill: YELLOW });
  const drop = card(s, 390, 170, 280, 110, ["exclui perfil", "incompleto"], YELLOW);
  const scaler = card(s, 720, 170, 310, 110, "StandardScaler", PURPLE);
  arrow(s, matriz.right + 4, matriz.cy, drop.x - 4, drop.cy);
  arrow(s, drop.right + 4, drop.cy, scaler.x - 4, scaler.cy);

  frame(s, 36, 340, 760, 430, "Partição principal — grava em clusters", "#1864ab");
  const km = card(s, 70, 400, 320, 120, ["K-Means", "K de 2 a 10", "maior silhueta"], BLUE, { size: 20 });
  const db = card(s, 430, 400, 320, 120, ["DBSCAN", "grade de eps", "e min_samples"], ORANGE, { size: 20 });
  const noise = card(s, 430, 560, 320, 90, ["descarta se o ruído", "passa de 15%"], RED, { size: 20 });
  const metrics = card(s, 180, 680, 420, 60, "Silhouette, Davies-Bouldin, Calinski-Harabasz, PC1", TEAL, { size: 16 });
  arrow(s, scaler.x + 40, scaler.bottom + 4, km.cx, km.y - 4);
  arrow(s, scaler.right - 20, scaler.bottom + 4, db.cx, db.y - 4);
  arrow(s, db.cx, db.bottom + 4, noise.cx, noise.y - 4);
  arrow(s, km.cx, km.bottom + 4, metrics.x + 80, metrics.y - 4);
  arrow(s, noise.cx, noise.bottom + 4, metrics.right - 40, metrics.y - 4);

  const table = card(s, 840, 400, 470, 110, ["tabela clusters", "grava K-Means e DBSCAN"], GREEN);
  const tela = card(s, 840, 580, 470, 110, ["tela na partição", "K-Means"], CYAN, { badge: "operacional", badgeFill: YELLOW });
  arrow(s, metrics.right + 4, metrics.cy, table.x - 4, table.bottom - 16);
  arrow(s, table.cx, table.bottom + 4, tela.cx, tela.y - 4, { label: "a tela usa o K-Means" });

  frame(s, 36, 830, 1288, 220, "Sensibilidade — não grava em clusters", "#e67700");
  const sens = card(s, 70, 890, 360, 110, ["produtividade,", "CAGR e CV"], YELLOW, { size: 20 });
  const sensK = card(s, 500, 890, 340, 110, ["K pela maior", "silhueta de 2 a 10"], ORANGE, { size: 20 });
  const sensOut = card(s, 910, 890, 370, 110, ["relatório apenas", "fora da tabela clusters"], RED, { size: 20, fillStyle: "hachure", hachureGap: 6 });
  arrow(s, sens.right + 4, sens.cy, sensK.x - 4, sensK.cy);
  arrow(s, sensK.right + 4, sensK.cy, sensOut.x - 4, sensOut.cy);

  note(s, 1040, 160, 280, "O limite de 15% de ruído é operacional: preserva ao menos 85% da amostra. Não é um limiar universal.");

  legend(s, 36, 1100, 1288, [
    { fill: BLUE, label: "K-Means, partição da tela" },
    { fill: ORANGE, label: "DBSCAN, contraste de densidade" },
    { fill: RED, label: "Descarte ou resultado que não grava" },
    { fill: GREEN, label: "Tabela clusters da execução principal" },
    { fill: CYAN, label: "O que a interface mostra" },
    { fill: YELLOW, label: "Filtro ou teste de sensibilidade" },
  ]);
  return s;
}

function figura5() {
  const s = new Scene(1360, 1180);
  banner(s, 36, 24, 640, 96, "Dois caminhos. O número citado é o principal. O documental responde glossário e perfil.");
  banner(s, 696, 24, 628, 96, "O modelo de linguagem não escreve SQL. Sem chave de API, o número da ferramenta ainda aparece.");

  const frase = card(s, 40, 190, 200, 90, "frase", BLUE);
  const parser = card(s, 370, 180, 230, 110, ["parser", "de regras"], ORANGE);

  frame(s, 620, 150, 700, 520, "Caminho do número citado", "#1864ab");
  const recusa = card(s, 660, 210, 280, 90, ["recusa", "clima, preço, outro estado"], RED, { size: 18 });
  const esclarece = card(s, 980, 210, 300, 90, ["esclarecimento", "faltou município, cultura ou ano"], YELLOW, { size: 18 });
  const sql = card(s, 760, 360, 360, 100, ["ferramenta SQL", "parâmetros fechados"], GREEN, { size: 20 });
  const numero = card(s, 760, 510, 360, 90, "número citado", CYAN, { size: 22 });
  arrow(s, frase.right + 4, frase.cy, parser.x - 4, parser.cy, { label: "intenção" });
  arrow(s, parser.right + 4, parser.y + 28, recusa.x - 4, recusa.cy, { color: "#c92a2a" });
  arrow(s, parser.right + 4, parser.y + 70, esclarece.x - 4, esclarece.cy, { color: "#e67700" });
  arrow(s, parser.right + 4, parser.bottom - 10, sql.x - 4, sql.cy, { color: "#2b8a3e", label: "catálogo" });
  arrow(s, sql.cx, sql.bottom + 4, numero.cx, numero.y - 4, { label: "fato devolvido" });

  frame(s, 36, 720, 1288, 280, "Ramo documental — não calcula tonelada", "#9c36b5", 560);
  const texto = card(s, 60, 790, 280, 110, ["texto analítico", "por município e cultura"], PINK, { size: 18 });
  const emb = card(s, 370, 790, 330, 120, ["embedding", "text-embedding-3-small"], PURPLE, { size: 16 });
  const idx = card(s, 720, 790, 280, 110, ["documentos_rag", "índice HNSW"], GREEN, { size: 18 });
  const resp = card(s, 1050, 790, 240, 110, ["trechos para", "glossário e perfil"], CYAN, { size: 18 });
  arrow(s, texto.right + 4, texto.cy, emb.x - 4, emb.cy);
  arrow(s, emb.right + 4, emb.cy, idx.x - 4, idx.cy);
  arrow(s, idx.right + 4, idx.cy, resp.x - 4, resp.cy);
  polyArrow(s, [[parser.cx, parser.bottom + 4], [parser.cx, 760], [resp.cx, 760], [resp.cx, resp.y - 4]], {
    color: "#9c36b5",
    label: "glossário ou perfil",
  });

  legend(s, 36, 1040, 1288, [
    { fill: RED, label: "Recusa: clima, preço, outro estado, ano fora" },
    { fill: YELLOW, label: "Esclarecimento: falta um dado da pergunta" },
    { fill: GREEN, label: "Ferramenta SQL ou índice" },
    { fill: CYAN, label: "Número ou trecho devolvido" },
    { fill: PINK, label: "Documento analítico" },
    { kind: "line", fill: "#9c36b5", label: "Ramo documental, sem cálculo" },
  ]);
  return s;
}

function figura6() {
  const s = new Scene(1480, 860);
  banner(s, 36, 24, 700, 88, "Sequência obrigatória, do dado bruto à interface. O detalhe de cada comando está no Apêndice A.");
  banner(s, 756, 24, 688, 88, "Antes de reexecutar, registre git rev-parse HEAD. Um processamento novo gera outro run_id.");

  const steps = [
    {
      n: "1",
      title: "Infraestrutura",
      fill: BLUE,
      lines: ["python --version", "pip install -r requirements.txt", "docker compose up -d", "alembic upgrade head"],
    },
    {
      n: "2",
      title: "ETL e carga",
      fill: ORANGE,
      lines: ["python -m etl.pipeline", "python -m db.loaders", "esperado: 259.272 linhas", "1.662 municípios, 6 culturas"],
    },
    {
      n: "3",
      title: "Análise",
      fill: PURPLE,
      lines: ["python -m ml.features", "python -m ml.clustering", "python -m ml.prediction", "RANDOM_STATE = 42"],
    },
    {
      n: "4",
      title: "Consulta e tela",
      fill: CYAN,
      lines: ["python -m rag.pipeline", "streamlit run app/main.py", "chat só em Minas Gerais", "anos 2000–2025"],
    },
  ];
  const boxes = steps.map((step, i) => {
    const x = 40 + i * 360;
    const y = 180;
    const wrapped = step.lines.flatMap((line) => wrap(line, 18, 290));
    const h = 132 + wrapped.length * 34;
    const box = card(s, x, y, 330, h, "", step.fill, { r: 16 });
    s.ellipse(x + 42, y + 48, 52, 52, { fill: "#fff", strokeWidth: 2, roughness: 0.7 });
    s.text(x + 42, y + 56, step.n, { size: 26, anchor: "middle" });
    s.text(x + 84, y + 56, step.title, { size: 20, anchor: "start" });
    wrapped.forEach((line, lineIndex) => {
      s.text(x + 22, y + 116 + lineIndex * 34, line, { size: 18, anchor: "start" });
    });
    return box;
  });
  for (let i = 0; i < boxes.length - 1; i += 1) {
    arrow(s, boxes[i].right + 4, boxes[i].cy, boxes[i + 1].x - 4, boxes[i + 1].cy);
  }

  const below = Math.max(...boxes.map((box) => box.bottom)) + 28;
  const noteH = Math.max(
    note(s, 40, below, 680, "O Capítulo 5 lê os report.json arquivados. Uma reexecução pode mudar o run_id e não substitui aqueles números."),
    note(s, 760, below, 680, "Há checkpoints CP0 a CP8. Não existe CP7. O agrupamento citado é o results-v5; a predição citada é o results-v6."),
  );
  legend(s, 36, below + noteH + 24, 1408, [
    { fill: BLUE, label: "Ambiente e migrações" },
    { fill: ORANGE, label: "Dado bruto até o banco" },
    { fill: PURPLE, label: "Features, grupos e previsão" },
    { fill: CYAN, label: "Documentos e interface" },
    { fill: PINK, label: "Cuidado de reprodução" },
    { kind: "line", fill: INK, label: "A ordem dos passos não se inverte" },
  ]);
  return s;
}

function figura7() {
  const s = new Scene(1400, 1240);
  banner(s, 36, 24, 660, 100, "Protocolo de H2. A escolha olha o RMSE de validação. A comparação no teste olha o MAE.");
  banner(s, 716, 24, 648, 100, "O RMSE de 2020–2025 não vota. A avaliação principal é one-step, com lags observados.");

  const timeline = [
    { x: 48, w: 430, fill: ORANGE, title: "Ajuste da seleção", sub: "anos até 2017" },
    { x: 490, w: 420, fill: YELLOW, title: "Validação", sub: "2018–2019, menor RMSE" },
    { x: 922, w: 430, fill: GREEN, title: "Teste", sub: "2020–2025, lags reais" },
  ];
  for (const block of timeline) {
    card(s, block.x, 160, block.w, 100, [block.title, block.sub], block.fill, { size: 22 });
  }
  arrow(s, 478, 210, 490, 210);
  arrow(s, 910, 210, 922, 210);

  frame(s, 36, 310, 860, 430, "Candidatos supervisionados de H2", "#1864ab");
  const linear = card(s, 70, 370, 240, 80, "Regressão linear", BLUE, { size: 20 });
  const ridge = card(s, 340, 370, 240, 80, "Ridge", BLUE, { size: 20, badge: "α 0,1 a 100", badgeFill: "#fff" });
  const xgb = card(s, 610, 370, 250, 80, "XGBoost", ORANGE, { size: 20, badge: "profundidade 2 a 5", badgeFill: "#fff" });
  const chosen = card(s, 220, 530, 480, 110, ["modelo supervisionado escolhido", "pelo menor RMSE de validação"], CYAN, { size: 20 });
  arrow(s, linear.cx, linear.bottom + 4, chosen.x + 80, chosen.y - 4);
  arrow(s, ridge.cx, ridge.bottom + 4, chosen.cx, chosen.y - 4);
  arrow(s, xgb.cx, xgb.bottom + 4, chosen.right - 80, chosen.y - 4);

  frame(s, 920, 310, 444, 430, "Baseline e exploração", "#e67700");
  card(s, 950, 370, 384, 100, ["Persistência", "repete o ano anterior"], GREEN, { size: 20 });
  card(s, 950, 500, 384, 110, ["linear_within", "exploração, alvo descentrado"], RED, {
    size: 20,
    fillStyle: "hachure",
    hachureGap: 6,
  });
  note(s, 950, 630, 384, "O artefato best_model pode escolher a persistência. Foi o caso de milho e canephora.");

  const refit = card(s, 180, 880, 520, 100, ["previsão do teste", "reajuste com anos até 2019"], PURPLE, { size: 22 });
  const compare = card(s, 780, 880, 500, 100, ["compara o MAE do escolhido", "com o MAE da persistência"], YELLOW, { size: 20 });
  arrow(s, chosen.cx, chosen.bottom + 4, refit.cx, refit.y - 4, { label: "depois da escolha" });
  arrow(s, refit.right + 4, refit.cy, compare.x - 4, compare.cy);

  note(s, 48, 1020, 640, "One-step: em cada ano do teste, os lags vêm da história real. Isso não é uma trajetória de seis anos feita em 2019.");
  note(s, 720, 1020, 630, "O multi-step congela área e rendimento no último ano de treino. É diagnóstico e não substitui a Tabela 7.");

  legend(s, 36, 1180, 1328, [
    { fill: ORANGE, label: "Janela usada para ajustar a nota de seleção" },
    { fill: YELLOW, label: "Validação ou comparação de MAE" },
    { fill: GREEN, label: "Teste, ou baseline de persistência" },
    { fill: CYAN, label: "Modelo supervisionado escolhido para H2" },
    { fill: PURPLE, label: "Reajuste que produz a previsão do teste" },
    { fill: RED, label: "Exploração excluída de H2" },
  ]);
  return s;
}

function figura8() {
  const s = new Scene(1360, 1280);
  banner(s, 36, 24, 640, 88, "Sequência do número citado. O número da ferramenta sai antes de qualquer narrativa.");
  banner(s, 696, 24, 628, 88, "Se a frase do modelo traz número ausente na ferramenta, a narrativa cai e o número fica.");

  const actors = [
    { x: 70, label: "Frase", fill: BLUE },
    { x: 390, label: "Parser", fill: ORANGE },
    { x: 710, label: "Ferramenta SQL", fill: GREEN },
    { x: 1060, label: "Modelo", fill: PURPLE },
  ];
  for (const actor of actors) {
    card(s, actor.x, 176, 230, 70, actor.label, actor.fill, { size: 22 });
  }
  const life = actors.map((actor) => actor.x + 115);

  frame(s, 40, 270, 620, 150, "alt  fora do escopo", "#c92a2a");
  frame(s, 40, 440, 620, 140, "alt  pergunta incompleta", "#e67700");
  frame(s, 40, 600, 1280, 480, "senão  catálogo fechado", "#2b8a3e");
  frame(s, 80, 790, 1200, 250, "opt  somente com chave de API", "#9c36b5");
  for (const x of life) {
    s.line(x, 252, x, 1110, {
      stroke: "#868e96",
      strokeWidth: 1.6,
      roughness: 0.4,
      strokeLineDash: [5, 8],
      disableMultiStroke: true,
    });
  }

  arrow(s, life[0], 330, life[1], 330, { label: "fora do escopo", color: "#c92a2a" });
  arrow(s, life[1], 380, life[0], 380, { label: "recusa", color: "#c92a2a" });
  arrow(s, life[1], 520, life[0], 520, { label: "esclarecimento", color: "#e67700" });
  arrow(s, life[1], 670, life[2], 670, { label: "SQL com parâmetros", color: "#2b8a3e" });
  arrow(s, life[2], 730, life[0], 730, { label: "número citado, sempre", color: "#2b8a3e" });
  arrow(s, life[2], 860, life[3], 860, { label: "fatos já devolvidos", color: "#9c36b5" });
  arrow(s, life[3], 900, life[0], 900, { label: "narrativa, se os números batem", color: "#2b8a3e", labelWidth: 240 });
  arrow(s, life[3], 1005, life[0], 1005, { label: "senão, narrativa omitida", color: "#c92a2a", labelWidth: 240 });

  legend(s, 36, 1120, 1288, [
    { fill: BLUE, label: "Pergunta e resposta vistas na tela" },
    { fill: ORANGE, label: "Regras, sem geração de SQL" },
    { fill: GREEN, label: "Número calculado pela ferramenta" },
    { fill: PURPLE, label: "Narrativa opcional do modelo" },
    { kind: "line", fill: "#c92a2a", label: "Recusa ou narrativa descartada" },
    { kind: "line", fill: "#2b8a3e", label: "Caminho que preserva o número" },
  ]);
  return s;
}

function figura9() {
  const s = new Scene(1400, 980);
  banner(s, 36, 24, 660, 88, "Cada hipótese tem uma medida própria. As três usam o mesmo painel, com critérios diferentes.");
  banner(s, 716, 24, 648, 88, "Nenhuma hipótese foi plenamente confirmada neste recorte da PAM.");

  const cols = [
    {
      x: 40,
      fill: RED,
      h: "H1",
      title: "Perfis além da escala",
      measure: "Partição principal com seis colunas e teste sem área, valor e volatilidade.",
      verdict: "Não confirmada",
      detail: "A escala domina. Sem as variáveis absolutas, a separação cai ou resta um município de CAGR extremo.",
    },
    {
      x: 480,
      fill: RED,
      h: "H2",
      title: "Melhor que o ano anterior",
      measure: "Modelo supervisionado escolhido na validação contra a persistência, em MAE, no teste one-step.",
      verdict: "Não confirmada",
      detail: "Nas seis culturas a persistência tem MAE menor. RMSE melhor em parte das culturas não muda o veredito.",
    },
    {
      x: 920,
      fill: YELLOW,
      h: "H3",
      title: "Número rastreável à tabela",
      measure: "Catálogo fechado: acordo da intenção e da ferramenta com o gabarito interno.",
      verdict: "Parcialmente sustentada",
      detail: "O número citado coincide com a ferramenta. Há 0 frases externas, então a generalização segue aberta.",
    },
  ];
  for (const col of cols) {
    frame(s, col.x, 150, 420, 620, col.h, col.fill === RED ? "#c92a2a" : "#e67700");
    card(s, col.x + 24, 190, 372, 90, col.title, col.fill, { size: 22 });
    s.text(col.x + 40, 320, "Medida", { size: 16, anchor: "start", fill: MUTED });
    wrap(col.measure, 18, 360).forEach((line, index) => {
      s.text(col.x + 40, 348 + index * 26, line, { size: 18, anchor: "start" });
    });
    card(s, col.x + 24, 470, 372, 80, col.verdict, col.fill, { size: 22 });
    wrap(col.detail, 17, 360).forEach((line, index) => {
      s.text(col.x + 40, 590 + index * 24, line, { size: 17, anchor: "start" });
    });
  }

  legend(s, 36, 820, 1328, [
    { fill: RED, label: "Não confirmada no recorte medido" },
    { fill: YELLOW, label: "Sustentada só no catálogo fechado" },
    { fill: GREEN, label: "Plenamente confirmada — não ocorreu" },
    { fill: PINK, label: "Anotação de leitura" },
    { kind: "line", fill: "#c92a2a", label: "H1 e H2" },
    { kind: "line", fill: "#e67700", label: "H3" },
  ]);
  return s;
}

mkdirSync(outDir, { recursive: true });
const figures = [
  ["figura-01", figura1],
  ["figura-02", figura2],
  ["figura-03", figura3],
  ["figura-04", figura4],
  ["figura-05", figura5],
  ["figura-06", figura6],
  ["figura-07", figura7],
  ["figura-08", figura8],
  ["figura-09", figura9],
];
for (const [name, build] of figures) {
  render(name, build());
}
