import type { NearbyRanking } from "./segments";

export type Point = [number, number];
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

function nearestPin(center: Point) {
  const project = localPlane(center);
  return (coordinates: Point[]) => {
    let distance = Infinity, pin: Point = coordinates[0];
    let [x, y] = project(coordinates[0]);
    for (let i = 1; i < coordinates.length; i++) {
      const a = coordinates[i - 1], b = coordinates[i];
      const [u, v] = project(b);
      const dx = u - x, dy = v - y, length2 = dx * dx + dy * dy;
      // Project the centre onto each edge, including crossings with both ends outside.
      const t = length2 ? -(x * dx + y * dy) / length2 : 0;
      const nearest = Math.max(0, Math.min(1, t));
      const d = Math.hypot(x + nearest * dx, y + nearest * dy);
      if (d < distance) {
        distance = d;
        pin = [a[0] + nearest * (b[0] - a[0]), a[1] + nearest * (b[1] - a[1])];
      }
      x = u;
      y = v;
    }
    return distance <= nearbyRadius ? pin : null;
  };
}

export function hasNearbyRoad(roads: Record<string, { coordinates: Point[] }>, center: Point) {
  if (outsideNetwork(center)) return false;
  const nearest = nearestPin(center);
  return Object.values(roads).some(road => nearest(road.coordinates));
}

export function nearbySegments(items: NearbyRanking["items"], center: Point) {
  if (outsideNetwork(center)) return [];
  const nearest = nearestPin(center);
  return items.flatMap(({ id, road, coordinates, rawEstimate, historicalCause }) => {
    const pin = nearest(coordinates);
    return pin ? [{ id, road, pin, rawEstimate, historicalCause }] : [];
  });
}
