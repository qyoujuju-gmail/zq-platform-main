interface Point {
  x: number;
  y: number;
}

const MIN_SEGMENT = 20;

/**
 * Compute an orthogonal (right-angle) path between two points.
 * Produces a clean L-shaped or Z-shaped connector path.
 */
export function computeOrthogonalPath(start: Point, end: Point): Point[] {
  const dx = end.x - start.x;
  const dy = end.y - start.y;

  if (Math.abs(dx) < MIN_SEGMENT && Math.abs(dy) < MIN_SEGMENT) {
    return [start, end];
  }

  // Predominantly horizontal
  if (Math.abs(dx) >= Math.abs(dy)) {
    const midX = start.x + dx / 2;
    return [
      start,
      { x: midX, y: start.y },
      { x: midX, y: end.y },
      end,
    ];
  }

  // Predominantly vertical
  const midY = start.y + dy / 2;
  return [
    start,
    { x: start.x, y: midY },
    { x: end.x, y: midY },
    end,
  ];
}

/**
 * Compute a path that avoids a rectangular obstacle.
 */
export function computeAvoidancePath(
  start: Point,
  end: Point,
  obstacles: Array<{ left: number; top: number; width: number; height: number }>,
): Point[] {
  // Simple fallback: use orthogonal path
  // Full obstacle avoidance would use A* or similar pathfinding
  return computeOrthogonalPath(start, end);
}
