// Conservative preflight of required subjects. No renderer, canvas or pixel readback.
export function frameSubjects(T, camera, subjects, { width, height, margin = 0 } = {}) {
  if (!(camera?.isPerspectiveCamera || camera?.isOrthographicCamera) ||
      ![width, height, margin].every(Number.isFinite) || margin < 0 ||
      2 * margin >= Math.min(width, height)) {
    throw new Error('Expected a camera, pixel width and height and a safe margin in pixels');
  }
  camera.updateProjectionMatrix();
  camera.updateWorldMatrix(true, false);
  const { near, far } = camera;
  if (!Number.isFinite(near) || !(far > near) || (camera.isPerspectiveCamera && near <= 0)) {
    throw new Error('Invalid camera clipping planes');
  }
  const inspect = root => {
    const absent = reason => ({ fits: false, bounds: null, warnings: [reason] });
    if (!root?.isObject3D) return absent('missing');
    for (let p = root; p; p = p.parent) if (!p.visible) return absent('hidden');
    root.updateWorldMatrix(true, true);
    const box = new T.Box3();
    root.traverseVisible(obj => {
      if (!obj.geometry || !camera.layers.test(obj.layers)) return;
      const source = obj.boundingBox !== undefined ? obj : obj.geometry;
      if (!source.boundingBox) source.computeBoundingBox();
      box.union(source.boundingBox.clone().applyMatrix4(obj.matrixWorld));
    });
    if (box.isEmpty()) return absent('no visible geometry');
    const corners = Array.from({ length: 8 }, (_, i) => new T.Vector3(
      (i & 1 ? box.max : box.min).x,
      (i & 2 ? box.max : box.min).y,
      (i & 4 ? box.max : box.min).z,
    ).applyMatrix4(camera.matrixWorldInverse));
    const depths = corners.map(p => -p.z);
    const lo = Math.min(...depths), hi = Math.max(...depths);
    if (![lo, hi].every(Number.isFinite)) return absent('invalid geometry');
    if (hi < near) return absent(hi <= 0 ? 'behind camera' : 'before near plane');
    if (lo > far) return absent('beyond far plane');

    // Intersect each of the 12 edges with the depth slab before perspective division.
    const points = corners.filter(p => -p.z >= near && -p.z <= far);
    const warnings = [];
    for (const depth of [near, far]) {
      if (!(lo < depth && depth < hi)) continue;
      warnings.push(depth === near ? 'near plane cut' : 'far plane cut');
      corners.forEach((a, i) => {
        for (const bit of [1, 2, 4]) {
          if (i & bit) continue;
          const b = corners[i | bit];
          if ((a.z + depth) * (b.z + depth) < 0) {
            points.push(a.clone().lerp(b, (-depth - a.z) / (b.z - a.z)));
          }
        }
      });
    }
    const pixels = new T.Box2();
    for (const p of points) {
      p.applyMatrix4(camera.projectionMatrix);
      pixels.expandByPoint(new T.Vector2((1 + p.x) * width / 2, (1 - p.y) * height / 2));
    }
    const { min: {x: left, y: top}, max: {x: right, y: bottom} } = pixels;
    if (![left, top, right, bottom].every(Number.isFinite)) return absent('invalid projection');
    if (right <= 0 || left >= width || bottom <= 0 || top >= height) warnings.push('offscreen');
    else {
      const gap = Math.min(left, top, width - right, height - bottom);
      if (gap < -1e-6) warnings.push('cropped');
      else if (gap < margin - 1e-6) warnings.push('inside margin');
    }
    return { fits: !warnings.length, bounds: [left, top, right, bottom], warnings };
  };
  return Object.fromEntries(Object.entries(subjects).map(([key, obj]) => [key, inspect(obj)]));
}
