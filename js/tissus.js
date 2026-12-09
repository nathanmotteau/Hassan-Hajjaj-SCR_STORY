// Tissus 3D : chargement des .glb de assets/tissus/ + simulation de tissu en temps réel.
//
//   import {chargerTissus, Penderie} from './js/tissus.js';
//   const tissus = await chargerTissus(new GLTFLoader());          // 4 THREE.Mesh
//   const penderie = new Penderie(tissus, {parent: groupeDuCadre, largeur: 0.55, ...});
//   penderie.aller(i);    // paragraphe i : le tissu i descend, le précédent tombe
//   dans la boucle de rendu : penderie.update(dt)
//
// La simulation est un tissu à particules (Verlet + contraintes de distance) : le tissu
// se balance quand il descend, se plisse contre le fond, et tombe vraiment quand on le lâche.
import * as THREE from 'three';

export const NOMS = ['natte_bleue', 'natte_noire', 'natte_rose', 'coton_fleuri'];

export async function chargerTissus(loader, dossier = 'assets/tissus/', noms = NOMS) {
  const gl = await Promise.all(noms.map(n => loader.loadAsync(dossier + n + '.glb')));
  return gl.map(g => {
    let m; g.scene.traverse(o => { if (o.isMesh) m = o; });
    m.material.side = THREE.DoubleSide;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;                  // la géométrie bouge à chaque image
    return m;
  });
}

// ---------------------------------------------------------------- un tissu
export class Tissu {
  constructor(mesh, o = {}) {
    this.mesh = mesh;
    const d = mesh.geometry.userData?.grille ? mesh.geometry.userData : mesh.userData;
    [this.nx, this.ny] = d.grille;
    this.o = Object.assign({
      gravite: 9.81, amorti: 0.985, iterations: 14,
      vent: 0.35,               // souffle léger (m/s²) pour que le tissu vive
      zMin: -Infinity,          // fond de la niche (le tissu ne passe pas derrière)
      zMax: Infinity,           // ouverture de la niche (le tissu ne déborde pas devant le mur)
      xMin: -Infinity, xMax: Infinity,   // parois de la niche
      sol: -Infinity,           // plancher (−Infinity = le tissu tombe hors du cadre)
      frottement: 0.6,
      fronce: 0.8,              // la rangée du haut est resserrée (comme sur une tringle) : plis verticaux
      plis: 5,                  // nombre d'ondulations le long de la tringle
      plisAmp: 0.03,            // profondeur de ces ondulations
      basTendu: false,          // la rangée du bas est aussi tenue (le tissu passe dans une fente en bas)
      mou: 0,                   // de combien la rangée du bas remonte (mou du tissu entre les deux fentes)
    }, o);
    const pos = mesh.geometry.attributes.position;
    this.n = pos.count;
    this.repos = Float32Array.from(pos.array);           // forme à plat (sert d'origine aux épingles)
    this.p = Float32Array.from(pos.array);
    this.q = Float32Array.from(pos.array);              // position précédente
    this.epingle = new Uint8Array(this.n);
    this._epingler();
    this.tringle = new THREE.Vector3();                 // où est accrochée la rangée du haut
    // point d'accroche de chaque sommet tenu (rangée du haut, et du bas si basTendu), relatif à la tringle
    this.accroche = new Float32Array(this.n * 3);
    const bas = this.n - this.nx;
    for (let i = 0; i < this.nx; i++) {
      const u = i / (this.nx - 1), w = this.o.plisAmp * Math.sin(u * Math.PI * 2 * this.o.plis) + this.o.plisAmp;
      for (const [s, dy] of [[0, 0], [bas, this.o.mou]]) {
        const k = (s + i) * 3;
        this.accroche[k] = this.repos[k] * this.o.fronce;
        this.accroche[k + 1] = this.repos[k + 1] + dy;
        this.accroche[k + 2] = w;
      }
    }
    this.t = Math.random() * 100;
    this._contraintes();
  }

  _contraintes() {
    const c = [], nx = this.nx, ny = this.ny, r = this.repos;
    const lien = (a, b, k) => {
      const dx = r[a * 3] - r[b * 3], dy = r[a * 3 + 1] - r[b * 3 + 1], dz = r[a * 3 + 2] - r[b * 3 + 2];
      c.push(a, b, Math.hypot(dx, dy, dz), k);
    };
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) {
      const a = j * nx + i;
      if (i < nx - 1) lien(a, a + 1, 1);                         // trame
      if (j < ny - 1) lien(a, a + nx, 1);                        // chaîne
      if (i < nx - 1 && j < ny - 1) { lien(a, a + nx + 1, 0.5); lien(a + 1, a + nx, 0.5); }  // biais
      if (i < nx - 2) lien(a, a + 2, 0.12);                      // raideur au pli (léger)
      if (j < ny - 2) lien(a, a + 2 * nx, 0.12);
    }
    this.c = Float32Array.from(c);
  }

  // place le tissu tout plat, accroché à la tringle
  poser(x, y, z) {
    this.tringle.set(x, y, z);
    for (let i = 0; i < this.n; i++) {
      this.p[i * 3] = this.q[i * 3] = this.repos[i * 3] + x;
      this.p[i * 3 + 1] = this.q[i * 3 + 1] = this.repos[i * 3 + 1] + y;
      this.p[i * 3 + 2] = this.q[i * 3 + 2] = this.repos[i * 3 + 2] + z;
    }
    this._epingler();
    this._ecrire();
  }

  _epingler() {
    this.epingle.fill(0); this.epingle.fill(1, 0, this.nx);
    if (this.o.basTendu) this.epingle.fill(1, this.n - this.nx);
  }

  lacher() { this.epingle.fill(0); }

  pas(dt) {
    const { p, q, n, epingle, o } = this;
    this.t += dt;
    const g = -o.gravite * dt * dt, am = o.amorti;
    const vent = o.vent * dt * dt;
    for (let i = 0; i < n; i++) {
      const k = i * 3;
      if (epingle[i]) {
        q[k] = p[k]; q[k + 1] = p[k + 1]; q[k + 2] = p[k + 2];
        p[k] = this.accroche[k] + this.tringle.x;
        p[k + 1] = this.accroche[k + 1] + this.tringle.y;
        p[k + 2] = this.accroche[k + 2] + this.tringle.z;
        continue;
      }
      const x = p[k], y = p[k + 1], z = p[k + 2];
      const w = vent * (Math.sin(this.t * 1.3 + x * 3 + y * 2) + 0.6 * Math.sin(this.t * 2.9 - y * 5));
      p[k] += (x - q[k]) * am;
      p[k + 1] += (y - q[k + 1]) * am + g;
      p[k + 2] += (z - q[k + 2]) * am + w;
      q[k] = x; q[k + 1] = y; q[k + 2] = z;
    }
    const c = this.c, L = c.length;
    for (let it = 0; it < o.iterations; it++) {
      for (let s = 0; s < L; s += 4) {
        const a = c[s] * 3, b = c[s + 1] * 3, r0 = c[s + 2], k = c[s + 3];
        const dx = p[b] - p[a], dy = p[b + 1] - p[a + 1], dz = p[b + 2] - p[a + 2];
        const d = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1e-6;
        const ia = epingle[c[s]] ? 0 : 1, ib = epingle[c[s + 1]] ? 0 : 1;
        const sw = ia + ib; if (!sw) continue;
        const f = k * (d - r0) / d / sw;
        p[a] += dx * f * ia; p[a + 1] += dy * f * ia; p[a + 2] += dz * f * ia;
        p[b] -= dx * f * ib; p[b + 1] -= dy * f * ib; p[b + 2] -= dz * f * ib;
      }
      // fond et plancher
      for (let i = 0; i < n; i++) {
        const k = i * 3;
        if (p[k + 2] < o.zMin) { p[k + 2] = o.zMin; p[k] -= (p[k] - q[k]) * o.frottement * 0.1; }
        if (p[k + 2] > o.zMax) p[k + 2] = o.zMax;
        if (p[k] < o.xMin) p[k] = o.xMin; else if (p[k] > o.xMax) p[k] = o.xMax;
        if (p[k + 1] < o.sol) {
          p[k + 1] = o.sol;
          p[k] -= (p[k] - q[k]) * o.frottement; p[k + 2] -= (p[k + 2] - q[k + 2]) * o.frottement;
        }
      }
    }
    this._ecrire();
  }

  _ecrire() {
    const g = this.mesh.geometry;
    g.attributes.position.array.set(this.p);
    g.attributes.position.needsUpdate = true;
    g.computeVertexNormals();
    g.computeBoundingSphere();
  }

  // point le plus haut du tissu (pour savoir s'il est sorti du cadre)
  haut() { let m = -Infinity; for (let i = 1; i < this.p.length; i += 3) m = Math.max(m, this.p[i]); return m; }
}

// ------------------------------------------------- la niche et ses tissus
// Un seul tissu visible à la fois. aller(i) : le tissu i descend du haut du cadre
// pendant que le précédent est lâché et tombe.
export class Penderie {
  constructor(meshes, o = {}) {
    this.o = Object.assign({
      parent: null,          // THREE.Object3D du cadre (repère local : x à droite, y en haut, z vers nous)
      largeur: 1,            // largeur voulue du tissu (unités de la scène) : tout est mis à l'échelle
      haut: 0,               // y de la tringle quand le tissu est en place (haut du cadre)
      depart: 1.8,           // de combien plus haut il part (caché au-dessus du cadre)
      z: 0.02,               // distance au fond
      fond: 0,               // z du fond de la niche
      sol: -Infinity,        // y du bas de la niche si l'on veut que le tissu s'y affaisse
      ouverture: Infinity,   // z de l'ouverture de la niche (le tissu reste derrière)
      demiLargeur: Infinity, // demi-largeur intérieure de la niche (parois)
      fronce: 0.8,           // resserrement de la rangée du haut (1 = tendu sur toute la largeur)
      tissu: {},             // autres réglages passés à chaque Tissu (plis, plisAmp, basTendu, mou, vent...)
      duree: 1.4,            // secondes de la descente
      echelleTemps: 1,
    }, o);
    const s = this.o.largeur;                          // tissu modélisé 1 m de large
    this.groupe = new THREE.Group();
    this.groupe.scale.setScalar(s);
    (this.o.parent || o.scene)?.add(this.groupe);
    // la simulation tourne en mètres dans le repère du groupe
    const loc = v => v / s;
    this.tissus = meshes.map(m => {
      const t = new Tissu(m, { zMin: loc(this.o.fond) + 0.004, sol: loc(this.o.sol), fronce: this.o.fronce,
        ...this.o.tissu, zMax: loc(this.o.ouverture) - 0.01, xMin: -loc(this.o.demiLargeur) + 0.005, xMax: loc(this.o.demiLargeur) - 0.005 });
      m.visible = false;
      this.groupe.add(m);
      return t;
    });
    this.loc = loc;
    this.actuel = -1;
    this.anims = [];
  }

  aller(i) {
    i = ((i % this.tissus.length) + this.tissus.length) % this.tissus.length;
    if (i === this.actuel) return;
    const o = this.o, L = this.loc;
    for (const t of this.tissus) if (t.tombe) t.mesh.visible = false;   // tas précédent : on le retire
    if (this.actuel >= 0) {
      const ancien = this.tissus[this.actuel];
      ancien.lacher();
      ancien.tombe = true;
    }
    const t = this.tissus[i];
    t.tombe = false;
    t.poser(0, L(o.haut + o.depart), L(o.z));
    t.mesh.visible = true;
    t.descente = { t: 0, de: L(o.haut + o.depart), a: L(o.haut) };
    this.actuel = i;
  }

  suivant() { this.aller(this.actuel + 1); }

  update(dt) {
    dt = Math.min(dt, 1 / 30) * this.o.echelleTemps;
    const sous = 2, h = dt / sous;
    for (const t of this.tissus) {
      if (!t.mesh.visible) continue;
      if (t.descente) {
        const d = t.descente; d.t += dt / this.o.duree;
        const k = Math.min(d.t, 1), e = 1 - Math.pow(1 - k, 3);   // freine en arrivant
        t.tringle.y = d.de + (d.a - d.de) * e;
        if (k >= 1) t.descente = null;
      }
      for (let s = 0; s < sous; s++) t.pas(h);
      // tissu tombé hors du cadre : on le cache
      if (t.tombe && t.haut() < this.loc(this.o.haut) - 4) t.mesh.visible = false;
    }
  }
}
