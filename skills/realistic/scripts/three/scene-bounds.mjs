/** Read named Three.js objects in their current pose. Convert Y-up to Z-up metres. */
export function sceneBounds(T, parts, metresPerUnit = 1) {
    if (!(Number.isFinite(metresPerUnit) && metresPerUnit > 0)) {
        throw new Error('Expected positive metresPerUnit');
    }
    const objects = Object.entries(parts).map(([id, root]) => {
        if (!id.trim() || !root?.isObject3D)
            throw new Error('Expected named Object3D roots');
        root.updateWorldMatrix(true, true);
        const { min, max } = new T.Box3().setFromObject(root, true);
        const low = [min.x * metresPerUnit, -max.z * metresPerUnit, min.y * metresPerUnit];
        const high = [max.x * metresPerUnit, -min.z * metresPerUnit, max.y * metresPerUnit];
        if (![...low, ...high].every(Number.isFinite))
            throw new Error('Invalid bounds for ' + id);
        return { id, min: low, max: high };
    });
    if (!objects.length)
        throw new Error('Select the parts to measure');
    return { objects };
}
