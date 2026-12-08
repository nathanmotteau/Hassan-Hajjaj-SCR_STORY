# Hassan Hajjaj, My Rock Stars — storyscrolling

Prototype de site storyscrolling pour l'exposition « Hassan Hajjaj, My Rock Stars » (Musée de la musique, Philharmonie de Paris, 22/09/2026 – 25/04/2027).
Projet étudiant, workshop LISAA. Site non officiel, usage strictement pédagogique.

## Lancer le site

Servir le dossier avec un petit serveur local (obligatoire pour la map 3D) :

```
python3 -m http.server 8000
```

puis aller sur http://localhost:8000.

## Structure

- `index.html` : la page (HTML, CSS et JavaScript), 5 scènes
- `js/` : GSAP 3.12.5 et ScrollTrigger ; `js/three/` : three.js 0.180 et Spark 2.4 (rendu des gaussian splats)
- `assets/morden.sog` : gaussian splat de Morden (Londres), capture Polycam, scène 2
- `img/` : visuels du dossier de presse (crédits en pied de page)
- `PROPOSITION.md` : concept, DA, scènes, choix de rythme

## Les 5 scènes

1. Accroche sensorielle : l'affiche Figma se construit bloc par bloc
2. Manifeste : « Andy Warhol » devient « Andy Wahloo », parcours Larache → Londres
3. Anatomie d'un portrait : Keziah Jones se démonte en 6 temps
4. Rencontre sonore : table de mixage gnawa × électro (son synthétisé)
5. Informations pratiques et billetterie
