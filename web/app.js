// Draws the page. Every number on it is worked out from listings.json by prices.js.

import { FEW, compare, csvCell, findSimilar, load, median, quantile, sentence, wardTable } from './prices.js';
import { TOP_PRICE, drawStrip, place, svg } from './strip.js';

const $ = (id) => document.getElementById(id);
const PAGE = 20; // table rows added at a time
const ROOM_WORDS = ['entire homes', 'private rooms'];

// What the visitor has chosen. The example at the start is a typical search
const state = {
  myWard: 5, myRoom: 0, myPrice: 100,
  ward: null, // the ward picked in the comparison, or null for all of them
  leaveOut: false,
  rows: PAGE,
};
let data; // everything in listings.json
let listings; // the listings in use, with or without the filled in prices

// Listing titles were written by strangers. They go in as text, never as HTML, so they cannot run code
function make(tag, props = {}, ...children) {
  const el = Object.assign(document.createElement(tag), props);
  el.append(...children);
  return el;
}

function money(dollars) {
  const digits = Number.isInteger(dollars) ? 0 : 2;
  return `$${dollars.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}`;
}

function day(date) {
  return new Date(`${date}T00:00:00Z`)
    .toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
}

const many = (count, word) => `${count.toLocaleString('en-US')} ${word}${count === 1 ? '' : 's'}`;
const pricesOf = (list) => list.map((l) => l.price);
const middleOf = (list) => [quantile(pricesOf(list), 0.25), quantile(pricesOf(list), 0.75)];
const wardName = (ward) => `the ${data.wards[ward]}`;

/* Is my price fair? */

function drawCheck() {
  const { myWard, myRoom, myPrice } = state;
  const { similar, inWard, widened } = findSimilar(listings, myWard, myRoom);
  const [from, to] = middleOf(similar);
  const known = myPrice >= 1;
  const result = compare(myPrice, similar);

  $('answer').textContent = known ? `${sentence(result)}.` : 'Type a price of $1 or more.';

  const kind = ROOM_WORDS[myRoom];
  const who = widened
    ? `${inWard === 0 ? 'No' : `Only ${inWard}`} ${inWard === 1 ? kind.slice(0, -1) : kind} in ${wardName(myWard)}, too few to compare. This uses ${kind} in all ${data.wards.length} wards.`
    : `Compared with ${kind} in ${wardName(myWard)}.`;
  const same = known && result.same > 0
    ? ` ${many(result.same, 'listing')} ${result.same === 1 ? 'costs' : 'cost'} exactly ${money(myPrice)}.` : '';
  $('answer-more').textContent = who + same;
  $('answer-more').classList.toggle('widened', widened);

  drawStrip($('price-strip'), similar, {
    maxHeight: innerWidth < 600 ? 150 : 190,
    maxDot: innerWidth < 600 ? 10 : 15,
    fixed: true, // the slider must not jump up and down when the ward changes
    middle: [from, to],
    middleText: `Middle half: ${money(from)} to ${money(to)}`,
    price: known ? myPrice : null,
    priceText: `Your price: ${known ? money(myPrice) : ''}${myPrice > TOP_PRICE ? ', off this scale' : ''}`,
    label: `${many(similar.length, 'similar listing')} by price. The middle half cost ${money(from)} to ${money(to)}.`,
  });
}

function drawScale() {
  const width = $('scale').clientWidth;
  $('scale').replaceChildren(...[0, 50, 100, 150, 200].map((price) => {
    const mark = make('span', { textContent: `$${price}` });
    mark.style.left = `${place(price, width)}px`;
    return mark;
  }));
}

/* Wards compared */

const WARD_ORDER = {
  high: (a, b) => b.median - a.median || a.ward - b.ward,
  low: (a, b) => a.median - b.median || a.ward - b.ward,
  count: (a, b) => b.count - a.count || a.ward - b.ward,
  number: (a, b) => a.ward - b.ward,
};

function drawWards() {
  const wards = wardTable(listings, data.wards).sort(WARD_ORDER[$('ward-sort').value]);

  const enough = wards.filter((w) => w.count >= FEW).sort(WARD_ORDER.high);
  const [high, low] = [enough[0], enough.at(-1)];
  $('ward-summary').textContent = `Among wards with at least ${FEW} listings, the ${high.name} has the highest median price (${money(high.median)}) and the ${low.name} the lowest (${money(low.median)}).`;

  $('ward-list').replaceChildren(...wards.map((w) => {
    // The picture is 240 units wide, one for each dollar, and stretches to fit
    const lines = svg('svg', { viewBox: `0 0 ${TOP_PRICE} 24`, preserveAspectRatio: 'none', 'aria-hidden': 'true' });
    for (const price of w.prices) lines.append(svg('line', { x1: price, x2: price, y1: 5, y2: 19 }));
    lines.append(svg('line', { class: 'median', x1: w.median, x2: w.median, y1: 0, y2: 24 }));

    const button = make('button', { type: 'button' },
      make('span', { className: 'ward-name', textContent: w.name }),
      lines,
      make('span', { className: 'ward-price' }, money(w.median), make('span', { className: 'hidden-words', textContent: ' median,' })),
      make('span', { className: 'ward-count', textContent: many(w.count, 'listing') }));
    button.dataset.ward = w.ward;
    button.setAttribute('aria-pressed', w.ward === state.ward);
    return make('li', {}, button);
  }));
}

function chooseWard(ward) {
  state.ward = ward;
  state.rows = PAGE;
  $('find-ward').value = ward ?? '';
  for (const button of $('ward-list').querySelectorAll('button')) {
    button.setAttribute('aria-pressed', Number(button.dataset.ward) === ward);
  }
  drawRooms();
  drawTable();
}

/* Price by room type */

function drawRooms() {
  const shown = listings.filter((l) => state.ward === null || l.ward === state.ward);
  document.querySelector('.scope-text').textContent = state.ward === null
    ? `All ${data.wards.length} wards, ${many(shown.length, 'listing')}.`
    : `${data.wards[state.ward]} only, ${many(shown.length, 'listing')}.`;
  document.querySelector('.show-all').hidden = state.ward === null;

  const blocks = data.rooms.map((name, room) => {
    const list = shown.filter((l) => l.room === room);
    const block = make('div', { className: 'room' }, make('h3', { textContent: name }));
    if (list.length === 0) {
      block.append(make('p', { textContent: 'None in this ward.' }));
      return { block };
    }
    const [from, to] = middleOf(list);
    const strip = make('div', { className: 'strip' });
    const words = `${money(median(pricesOf(list)))} median, ${many(list.length, 'listing')}`;
    const range = list.length < FEW ? 'Too few for a reliable middle.' : `Middle half: ${money(from)} to ${money(to)}.`;
    block.append(make('p', { textContent: `${words}. ${range}` }), strip,
      make('p', { className: 'ends', ariaHidden: 'true' }, make('span', { textContent: '$0' }), make('span', { textContent: `$${TOP_PRICE}` })));
    return { block, draw: () => drawStrip(strip, list, { maxHeight: 190, maxDot: state.ward === null ? 5 : 10, middle: [from, to], label: `${name}: ${words}` }) };
  });
  $('room-strips').replaceChildren(...blocks.map((b) => b.block));
  for (const { draw } of blocks) draw?.(); // a strip can only be measured once it is on the page
}

/* Find a listing */

const TABLE_ORDER = {
  cheap: (a, b) => a.price - b.price,
  dear: (a, b) => b.price - a.price,
  reviews: (a, b) => b.reviews - a.reviews,
  newest: (a, b) => (b.lastReview ?? '').localeCompare(a.lastReview ?? ''),
  title: (a, b) => a.title.localeCompare(b.title, 'en'),
};

function found() {
  const words = $('find-title').value.trim().toLowerCase();
  const room = $('find-room').value;
  const from = Number($('find-from').value || 0);
  const to = Number($('find-to').value || Infinity);
  return listings
    .filter((l) => l.title.toLowerCase().includes(words)
      && (state.ward === null || l.ward === state.ward)
      && (room === '' || l.room === Number(room))
      && l.price >= from && l.price <= to)
    .sort(TABLE_ORDER[$('find-sort').value]);
}

function drawTable() {
  const list = found();
  $('rows').replaceChildren(...list.slice(0, state.rows).map((l) => {
    const cells = [
      ['Listing', l.title], ['Ward', data.wards[l.ward]], ['Room type', data.rooms[l.room]],
      ['Price', money(l.price), 'n price'], ['Minimum nights', l.minNights, 'n'], ['Reviews', l.reviews, 'n'],
      ['Last review', l.lastReview ? day(l.lastReview) : 'None'], ['Days not available', l.daysOff, 'n'],
    ];
    return make('tr', {}, ...cells.map(([name, value, className = '']) => {
      const cell = make('td', { className, textContent: value });
      cell.dataset.name = name; // shown beside the value on phones
      return cell;
    }));
  }));

  $('found').textContent = list.length
    ? `${many(list.length, 'listing')} found, showing ${Math.min(state.rows, list.length)}.`
    : 'No listings match. Try fewer filters or a wider price range.';
  $('table').hidden = list.length === 0;
  $('download').disabled = list.length === 0;
  $('more').hidden = list.length <= state.rows;
  $('clear').hidden = state.ward === null
    && ['find-title', 'find-room', 'find-from', 'find-to'].every((id) => $(id).value === '');
}

function download() {
  const head = ['Listing', 'Ward', 'Room type', 'Price per night (USD)', 'Minimum nights', 'Reviews', 'Last review', 'Days not available (of 365)'];
  const body = found().map((l) => [l.title, data.wards[l.ward], data.rooms[l.room], l.price, l.minNights, l.reviews, l.lastReview, l.daysOff]);
  const text = [head, ...body].map((row) => row.map(csvCell).join(',')).join('\r\n');
  // The first character tells Excel that the file is UTF-8, so accents and symbols survive
  const url = URL.createObjectURL(new Blob([`\uFEFF${text}`], { type: 'text/csv' }));
  make('a', { href: url, download: 'albany-listings.csv' }).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/* Words that need a number */

function drawNotes() {
  const filled = data.listings.filter((l) => l.price === data.filledPrice).length;
  const next = nextMostCommon();
  $('total').textContent = listings.length;
  $('filled-note').textContent = `${filled} listings cost exactly ${money(data.filledPrice)}, the median of the whole file. The next most common price appears ${next} times. Some of the ${filled} are probably missing prices that were filled in.`;
  for (const el of document.querySelectorAll('.leave-out-text')) {
    el.textContent = `Leave out the ${filled} listings at exactly ${money(data.filledPrice)}`;
  }

  const small = wardTable(listings, data.wards).filter((w) => w.count < FEW).sort((a, b) => a.count - b.count);
  const names = small.map((w) => `${w.name} (${w.count})`);
  $('small-note').textContent = `These wards have fewer than ${FEW} listings, so one listing can move the median a lot: ${names.join(', ')}.`;

  const newest = data.listings.map((l) => l.lastReview ?? '').sort().at(-1);
  $('date-note').textContent = `This is one snapshot. The newest review is from ${day(newest)}, and the page does not fetch new prices.`;
  $('clean-note').textContent = `The file was cleaned before it reached this project, and those steps are missing. The highest price is ${money(Math.max(...pricesOf(data.listings)))}, so more expensive listings may have been taken out.`;
}

function nextMostCommon() {
  const times = {};
  for (const { price } of data.listings) times[price] = (times[price] ?? 0) + 1;
  delete times[data.filledPrice];
  return Math.max(...Object.values(times));
}

/* Start */

function drawAll() {
  listings = data.listings.filter((l) => !state.leaveOut || l.price !== data.filledPrice);
  drawScale();
  drawCheck();
  drawWards();
  drawRooms();
  drawTable();
  drawNotes();
}

function fillControls() {
  const options = (names) => names.map((name, i) => new Option(name, i));
  $('my-ward').append(...options(data.wards));
  $('find-ward').append(new Option('All wards', ''), ...options(data.wards));
  $('find-room').append(new Option('Both', ''), ...options(data.rooms));
  $('my-room').append(...data.rooms.map((name, i) => make('label', {},
    make('input', { type: 'radio', name: 'my-room', value: i, checked: i === state.myRoom }),
    make('span', { textContent: name }))));
  $('my-ward').value = state.myWard;
  $('my-price').value = $('slide').value = state.myPrice;
}

function listen() {
  for (const form of [$('mine'), $('finder')]) form.addEventListener('submit', (e) => e.preventDefault());

  $('my-ward').addEventListener('change', (e) => { state.myWard = Number(e.target.value); drawCheck(); });
  $('my-room').addEventListener('change', (e) => { state.myRoom = Number(e.target.value); drawCheck(); });
  $('slide').addEventListener('input', (e) => {
    state.myPrice = Math.max(1, Number(e.target.value));
    $('my-price').value = state.myPrice;
    drawCheck();
  });
  $('my-price').addEventListener('input', (e) => {
    state.myPrice = Number(e.target.value);
    $('slide').value = state.myPrice;
    drawCheck();
  });

  for (const box of document.querySelectorAll('.leave-out')) {
    box.addEventListener('change', () => {
      state.leaveOut = box.checked;
      for (const other of document.querySelectorAll('.leave-out')) other.checked = box.checked;
      drawAll();
    });
  }

  $('ward-sort').addEventListener('change', drawWards);
  $('ward-list').addEventListener('click', (e) => {
    const button = e.target.closest('button');
    if (!button) return;
    const ward = Number(button.dataset.ward);
    chooseWard(ward === state.ward ? null : ward); // a second press lets go of it
  });
  document.querySelector('.show-all').addEventListener('click', () => {
    chooseWard(null);
    $('ward-list').querySelector('button').focus(); // the pressed button has just been hidden
  });

  $('find-ward').addEventListener('change', (e) => chooseWard(e.target.value === '' ? null : Number(e.target.value)));
  $('finder').addEventListener('input', () => { state.rows = PAGE; drawTable(); });
  $('clear').addEventListener('click', () => {
    $('finder').reset();
    chooseWard(null);
    $('find-title').focus();
  });
  $('more').addEventListener('click', () => { state.rows += PAGE; drawTable(); });
  $('download').addEventListener('click', download);

  let width = innerWidth;
  addEventListener('resize', () => {
    if (innerWidth === width) return; // phones report a resize when the address bar hides
    width = innerWidth;
    drawScale();
    drawCheck();
    drawRooms();
  });
}

try {
  data = await load();
  fillControls();
  listen();
  drawAll();
  document.fonts.ready.then(drawCheck); // the words are measured again in the right font
} catch (error) {
  console.error(error);
  $('problem').textContent = 'The listings did not load. Check your connection, then reload the page.';
  $('problem').hidden = false;
}
