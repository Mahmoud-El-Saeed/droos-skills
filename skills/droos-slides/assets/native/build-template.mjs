// build-template.mjs — fixed native slide components for droos-slides.
// The agent never hand-places coordinates per deck: build_native.mjs
// feeds outline slides + design-lock tokens into these components.
// Choreography (presenter-paced, from real playback in Google Slides /
// OnlyOffice): header arrives with the slide (withPrevious), each
// content block is its own onClick group, closing cascades
// afterPrevious, footer/page numbers are NEVER animated.
import { animate, ChartType, setTransition, SHAPE, W, H } from "./engine-adapter.mjs";

const M = 0.7;               // page margin (in)
const CW = W - 2 * M;        // content width

// Legacy G3 style ids -> heading systems (the preview styles finally
// reach the builders; keep in sync with build_html.py STYLE_HEADING).
export const STYLE_HEADING = { editorial: "top-clean", "bold-split": "statement-large", "soft-cards": "centered" };
export const HEADING_SYSTEMS = ["top-clean", "top-rule", "centered", "statement-large", "compact"];
export const BODY_VARIANTS = ["dots", "numbered", "ruled", "cards", "marginalia"];

export function effectiveHeading(ctx, slideData) {
  const v = slideData && slideData.variant && slideData.variant.heading;
  if (v && HEADING_SYSTEMS.includes(v)) return v;
  if (ctx.headingSystem && HEADING_SYSTEMS.includes(ctx.headingSystem)) return ctx.headingSystem;
  if (ctx.style && STYLE_HEADING[ctx.style]) return STYLE_HEADING[ctx.style];
  return "top-rule";
}

export function makeCtx({ tokens, fonts, dir, level, brand, digits, notesOn, imagesDir, manifest, headingSystem, style, bodyVariant }) {
  const rtl = dir === "rtl";
  return {
    T: tokens, rtl, level: level || "calm", brand: brand || "",
    headingSystem: headingSystem || null, style: style || null,
    bodyVariant: BODY_VARIANTS.includes(bodyVariant) ? bodyVariant : "dots",
    display: (fonts && fonts.display) || "Cairo",
    body: (fonts && fonts.body) || "Tajawal",
    digits: digits || "western", notesOn: !!notesOn,
    imagesDir, manifest: manifest || {},
    // logical x: offset measured from the reading-start edge
    X: (offset, w) => (rtl ? W - offset - w : offset),
    alignStart: rtl ? "right" : "left",
    alignEnd: rtl ? "left" : "right",
    page: (i, n) => num(`${i + 1} / ${n}`, digits),
    num: (t) => num(String(t), digits),
  };
}

function num(text, mode) {
  if (mode !== "arabic-eastern") return text;
  return text.replace(/[0-9]/g, (c) => String.fromCharCode(0x660 + Number(c)));
}

function txt(slide, ctx, text, o = {}) {
  slide.addText(text, {
    fontFace: ctx.body, align: ctx.alignStart,
    ...(ctx.rtl ? { rtlMode: true } : {}),
    ...o,
  });
}

function rect(slide, shape, o) {
  slide.addShape(shape, { line: { type: "none" }, ...o });
}

function head(slide, ctx, slideData, i, n) {
  const { T } = ctx;
  const sys = effectiveHeading(ctx, slideData);
  const kicker = slideData.kicker || "";
  const title = slideData.title || "";
  const names = [];
  function doKicker(o) {
    if (!kicker) return;
    txt(slide, ctx, kicker, { ...o, objectName: "hdr-kicker" });
    names.push("hdr-kicker");
  }
  function doTitle(o) {
    txt(slide, ctx, title, { ...o, objectName: "hdr-title" });
    names.push("hdr-title");
  }
  function doRule(x, y) {
    rect(slide, SHAPE.rect, {
      x, y, w: 1.5, h: 0.09, fill: { color: T.accent }, objectName: "hdr-rule",
    });
    names.push("hdr-rule");
  }
  if (sys === "centered") {
    doKicker({ x: ctx.X(M, CW), y: 0.45, w: CW, h: 0.5, fontSize: 17, bold: true, color: T.accentInk, fontFace: ctx.display, align: "center" });
    doTitle({ x: ctx.X(M, CW), y: 0.92, w: CW, h: 0.95, fontSize: 40, bold: true, color: T.ink, fontFace: ctx.display, align: "center" });
    doRule(W / 2 - 0.75, 1.85);
  } else if (sys === "statement-large") {
    doKicker({ x: ctx.X(M, CW), y: 0.42, w: CW, h: 0.5, fontSize: 17, bold: true, color: T.accentInk, fontFace: ctx.display });
    doTitle({ x: ctx.X(M, CW), y: 0.8, w: CW, h: 1.3, fontSize: 54, bold: true, color: T.ink, fontFace: ctx.display });
  } else if (sys === "compact") {
    doKicker({ x: ctx.X(M, 3.0), y: 0.82, w: 3.0, h: 0.4, fontSize: 14, bold: true, color: T.accentInk, fontFace: ctx.display });
    doTitle({ x: ctx.X(M + 3.2, CW - 3.2), y: 0.68, w: CW - 3.2, h: 0.75, fontSize: 30, bold: true, color: T.ink, fontFace: ctx.display });
  } else if (sys === "top-clean") {
    doKicker({ x: ctx.X(M, CW), y: 0.45, w: CW, h: 0.5, fontSize: 16, bold: true, color: T.accentInk, fontFace: ctx.display });
    doTitle({ x: ctx.X(M, CW), y: 0.92, w: CW, h: 0.95, fontSize: 40, bold: true, color: T.ink, fontFace: ctx.display });
  } else { // top-rule: the legacy system, only when the lock/deck chose it
    doKicker({ x: ctx.X(M, CW), y: 0.45, w: CW, h: 0.5, fontSize: 17, bold: true, color: T.accentInk, fontFace: ctx.display });
    doTitle({ x: ctx.X(M, CW), y: 0.92, w: CW, h: 0.95, fontSize: 40, bold: true, color: T.ink, fontFace: ctx.display });
    doRule(ctx.X(M + 0.02, 1.5), 1.85);
  }
  for (const nm of names) animate(slide, nm, "fadeIn", "withPrevious", 450, ctx.level);
  footer(slide, ctx, i, n);
}

function footer(slide, ctx, i, n) {
  // intentionally NOT animated: always visible
  if (ctx.brand) {
    txt(slide, ctx, ctx.brand, {
      x: ctx.X(M, 4), y: 6.95, w: 4, h: 0.35, fontSize: 12, color: ctx.T.ink2,
    });
  }
  // page number lives at the reading-END corner (opposite the brand)
  txt(slide, ctx, ctx.page(i, n), {
    x: ctx.rtl ? M : W - M - 1.4, y: 6.95, w: 1.4, h: 0.35, fontSize: 12,
    color: ctx.T.ink2, align: ctx.rtl ? "left" : "right",
  });
}

function notes(slide, ctx, slideData) {
  if (!ctx.notesOn) return;
  const n = slideData.notes;
  const text = n && typeof n === "object" ? n.text : n;
  if (text) slide.addNotes(String(text));
}

function imagePath(ctx, fname) {
  return fname ? `${ctx.imagesDir}/${fname}` : null;
}

function credit(slide, ctx, slideData) {
  let text = slideData.imageCredit || "";
  const f = slideData.image;
  if (!text && f && ctx.manifest[f] && ctx.manifest[f].tier === "attribution-required") {
    text = ctx.manifest[f].attribution_text || ctx.manifest[f].author || "";
  }
  if (text) {
    txt(slide, ctx, text, {
      x: ctx.X(M, 6), y: 7.02, w: 6, h: 0.3, fontSize: 9, color: ctx.T.ink2,
      align: ctx.alignEnd, objectName: "credit",
    });
  }
}

function group(slide, ctx, names, preset = "fadeIn", trigger = "onClick", dur = 600) {
  names.forEach((name, k) => {
    animate(slide, name, k === 0 ? preset : "fadeIn",
            k === 0 ? trigger : "withPrevious", dur, ctx.level);
  });
}

// ---------- layouts ----------
function coverBleed(slide, ctx, d) {
  const { T } = ctx;
  const img = imagePath(ctx, d.image);
  if (img) slide.addImage({ path: img, x: 0, y: 0, w: "100%", h: "100%" });
  else { slide.background = { color: T.ink }; }
  // scrim panel on the reading-start side
  rect(slide, SHAPE.rect, {
    x: ctx.rtl ? 5.0 : 0, y: 0, w: 8.333, h: H,
    fill: { color: T.ink, transparency: 18 },
  });
  const tx = ctx.rtl ? M : W - M - 7.3;
  if (d.badge) {
    rect(slide, SHAPE.roundRect, {
      x: ctx.X(M + 0.05, 3.1), y: 0.85, w: 3.1, h: 0.58,
      fill: { color: T.accent }, objectName: "cv-badge",
    });
    txt(slide, ctx, d.badge, {
      x: ctx.X(M + 0.15, 2.9), y: 0.98, w: 2.9, h: 0.36, align: "center",
      fontSize: 15, bold: true, color: T.accentOn, fontFace: ctx.display,
      objectName: "cv-badge-txt",
    });
  }
  txt(slide, ctx, d.title || "", {
    x: ctx.X(M, 7.3), y: 2.0, w: 7.3, h: 1.6, fontSize: 54, bold: true,
    color: "FFFFFF", fontFace: ctx.display, objectName: "cv-title",
  });
  if (d.subtitle) {
    txt(slide, ctx, d.subtitle, {
      x: ctx.X(M, 7.0), y: 3.65, w: 7.0, h: 1.3, fontSize: 21,
      color: "FFFFFF", lineSpacingMultiple: 1.35, objectName: "cv-sub",
    });
  }
  (d.meta || []).forEach((chip, i) => {
    const w = 2.0, x = ctx.X(M + 0.05 + i * 2.2, w);
    rect(slide, SHAPE.roundRect, {
      x, y: 5.15, w, h: 0.52, fill: { color: "FFFFFF", transparency: 85 },
      line: { color: "FFFFFF", width: 1 }, objectName: `cv-chip${i}`,
    });
    txt(slide, ctx, chip, {
      x, y: 5.26, w, h: 0.34, align: "center", fontSize: 14,
      color: "FFFFFF", objectName: `cv-chip${i}-txt`,
    });
    animate(slide, `cv-chip${i}`, "fadeIn", "afterPrevious", 400, ctx.level);
    animate(slide, `cv-chip${i}-txt`, "fadeIn", "withPrevious", 400, ctx.level);
  });
  animate(slide, "cv-badge", "fadeIn", "withPrevious", 500, ctx.level);
  animate(slide, "cv-badge-txt", "fadeIn", "withPrevious", 500, ctx.level);
  animate(slide, "cv-title", "fadeIn", "withPrevious", 600, ctx.level);
  animate(slide, "cv-sub", "fadeIn", "afterPrevious", 600, ctx.level);
  credit(slide, ctx, d);
}

function coverSplit(slide, ctx, d) {
  const { T } = ctx;
  const img = imagePath(ctx, d.image);
  if (img) slide.addImage({ path: img, x: 0, y: 0, w: 6.2, h: H });
  rect(slide, SHAPE.rect, { x: 6.2, y: 0, w: W - 6.2, h: H, fill: { color: T.ink } });
  const px = 6.9, pw = 5.8;
  txt(slide, ctx, d.title || "", {
    x: px, y: 0.95, w: pw, h: 1.5, fontSize: 38, bold: true, color: "FFFFFF",
    fontFace: ctx.display, lineSpacingMultiple: 1.25, objectName: "cv-title",
  });
  if (d.subtitle) {
    txt(slide, ctx, d.subtitle, {
      x: px, y: 2.55, w: pw, h: 1.0, fontSize: 19, color: "FFFFFF",
      lineSpacingMultiple: 1.35, objectName: "cv-sub",
    });
  }
  let y = 3.7;
  for (const b of d.blocks || []) {
    const items = b.type === "bullets" ? (b.items || [])
      : b.type === "text" ? [b.text] : [];
    items.forEach((it, k) => {
      const nm = `cv-pt${y.toFixed(1)}-${k}`;
      txt(slide, ctx, String(it), {
        x: px, y, w: pw, h: 0.55, fontSize: 18, color: "FFFFFF", objectName: nm,
      });
      animate(slide, nm, "fadeIn", "afterPrevious", 550, ctx.level);
      y += 0.8;
    });
  }
  animate(slide, "cv-title", "fadeIn", "withPrevious", 600, ctx.level);
  animate(slide, "cv-sub", "fadeIn", "afterPrevious", 600, ctx.level);
  credit(slide, ctx, d);
}

function bg(slide, ctx) { slide.background = { color: ctx.T.paper }; }

function agenda(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  let y = 2.35;
  (d.blocks || []).forEach((b, k) => {
    const nm = `ag${k}`;
    txt(slide, ctx, ctx.num(String(k + 1).padStart(2, "0")), {
      x: ctx.X(M, 1.1), y, w: 1.1, h: 0.6, fontSize: 30, bold: true,
      color: ctx.T.accentInk, fontFace: ctx.display, objectName: `${nm}-n`,
    });
    txt(slide, ctx, b.title || "", {
      x: ctx.X(M + 1.3, 7.5), y: y + 0.05, w: 7.5, h: 0.55, fontSize: 24,
      bold: true, color: ctx.T.ink, fontFace: ctx.display, objectName: `${nm}-t`,
    });
    const sub = b.text || b.subtitle || "";
    if (sub) txt(slide, ctx, sub, {
      x: ctx.X(M + 9.0, 2.933), y: y + 0.12, w: 2.933, h: 0.5, fontSize: 16,
      color: ctx.T.ink2, align: ctx.alignEnd, objectName: `${nm}-s`,
    });
    rect(slide, SHAPE.rect, {
      x: ctx.X(M, CW), y: y + 0.78, w: CW, h: 0.02, fill: { color: ctx.T.line },
    });
    group(slide, ctx, sub ? [`${nm}-n`, `${nm}-t`, `${nm}-s`] : [`${nm}-n`, `${nm}-t`],
          "fadeIn", "onClick", 550);
    y += 0.95;
  });
}

function section(slide, ctx, d) {
  slide.background = { color: ctx.T.ink };
  if (d.kicker) txt(slide, ctx, d.kicker, {
    x: 2.7, y: 2.6, w: 8.0, h: 0.6, align: "center", fontSize: 20, bold: true,
    color: ctx.T.accent, fontFace: ctx.display, objectName: "sc-kicker",
  });
  txt(slide, ctx, d.title || "", {
    x: 1.7, y: 3.25, w: 9.933, h: 1.8, align: "center", fontSize: 54, bold: true,
    color: "FFFFFF", fontFace: ctx.display, lineSpacingMultiple: 1.25,
    objectName: "sc-title",
  });
  if (d.subtitle) txt(slide, ctx, d.subtitle, {
    x: 2.7, y: 5.15, w: 8.0, h: 0.9, align: "center", fontSize: 20,
    color: "FFFFFF", objectName: "sc-sub",
  });
  animate(slide, "sc-kicker", "fadeIn", "withPrevious", 500, ctx.level);
  animate(slide, "sc-title", "fadeIn", "withPrevious", 600, ctx.level);
  animate(slide, "sc-sub", "fadeIn", "afterPrevious", 600, ctx.level);
}

function points(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const items = [];
  for (const b of d.blocks || []) {
    if (b.type === "bullets") items.push(...(b.items || []));
    else if (b.type === "text") items.push(b.text);
  }
  const hasImg = !!d.image;
  const colW = hasImg ? 7.3 : CW;
  if (hasImg) {
    const img = imagePath(ctx, d.image);
    slide.addImage({ path: img, x: ctx.X(M, 4.2), y: 2.3, w: 4.2, h: 4.2, objectName: "pt-img" });
    animate(slide, "pt-img", "fadeIn", "onClick", 600, ctx.level);
  }
  const bodyVar = (d.variant && BODY_VARIANTS.includes(d.variant.body)) ? d.variant.body : ctx.bodyVariant;
  let y = 2.45;
  items.forEach((it, k) => {
    const nm = `pt${k}`;
    const names = [];
    let tx = ctx.X(M + 0.45, colW - 0.45), tw = colW - 0.45;
    if (bodyVar === "cards") {
      rect(slide, SHAPE.roundRect, {
        x: ctx.X(M + 0.05, colW), y: y - 0.07, w: colW, h: 0.92,
        fill: { color: T.surface }, line: { color: T.line, width: 1 }, objectName: `${nm}-card`,
      });
      names.push(`${nm}-card`);
      tx = ctx.X(M + 0.3, colW - 0.4); tw = colW - 0.4;
    } else if (bodyVar === "numbered") {
      txt(slide, ctx, ctx.num(String(k + 1)), {
        x: ctx.X(M + 0.02, 0.5), y: y + 0.02, w: 0.5, h: 0.5,
        fontSize: 24, bold: true, color: T.accentInk, fontFace: ctx.display, objectName: `${nm}-n`,
      });
      names.push(`${nm}-n`);
    } else if (bodyVar === "marginalia") {
      rect(slide, SHAPE.rect, {
        x: ctx.X(M + 0.02, 0.07), y: y + 0.06, w: 0.07, h: 0.72,
        fill: { color: T.accent }, objectName: `${nm}-bar`,
      });
      names.push(`${nm}-bar`);
      tx = ctx.X(M + 0.35, colW - 0.35); tw = colW - 0.35;
    } else if (bodyVar === "ruled") {
      rect(slide, SHAPE.rect, {
        x: ctx.X(M + 0.02, colW), y: y + 0.94, w: colW, h: 0.02,
        fill: { color: T.line }, objectName: `${nm}-hr`,
      });
      names.push(`${nm}-hr`);
      tx = ctx.X(M + 0.02, colW); tw = colW;
    } else { // dots (legacy)
      rect(slide, SHAPE.ellipse, {
        x: ctx.X(M + 0.05, 0.22), y: y + 0.16, w: 0.22, h: 0.22,
        fill: { color: T.accent }, objectName: `${nm}-dot`,
      });
      names.push(`${nm}-dot`);
    }
    txtRich(slide, ctx, String(it), {
      x: tx, y, w: tw, h: 0.95,
      fontSize: 21, color: T.ink, lineSpacingMultiple: 1.3, objectName: `${nm}-t`,
    });
    names.push(`${nm}-t`);
    group(slide, ctx, names, "fadeIn", "onClick", 600);
    y += 1.08;
  });
}

function stats3(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const stats = (d.blocks || []).filter((b) => b.type === "stat");
  const cw = 3.75, gap = 0.35;
  stats.forEach((st, k) => {
    const x = ctx.X(M + k * (cw + gap), cw);
    const nm = `stat${k}`;
    rect(slide, SHAPE.roundRect, {
      x, y: 2.35, w: cw, h: 2.9, fill: { color: T.surface },
      line: { color: T.line, width: 1 }, objectName: nm,
    });
    txt(slide, ctx, `${st.value ?? ""}${st.unit ?? ""}`, {
      x: x + 0.35, y: 2.55, w: cw - 0.7, h: 0.95, fontSize: 52, bold: true,
      color: T.accentInk, fontFace: ctx.display, objectName: `${nm}-num`,
    });
    txt(slide, ctx, st.label || st.title || "", {
      x: x + 0.35, y: 3.55, w: cw - 0.7, h: 0.5, fontSize: 20, bold: true,
      color: T.ink, fontFace: ctx.display, objectName: `${nm}-ttl`,
    });
    txt(slide, ctx, st.text || "", {
      x: x + 0.35, y: 4.1, w: cw - 0.7, h: 1.0, fontSize: 14,
      color: T.ink2, lineSpacingMultiple: 1.25, objectName: `${nm}-txt`,
    });
    group(slide, ctx, [nm, `${nm}-num`, `${nm}-ttl`, `${nm}-txt`], "fadeIn", "onClick", 650);
  });
  if (d.message) {
    rect(slide, SHAPE.roundRect, {
      x: M, y: 5.6, w: CW, h: 0.95, fill: { color: T.ink }, objectName: "note-bar",
    });
    txtRich(slide, ctx, d.message, {
      x: M + 0.35, y: 5.87, w: CW - 0.7, h: 0.5, fontSize: 18,
      color: "FFFFFF", objectName: "note-txt",
    });
    group(slide, ctx, ["note-bar", "note-txt"], "fadeIn", "onClick", 600);
  }
}

function imageCards(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const cards = (d.blocks || []).filter((b) => b.type === "card");
  const k = cards.length || 1;
  const gap = 0.23;
  const cw = (CW - gap * (k - 1)) / k;
  cards.forEach((c, idx) => {
    const x = ctx.X(M + idx * (cw + gap), cw);
    const nm = `card${idx}`;
    rect(slide, SHAPE.roundRect, {
      x, y: 2.3, w: cw, h: 4.15, fill: { color: T.surface },
      line: { color: T.line, width: 1 }, objectName: nm,
    });
    const names = [nm];
    if (c.image) {
      slide.addImage({
        path: imagePath(ctx, c.image), x: x + 0.12, y: 2.42,
        w: cw - 0.24, h: 1.95, objectName: `${nm}-img`,
      });
      names.push(`${nm}-img`);
    }
    txt(slide, ctx, c.title || "", {
      x: x + 0.3, y: 4.55, w: cw - 0.6, h: 0.5, fontSize: 22, bold: true,
      color: T.ink, fontFace: ctx.display, objectName: `${nm}-ttl`,
    });
    txt(slide, ctx, c.text || "", {
      x: x + 0.3, y: 5.12, w: cw - 0.6, h: 1.15, fontSize: 13.5,
      color: T.ink2, lineSpacingMultiple: 1.25, objectName: `${nm}-txt`,
    });
    names.push(`${nm}-ttl`, `${nm}-txt`);
    group(slide, ctx, names, "fadeIn", "onClick", 600);
  });
}

function chartSlide(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const chart = (d.blocks || []).find((b) => b.type === "chart") || {};
  const cats = chart.categories || [];
  const series = chart.series || [];
  rect(slide, SHAPE.roundRect, {
    x: ctx.rtl ? 5.03 : M, y: 2.3, w: 7.6, h: 4.2, fill: { color: T.surface },
    line: { color: T.line, width: 1 }, objectName: "chart-card",
  });
  const data = series.map((s) => ({
    name: String(s.name || ""), labels: cats, values: s.values || [],
  }));
  const chartCols = [T.accent, T.ink2, T.accentInk, T.line];
  slide.addChart(data, {
    type: ChartType.bar, x: (ctx.rtl ? 5.28 : M + 0.25), y: 2.55, w: 7.1, h: 3.7,
    showTitle: false, chartColors: chartCols.slice(0, Math.max(1, series.length)),
    showValue: true, showLegend: series.length > 1, objectName: "chart",
  });
  const px = ctx.rtl ? M : 8.6;
  rect(slide, SHAPE.roundRect, {
    x: px, y: 2.3, w: 4.03, h: 4.2, fill: { color: T.ink }, objectName: "panel",
  });
  if (d.messageTitle) txt(slide, ctx, d.messageTitle, {
    x: px + 0.35, y: 2.6, w: 3.35, h: 0.6, fontSize: 24, bold: true,
    color: "FFFFFF", fontFace: ctx.display, objectName: "panel-ttl",
  });
  if (d.message) txt(slide, ctx, stripTags(d.message), {
    x: px + 0.35, y: 3.35, w: 3.35, h: 2.4, fontSize: 16, color: "FFFFFF",
    lineSpacingMultiple: 1.35, objectName: "panel-txt",
  });
  group(slide, ctx, ["chart-card"], "fadeIn", "onClick", 500);
  animate(slide, "chart", "wipe", "onClick", 900, ctx.level);
  group(slide, ctx, d.messageTitle ? ["panel", "panel-ttl", "panel-txt"] : ["panel", "panel-txt"],
        "fadeIn", "onClick", 600);
}

function timeline(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const steps = (d.blocks || []).filter((b) => b.type === "step" || b.type === "item");
  rect(slide, SHAPE.rect, {
    x: 1.1, y: 3.02, w: W - 2.2, h: 0.06, fill: { color: T.line },
  });
  const slotW = (W - 2 * M) / Math.max(1, steps.length);
  steps.forEach((st, k) => {
    const cx = ctx.X(M + k * slotW + (slotW - 1.1) / 2, 1.1);
    const nm = `step${k}`;
    rect(slide, SHAPE.ellipse, {
      x: cx, y: 2.5, w: 1.1, h: 1.1, fill: { color: T.paper },
      line: { color: T.accent, width: 3 }, objectName: nm,
    });
    txt(slide, ctx, ctx.num(String(k + 1)), {
      x: cx, y: 2.82, w: 1.1, h: 0.5, align: "center", fontSize: 26, bold: true,
      color: T.ink, fontFace: ctx.display, objectName: `${nm}-num`,
    });
    txt(slide, ctx, st.title || "", {
      x: ctx.X(M + k * slotW, slotW), y: 3.9, w: slotW, h: 0.5,
      align: "center", fontSize: 21, bold: true, color: T.ink,
      fontFace: ctx.display, objectName: `${nm}-ttl`,
    });
    txt(slide, ctx, st.text || "", {
      x: ctx.X(M + k * slotW, slotW), y: 4.45, w: slotW, h: 1.15,
      align: "center", fontSize: 13.5, color: T.ink2, lineSpacingMultiple: 1.3,
      objectName: `${nm}-txt`,
    });
    group(slide, ctx, [nm, `${nm}-num`, `${nm}-ttl`, `${nm}-txt`], "fadeIn", "onClick", 600);
  });
}

function compare(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const comp = (d.blocks || []).find((b) => b.type === "compare") || {};
  [comp.a, comp.b].forEach((side, k) => {
    if (!side) return;
    const x = ctx.X(M + k * 6.165, 5.765);
    const nm = `cmp${k}`;
    rect(slide, SHAPE.roundRect, {
      x, y: 2.35, w: 5.765, h: 4.1, fill: { color: k === 1 ? T.ink : T.surface },
      line: { color: k === 1 ? T.ink : T.line, width: 1 }, objectName: nm,
    });
    txt(slide, ctx, side.title || "", {
      x: x + 0.4, y: 2.65, w: 4.9, h: 0.65, fontSize: 28, bold: true,
      color: k === 1 ? "FFFFFF" : T.ink, fontFace: ctx.display, objectName: `${nm}-ttl`,
    });
    let y = 3.5;
    (side.items || []).forEach((it, k2) => {
      txt(slide, ctx, String(it), {
        x: x + 0.4, y, w: 4.9, h: 0.8, fontSize: 18,
        color: k === 1 ? "FFFFFF" : T.ink, lineSpacingMultiple: 1.3,
        objectName: `${nm}-i${k2}`,
      });
      y += 0.85;
    });
    const names = [nm, `${nm}-ttl`, ...(side.items || []).map((_, k2) => `${nm}-i${k2}`)];
    group(slide, ctx, names, "fadeIn", "onClick", 600);
  });
}

function quote(slide, ctx, d, i, n) {
  bg(slide, ctx);
  const q = (d.blocks || []).find((b) => b.type === "quote") || {};
  txt(slide, ctx, "”", {
    x: 5.9, y: 1.1, w: 1.5, h: 1.2, align: "center", fontSize: 90, bold: true,
    color: ctx.T.accent, fontFace: ctx.display, objectName: "q-mark",
  });
  txt(slide, ctx, stripTags(q.text || d.title || ""), {
    x: 2.2, y: 2.6, w: 8.933, h: 2.6, align: "center", fontSize: 36, bold: true,
    color: ctx.T.ink, fontFace: ctx.display, lineSpacingMultiple: 1.5,
    objectName: "q-text",
  });
  if (q.cite) txt(slide, ctx, stripTags(q.cite), {
    x: 3.7, y: 5.4, w: 5.933, h: 0.6, align: "center", fontSize: 18,
    color: ctx.T.ink2, objectName: "q-cite",
  });
  animate(slide, "q-mark", "fadeIn", "withPrevious", 500, ctx.level);
  animate(slide, "q-text", "fadeIn", "withPrevious", 650, ctx.level);
  animate(slide, "q-cite", "fadeIn", "afterPrevious", 600, ctx.level);
  footer(slide, ctx, i, n);
}

function flow(slide, ctx, d, i, n) {
  bg(slide, ctx); head(slide, ctx, d, i, n);
  const { T } = ctx;
  const steps = (d.blocks || []).filter((b) => b.type === "step" || b.type === "item");
  const gap = 0.55;
  const k = Math.max(1, steps.length);
  const bw = (CW - gap * (k - 1)) / k;
  steps.forEach((st, idx) => {
    const x = ctx.X(M + idx * (bw + gap), bw);
    const nm = `fl${idx}`;
    rect(slide, SHAPE.roundRect, {
      x, y: 2.9, w: bw, h: 2.2, fill: { color: T.surface },
      line: { color: T.line, width: 1 }, objectName: nm,
    });
    txt(slide, ctx, st.title || "", {
      x: x + 0.25, y: 3.25, w: bw - 0.5, h: 0.6, align: "center", fontSize: 22,
      bold: true, color: T.ink, fontFace: ctx.display, objectName: `${nm}-t`,
    });
    txt(slide, ctx, st.text || "", {
      x: x + 0.25, y: 3.95, w: bw - 0.5, h: 1.0, align: "center", fontSize: 15,
      color: T.ink2, lineSpacingMultiple: 1.3, objectName: `${nm}-s`,
    });
    group(slide, ctx, [nm, `${nm}-t`, `${nm}-s`], "fadeIn", "onClick", 600);
    if (idx < steps.length - 1) {
      txt(slide, ctx, ctx.rtl ? "←" : "→", {
        x: ctx.X(M + idx * (bw + gap) + bw, gap), y: 3.75, w: gap, h: 0.6,
        align: "center", fontSize: 26, bold: true, color: T.accent,
        objectName: `${nm}-arr`,
      });
      animate(slide, `${nm}-arr`, "fadeIn", "withPrevious", 400, ctx.level);
    }
  });
}

function summaryClose(slide, ctx, d, i, n) {
  const { T } = ctx;
  const img = imagePath(ctx, d.image);
  if (img) slide.addImage({ path: img, x: 0, y: 0, w: 6.2, h: H });
  rect(slide, SHAPE.rect, { x: 6.2, y: 0, w: W - 6.2, h: H, fill: { color: T.ink } });
  txt(slide, ctx, d.title || "", {
    x: 6.9, y: 0.95, w: 5.8, h: 1.5, fontSize: 36, bold: true, color: "FFFFFF",
    fontFace: ctx.display, lineSpacingMultiple: 1.25, objectName: "end-title",
  });
  animate(slide, "end-title", "fadeIn", "onClick", 600, ctx.level);
  let y = 2.85;
  for (const b of d.blocks || []) {
    const items = b.type === "bullets" ? (b.items || [])
      : b.type === "text" ? [b.text] : [];
    items.forEach((it, k) => {
      const nm = `end-pt${y.toFixed(1)}`;
      txtRich(slide, ctx, String(it), {
        x: 6.9, y, w: 5.8, h: 0.7, fontSize: 20, color: "FFFFFF",
        lineSpacingMultiple: 1.3, objectName: nm,
      });
      animate(slide, nm, "fadeIn", "afterPrevious", 550, ctx.level);
      y += 0.85;
    });
  }
  if (d.thanks) txt(slide, ctx, d.thanks, {
    x: 6.9, y: 5.9, w: 5.8, h: 0.6, fontSize: 26, bold: true,
    color: T.accent, fontFace: ctx.display, objectName: "end-thanks",
  });
  animate(slide, "end-thanks", "fadeIn", "afterPrevious", 550, ctx.level);
  credit(slide, ctx, d);
}

function thanks(slide, ctx, d) {
  bg(slide, ctx);
  txt(slide, ctx, d.title || "", {
    x: 2.2, y: 2.9, w: 8.933, h: 1.8, align: "center", fontSize: 54, bold: true,
    color: ctx.T.ink, fontFace: ctx.display, objectName: "th-title",
  });
  if (d.subtitle) txt(slide, ctx, d.subtitle, {
    x: 3.2, y: 4.85, w: 6.933, h: 0.9, align: "center", fontSize: 20,
    color: ctx.T.ink2, objectName: "th-sub",
  });
  animate(slide, "th-title", "fadeIn", "withPrevious", 600, ctx.level);
  animate(slide, "th-sub", "fadeIn", "afterPrevious", 600, ctx.level);
}

function stripTags(s) {
  return String(s || "").replace(/<[^>]+>/g, "");
}

/** Outline text may carry <b>...</b> emphasis (shared with the HTML
 *  route). Convert to pptx-ts rich runs so tags never render literally. */
function toRuns(text) {
  const parts = String(text || "").split(/<b>(.*?)<\/b>/g);
  const runs = [];
  parts.forEach((p, i) => {
    if (!p) return;
    runs.push({ text: stripTags(p), options: i % 2 === 1 ? { bold: true } : {} });
  });
  return runs.length ? runs : [{ text: "", options: {} }];
}

function txtRich(slide, ctx, text, o = {}) {
  const base = { fontFace: ctx.body, align: ctx.alignStart, ...(ctx.rtl ? { rtlMode: true } : {}) };
  slide.addText(toRuns(text), { ...base, ...o });
}

const BUILDERS = {
  "cover-bleed": coverBleed, "cover-split": coverSplit, agenda,
  section, points, "stats-3": stats3, "image-cards": imageCards,
  chart: chartSlide, timeline, compare, quote, flow,
  "summary-close": summaryClose, thanks,
};

/** Build one slide. Returns nothing; slide is added to pptx. */
export function buildSlide(pptx, ctx, slideData, i, n) {
  const layout = slideData.layout || "";
  const fn = BUILDERS[layout];
  if (!fn) throw new Error(`unknown layout "${layout}" on slide ${slideData.id} ` +
    `(locked: ${Object.keys(BUILDERS).join(", ")})`);
  const slide = pptx.addSlide();
  setTransition(slide, ctx.level);
  fn(slide, ctx, slideData, i, n);
  notes(slide, ctx, slideData);
  return slide;
}
