export type Point = [number, number];
export type Area = { id: string; name: string; longitude: number; latitude: number };
export type AreaForecast = { start: number; decision: number; items: (Area & { rawEstimate: number | null })[] };
export const nearbyRadius = 10_000;
export const minimumEstimate = 0.3;
const rad = Math.PI / 180;

// Spherical azimuthal equidistant projection centred on the selected point, in metres.
function localPlane([lon, lat]: Point) {
  const sin = Math.sin(lat * rad), cos = Math.cos(lat * rad);
  return ([x, y]: Point): Point => {
    const delta = (x - lon) * rad, phi = y * rad;
    const east = Math.cos(phi) * Math.sin(delta), z = Math.cos(phi) * Math.cos(delta);
    const north = cos * Math.sin(phi) - sin * z;
    const s = Math.hypot(east, north);
    const k = s ? 6371008.8 * Math.atan2(s, sin * Math.sin(phi) + cos * z) / s : 1;
    return [east * k, north * k];
  };
}

export function outsideNetwork(center: Point) {
  // The verified network lies inside 106.29–107.08 E, 10.3–11.21 N. Allow >10 km on every side.
  return center[0] < 106.18 || center[0] > 107.19 || center[1] < 10.19 || center[1] > 11.32;
}

function intersects(center: Point, radius: number) {
  const project = localPlane(center);
  return (coordinates: Point[]) => {
    let [x, y] = project(coordinates[0]);
    for (let i = 1; i < coordinates.length; i++) {
      const [u, v] = project(coordinates[i]);
      const dx = u - x, dy = v - y, length2 = dx * dx + dy * dy;
      // Project the centre onto each edge, including crossings with both ends outside.
      const t = length2 ? -(x * dx + y * dy) / length2 : 0;
      const nearest = Math.max(0, Math.min(1, t));
      if (Math.hypot(x + nearest * dx, y + nearest * dy) <= radius) return true;
      x = u;
      y = v;
    }
    return false;
  };
}

export function hasNearbyRoad(roads: Record<string, { coordinates: Point[] }>, center: Point) {
  if (outsideNetwork(center)) return false;
  const within = intersects(center, nearbyRadius);
  return Object.values(roads).some(road => within(road.coordinates));
}

export function closestArea(areas: Area[], point: Point) {
  const project = localPlane(point);
  let best: Area | undefined, distance = nearbyRadius;
  for (const area of areas) {
    const d = Math.hypot(...project([area.longitude, area.latitude]));
    if (d <= distance) { best = area; distance = d; }
  }
  return best;
}

export function areaEstimates(areas: Area[], segments: { coordinates: Point[]; rawEstimate: number }[]) {
  const items: AreaForecast["items"] = areas.map(area => ({ ...area, rawEstimate: null }));
  const within = areas.map(a => intersects([a.longitude, a.latitude], 1000));
  for (const { coordinates, rawEstimate } of segments) {
    let west = Infinity, east = -Infinity, south = Infinity, north = -Infinity;
    for (const [x, y] of coordinates) {
      west = Math.min(west, x); east = Math.max(east, x);
      south = Math.min(south, y); north = Math.max(north, y);
    }
    // At HCMC latitudes 0.01° on either axis exceeds 1 km. Check edges after this coarse filter.
    for (let i = 0; i < items.length; i++) {
      const a = items[i];
      if (a.longitude < west - 0.01 || a.longitude > east + 0.01 ||
          a.latitude < south - 0.01 || a.latitude > north + 0.01 ||
          (a.rawEstimate !== null && a.rawEstimate >= rawEstimate)) continue;
      if (within[i](coordinates)) a.rawEstimate = rawEstimate;
    }
  }
  return items;
}
