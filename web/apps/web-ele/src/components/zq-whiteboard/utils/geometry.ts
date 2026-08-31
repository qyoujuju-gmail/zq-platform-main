interface Point {
  x: number;
  y: number;
}

interface Rect {
  left: number;
  top: number;
  width: number;
  height: number;
}

export function distance(a: Point, b: Point): number {
  return Math.hypot(b.x - a.x, b.y - a.y);
}

export function midpoint(a: Point, b: Point): Point {
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}

export function angleBetween(a: Point, b: Point): number {
  return Math.atan2(b.y - a.y, b.x - a.x);
}

export function pointInRect(p: Point, r: Rect): boolean {
  return (
    p.x >= r.left &&
    p.x <= r.left + r.width &&
    p.y >= r.top &&
    p.y <= r.top + r.height
  );
}

export function rectsOverlap(a: Rect, b: Rect): boolean {
  return !(
    a.left + a.width < b.left ||
    b.left + b.width < a.left ||
    a.top + a.height < b.top ||
    b.top + b.height < a.top
  );
}

export function rectCenter(r: Rect): Point {
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}

export function expandRect(r: Rect, padding: number): Rect {
  return {
    left: r.left - padding,
    top: r.top - padding,
    width: r.width + padding * 2,
    height: r.height + padding * 2,
  };
}

export function clamp(val: number, min: number, max: number): number {
  return Math.min(Math.max(val, min), max);
}

/**
 * Get the closest point on a rectangle's border to a given point.
 */
export function closestPointOnRect(p: Point, r: Rect): Point {
  const cx = clamp(p.x, r.left, r.left + r.width);
  const cy = clamp(p.y, r.top, r.top + r.height);
  return { x: cx, y: cy };
}
