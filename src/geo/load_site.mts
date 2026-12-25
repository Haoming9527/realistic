import type { Group, Line, Mesh, Points } from 'three';

export type ENU = readonly [east: number, north: number, up: number];

export type SiteObject = {
  name: string;
  vertices: readonly ENU[];
} & (
  | { kind: 'points'; faces?: readonly [] }
  | { kind: 'line'; faces?: readonly [] }
  | { kind: 'mesh'; faces: readonly (readonly number[])[] }
);

export interface SiteData {
  units: 'ENU metres';
  origin: readonly [longitude: number, latitude: number, height: number];
  objects: readonly SiteObject[];
}

// ENU metres become east/up/south, preserving handedness.
export function loadSite(T: typeof import('three'), data: SiteData): Group {
  if (data.units !== "ENU metres") throw Error("Expected ENU metres");
  const group = new T.Group();
  group.userData.origin = data.origin;
  const surface = new T.MeshStandardMaterial({ side: T.DoubleSide });
  const line = new T.LineBasicMaterial({ color: 0x50bbff });
  const points = new T.PointsMaterial({ size: 0.08, color: 0xffbb66 });
  for (const item of data.objects) {
    const positions = item.vertices.map(([x, y, z]) => new T.Vector3(x, z, -y));
    const geometry = new T.BufferGeometry().setFromPoints(positions);
    let object: Points | Line | Mesh;
    if (item.kind === 'points') object = new T.Points(geometry, points);
    else if (item.kind === 'line') object = new T.Line(geometry, line);
    else {
      const indices: number[] = [];
      for (const face of item.faces) {
        // Project onto the dominant plane so even vertical walls triangulate.
        const normal = new T.Vector3();
        for (let i=0; i<face.length; i++) {
          const p = positions[face[i]], q = positions[face[(i+1)%face.length]];
          normal.add(new T.Vector3().crossVectors(p, q));
        }
        if (!normal.lengthSq()) throw Error('Degenerate face in ' + item.name);
        const axis = normal.toArray().map(Math.abs);
        const drop = axis.indexOf(Math.max(...axis));
        const flat = face.map(i => new T.Vector2(
          positions[i].getComponent((drop+1)%3), positions[i].getComponent((drop+2)%3)));
        const tris = T.ShapeUtils.triangulateShape(flat, []);
        if (!tris.length) throw Error('Untriangulable face in ' + item.name);
        for (const tri of tris) {
          if (normal.getComponent(drop) < 0) tri.reverse();
          indices.push(...tri.map(i => face[i]));
        }
      }
      geometry.setIndex(indices);
      const flat = geometry.toNonIndexed();
      flat.computeVertexNormals();
      object = new T.Mesh(flat, surface);
    }
    object.name = item.name;
    group.add(object);
  }
  return group;
}

// Use an untriangulated survey point or line. Mesh indices can change during import.
export function checkControl(
  object: Points | Line | Mesh,
  vertex: number,
  expectedENU: ENU,
  tolerance: number,
): number {
  const positions = object.geometry.attributes.position;
  if (!Number.isInteger(vertex) || vertex < 0 || vertex >= positions.count)
    throw Error("Missing control vertex");
  if (!Number.isFinite(tolerance) || tolerance < 0)
    throw Error("Expected a nonnegative finite tolerance in metres");
  const p = object.localToWorld(object.position.clone().fromBufferAttribute(positions, vertex));
  const [east, north, up] = expectedENU;
  const error = Math.hypot(p.x - east, -p.z - north, p.y - up);
  if (!(error <= tolerance)) throw Error(`Control error ${error.toFixed(5)} m exceeds ${tolerance} m`);
  return error;
}
