// Draws listings as dots on a price scale. A dot sits exactly at its price and
// moves up only when another dot is already in the way.

export const TOP_PRICE = 240; // the right end of every scale
export const EDGE = 14; // half the slider's handle, so the handle lines up with the dots

const SVG = 'http://www.w3.org/2000/svg';

export function svg(tag, attributes = {}, text) {
  const el = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) el.setAttribute(name, value);
  if (text) el.textContent = text;
  return el;
}

export function place(price, width) {
  return EDGE + (Math.min(price, TOP_PRICE) / TOP_PRICE) * (width - 2 * EDGE);
}

// Puts each dot in the lowest row that has room for it
function stack(listings, width, size) {
  const rows = []; // where the last dot in each row is
  const dots = [...listings]
    .sort((a, b) => a.price - b.price)
    .map((listing) => {
      const x = place(listing.price, width);
      let row = rows.findIndex((last) => x - last >= size);
      if (row === -1) row = rows.length;
      rows[row] = x;
      return { listing, x, row };
    });
  return { dots, height: rows.length * size };
}

/* options: maxHeight, maxDot, middle [from, to], middleText, price, priceText, label */
export function drawStrip(box, listings, options) {
  const width = box.clientWidth;
  // The biggest dots that still fit
  let size = options.maxDot;
  let stacked = stack(listings, width, size);
  while (stacked.height > options.maxHeight && size > 2) {
    size -= 0.5;
    stacked = stack(listings, width, size);
  }

  const head = options.middleText ? 58 : 6; // room for the words above the dots
  const bottom = head + (options.fixed ? options.maxHeight : stacked.height + 4);
  const chart = svg('svg', { width, height: bottom, role: 'img', 'aria-label': options.label });

  const [from, to] = options.middle.map((price) => place(price, width));
  const bandTop = head - 6;
  chart.append(svg('rect', { class: 'middle', x: from, y: bandTop, width: Math.max(to - from, 2), height: bottom - bandTop }));

  for (const { listing, x, row } of stacked.dots) {
    const dot = svg('circle', {
      class: listing.price < options.price ? 'dot cheaper' : 'dot',
      cx: x, cy: bottom - size * (row + 0.5), r: size * 0.44,
    });
    dot.append(svg('title', {}, `${listing.title}, $${listing.price}`));
    chart.append(dot);
  }

  if (options.price) {
    const x = place(options.price, width);
    chart.append(svg('line', { class: 'mine', x1: x, x2: x, y1: 24, y2: bottom }));
    chart.append(label('mine-text', options.priceText, x, 17));
  }
  if (options.middleText) chart.append(label('middle-text', options.middleText, (from + to) / 2, 45));

  box.replaceChildren(chart);
  // The length of the words is only known now, so this is where they are moved clear of things
  for (const text of chart.querySelectorAll('text')) {
    const half = text.getComputedTextLength() / 2;
    const inside = (x) => Math.min(Math.max(x, half), width - half); // never past the edges
    const x = inside(Number(text.getAttribute('x')));
    text.setAttribute('x', x);
    if (text.matches('.mine-text') || !options.price) continue;

    // The middle half's words must not sit on the price line
    const line = place(options.price, width);
    const gap = half + 9;
    if (Math.abs(x - line) >= gap) continue;
    const beside = [line - gap, line + gap].filter((spot) => spot === inside(spot));
    beside.sort((a, b) => Math.abs(a - x) - Math.abs(b - x)); // nearest side first
    if (beside.length) text.setAttribute('x', beside[0]);
    else chart.querySelector('.mine').setAttribute('y1', 52); // no room: start the line lower
  }
}

function label(name, words, x, y) {
  return svg('text', { class: name, x, y, 'text-anchor': 'middle' }, words);
}
