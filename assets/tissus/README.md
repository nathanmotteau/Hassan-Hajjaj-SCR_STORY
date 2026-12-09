# Tissus 3D (niche de droite)

Quatre tissus recréés d'après les photos de Nathan, prêts pour three.js.

| Fichier | Tissu | Poids |
|---|---|---|
| `natte_bleue.glb` | natte tissée bleue et crème, médaillon fleur, losanges, bords dorés | 1,8 Mo |
| `natte_noire.glb` | natte noire mouchetée, papillons et fleurs orange | 1,7 Mo |
| `natte_rose.glb` | natte rose fuchsia, petits losanges rouges, bandes de chevrons | 1,6 Mo |
| `coton_fleuri.glb` | coton imprimé crème, bouquets de roses, feuilles bleu nuit | 1,4 Mo |

## Ce que contient chaque .glb

- Une grille de tissu de 1 m × 1,5 m, 33 × 49 sommets (≈ 3 000 triangles), origine au milieu
  du bord haut (le point d'accroche), le tissu pend vers −Y, face visible vers +Z.
  `mesh.userData.grille = [33, 49]` donne la taille de la grille.
- Un matériau PBR double face : couleur, relief (normal map), ORM (occlusion + rugosité),
  et un velouté de tissu (`KHR_materials_sheen`, lu par `GLTFLoader` en `MeshPhysicalMaterial`).
  Textures 1024 × 1536 embarquées en JPEG.
- Les nattes sont des lanières plastique tissées : chaque point du motif est une lanière bombée,
  pincée par les fils de chaîne, brillante sur le dessus. Le coton est une toile fine, mate.

## Le mouvement

`js/tissus.js` fait le tissu en temps réel (particules + contraintes, comme un vrai tissu) :
la rangée du haut est accrochée à une tringle légèrement resserrée (plis verticaux),
le tissu se balance quand il descend, touche le fond de la niche sans le traverser,
et quand on le lâche il tombe et s'affaisse sur le plancher (ou sort du cadre si on n'en met pas).

```js
import {chargerTissus, Penderie} from './js/tissus.js';
const tissus = await chargerTissus(new GLTFLoader());
const penderie = new Penderie(tissus, {
  parent: groupeNiche,   // repère de la niche : x à droite, y vers le haut de l'écran, z vers la caméra
  largeur: 0.55,         // largeur du tissu dans les unités de la scène
  haut: 0.4,             // y de la tringle quand le tissu est en place
  fond: 0, z: 0.02,      // fond de la niche et écart au fond
  sol: -0.45,            // plancher de la niche (ou -Infinity pour qu'il sorte du cadre)
});
penderie.aller(i);       // paragraphe i : le tissu i descend, le précédent tombe
// boucle de rendu : penderie.update(dt)
```

Dans la scène du site la caméra regarde le mur d'en haut : il suffira de tourner `groupeNiche`
pour que son y local soit le haut de l'écran ; la gravité suit ce repère.

Page d'essai : `tissus.html` (à côté de `index.html`, qui n'est pas modifié).

## Refaire les fichiers

```
python3 source/tissus/textures.py   # textures (numpy + Pillow), motifs redessinés
python3 source/tissus/glb.py        # assemble les 4 .glb
```
