"""Assemble chaque tissu en .glb (grille de tissu + matériau PBR + textures embarquées).

Lancer après textures.py :  python3 source/tissus/glb.py
Sortie : assets/tissus/<nom>.glb

Le maillage est une grille régulière, origine au milieu du bord haut (là où on l'accroche),
le tissu pend vers -Y, face visible vers +Z. La taille de la grille est notée dans
mesh.extras (three.js : mesh.userData) pour que js/tissus.js retrouve les rangées.
"""
import json, os, struct
import numpy as np

ICI = os.path.dirname(__file__)
TEX = os.path.join(ICI, 'textures')
OUT = os.path.join(ICI, '..', '..', 'assets', 'tissus')

LARGEUR, HAUTEUR = 1.0, 1.5        # mètres (ratio des textures 1024 x 1536)
NX, NY = 32, 48                    # segments : 33 x 49 = 1617 sommets

TISSUS = {
    # nom : (couleur du reflet velouté, rugosité du velouté, rugosité ×, nom affiché)
    'natte_bleue':  ((0.35, 0.40, 0.50), 0.45, 1.0, 'Natte bleue et crème'),
    'natte_noire':  ((0.30, 0.25, 0.20), 0.45, 1.0, 'Natte noire aux papillons'),
    'natte_rose':   ((0.55, 0.30, 0.38), 0.45, 1.0, 'Natte rose'),
    'coton_fleuri': ((0.75, 0.68, 0.58), 0.60, 1.0, 'Coton fleuri'),
}


def grille():
    xs = np.linspace(-LARGEUR / 2, LARGEUR / 2, NX + 1)
    ys = np.linspace(0, -HAUTEUR, NY + 1)
    X, Y = np.meshgrid(xs, ys)
    pos = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3).astype(np.float32)
    nor = np.tile(np.array([0, 0, 1], np.float32), (len(pos), 1))
    U, V = np.meshgrid(np.linspace(0, 1, NX + 1), np.linspace(0, 1, NY + 1))
    uv = np.stack([U, V], -1).reshape(-1, 2).astype(np.float32)
    idx = []
    w = NX + 1
    for j in range(NY):
        for i in range(NX):
            a, b, c, d = j * w + i, (j + 1) * w + i, j * w + i + 1, (j + 1) * w + i + 1
            idx += [a, b, c, c, b, d]
    return pos, nor, uv, np.array(idx, np.uint16)


def pad4(b, fill=b'\0'):
    return b + fill * ((4 - len(b) % 4) % 4)


def build(nom, sheen, sheen_r, _r, titre):
    pos, nor, uv, idx = grille()
    blobs, views, acc = [], [], []
    off = 0

    def add(data, target=None):
        nonlocal off
        data = pad4(data)
        v = {'buffer': 0, 'byteOffset': off, 'byteLength': len(data)}
        if target: v['target'] = target
        views.append(v); blobs.append(data); off += len(data)
        return len(views) - 1

    def accessor(arr, ctype, typ, target, minmax=False):
        a = {'bufferView': add(arr.tobytes(), target), 'componentType': ctype,
             'count': len(arr), 'type': typ}
        if minmax:
            a['min'] = arr.min(0).tolist(); a['max'] = arr.max(0).tolist()
        acc.append(a)
        return len(acc) - 1

    P = accessor(pos, 5126, 'VEC3', 34962, True)
    N = accessor(nor, 5126, 'VEC3', 34962)
    T = accessor(uv, 5126, 'VEC2', 34962)
    I = accessor(idx, 5123, 'SCALAR', 34963)

    images = []
    for kind in ('couleur', 'normale', 'orm'):
        with open(f'{TEX}/{nom}_{kind}.jpg', 'rb') as f:
            images.append({'bufferView': add(f.read()), 'mimeType': 'image/jpeg', 'name': f'{nom}_{kind}'})

    gltf = {
        'asset': {'version': '2.0', 'generator': 'source/tissus/glb.py'},
        'extensionsUsed': ['KHR_materials_sheen'],
        'scene': 0,
        'scenes': [{'nodes': [0]}],
        'nodes': [{'name': nom, 'mesh': 0}],
        'meshes': [{'name': nom, 'primitives': [{
            'attributes': {'POSITION': P, 'NORMAL': N, 'TEXCOORD_0': T},
            'indices': I, 'material': 0}],
            'extras': {'tissu': titre, 'grille': [NX + 1, NY + 1],
                       'largeur': LARGEUR, 'hauteur': HAUTEUR, 'accroche': 'rangée du haut (y = 0)'}}],
        'materials': [{
            'name': nom, 'doubleSided': True,
            'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}, 'metallicFactor': 0.0,
                                     'roughnessFactor': 1.0, 'metallicRoughnessTexture': {'index': 2}},
            'normalTexture': {'index': 1, 'scale': 1.0},
            'occlusionTexture': {'index': 2, 'strength': 0.8},
            'extensions': {'KHR_materials_sheen': {'sheenColorFactor': list(sheen),
                                                   'sheenRoughnessFactor': sheen_r}}}],
        'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}],
        'images': images,
        'textures': [{'sampler': 0, 'source': i} for i in range(3)],
        'accessors': acc, 'bufferViews': views,
    }
    binb = b''.join(blobs)
    gltf['buffers'] = [{'byteLength': len(binb)}]
    js = pad4(json.dumps(gltf, separators=(',', ':')).encode(), b' ')
    total = 12 + 8 + len(js) + 8 + len(binb)
    os.makedirs(OUT, exist_ok=True)
    with open(f'{OUT}/{nom}.glb', 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)
    print(f'{nom}.glb  {total / 1e6:.2f} Mo')


if __name__ == '__main__':
    for k, v in TISSUS.items():
        build(k, *v)
