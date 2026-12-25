// The sums behind the page. Nothing here touches the screen, so each part can be checked by itself.

export const FEW = 10; // below this many listings, a comparison is only a rough guide

// The file keeps each listing as a plain list to stay small. This gives every value its name back
export async function load() {
  const response = await fetch('listings.json');
  if (!response.ok) throw new Error('listings.json is missing');
  const data = await response.json();
  data.listings = data.rows.map((row) =>
    Object.fromEntries(data.columns.map((column, i) => [column, row[i]])));
  return data;
}

// The value a given part of the way through the sorted prices, worked out the same way as pandas
export function quantile(prices, part) {
  const sorted = [...prices].sort((a, b) => a - b);
  const place = (sorted.length - 1) * part;
  const below = Math.floor(place);
  const above = Math.ceil(place);
  return sorted[below] + (sorted[above] - sorted[below]) * (place - below);
}

export const median = (prices) => quantile(prices, 0.5);

// Same ward and room type. If that is too few, the same room type in every ward
export function findSimilar(listings, ward, room) {
  const sameRoom = listings.filter((l) => l.room === room);
  const sameWard = sameRoom.filter((l) => l.ward === ward);
  const widened = sameWard.length < FEW;
  return { similar: widened ? sameRoom : sameWard, inWard: sameWard.length, widened };
}

export function compare(price, similar) {
  return {
    count: similar.length,
    cheaper: similar.filter((l) => l.price < price).length,
    same: similar.filter((l) => l.price === price).length,
  };
}

export function sentence({ count, cheaper }) {
  if (cheaper === 0) return `None of the ${count} similar listings cost less`;
  if (cheaper === count) return `Higher than all ${count} similar listings`;
  const percent = (cheaper / count) * 100;
  let words = `${Math.round(percent)}%`;
  if (percent < 1) words = 'less than 1%';
  if (percent > 99) words = 'more than 99%';
  return `Higher than ${words} of ${count} similar listings`;
}

export function wardTable(listings, wards) {
  return wards
    .map((name, ward) => {
      const prices = listings.filter((l) => l.ward === ward).map((l) => l.price);
      return { ward, name, prices, count: prices.length, median: median(prices) };
    })
    .filter((w) => w.count > 0);
}

// A spreadsheet runs any cell that starts with one of these signs, so a quote mark goes in front
export function csvCell(value) {
  let text = String(value ?? '');
  if (typeof value === 'string' && /^\s*[=+\-@]/.test(text)) text = `'${text}`;
  return `"${text.replaceAll('"', '""')}"`;
}
