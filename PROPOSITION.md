# Proposition storyscrolling — Hassan Hajjaj, My Rock Stars

Le site se lit comme un cadre de Hassan Hajjaj : des blocs de couleur pop qui se rangent au rythme du scroll, comme un égaliseur, autour de vrais portraits. Le scroll joue le rôle du beat, et le visiteur finit par mixer lui-même la musique avant de réserver.

## Concept : le scroll comme beat

Hajjaj photographie « en rythme », comme s'il dansait avec l'appareil. Chaque cran de scroll fait avancer un temps du récit, et les blocs de couleur de l'affiche se comportent comme les barres d'un égaliseur.

- **Le cadre de boîtes de conserve** devient un système graphique : des aplats qui s'empilent et encadrent les images, comme le zellige ou les Campbell's Soup de Warhol.
- **Le détournement** : « Andy Warhol » devient « Andy Wahloo » lettre par lettre.
- **Le visiteur devient musicien** : en scène 4, il mixe instruments gnawa et basse électro, comme Acid Arab.

Le bouton Billets reste visible en permanence ; la scène 5 arrive comme une récompense après le mix.

## Direction artistique (reprise du Figma)

| Élément | Valeur | Usage |
| --- | --- | --- |
| Bleu | #0342CE | Dominante, bloc du titre, encart billetterie |
| Vert | #32D32C | Support |
| Rouge | #EC2013 | Accent, bouton Billets, mots-clés |
| Jaune | #FDD60E | Bouton de réservation, points du portrait |
| Orange | #F86903 | Blocs secondaires |
| Menthe | #2DE395 | Blocs secondaires |
| Ciel | #17BCF0 | Petits blocs |
| Sirca Display | Titres | Repli web : Marcellus |
| LT Brewery | Texte | Repli web : Jost |

La scène 4 passe sur fond noir : la nuit de la lila, le rituel gnawa, où chaque couleur a un sens.
Sirca Display est une version d'essai : licence nécessaire pour une mise en ligne.

## Les 5 scènes

| Scène | Contenu | Animation au scroll | Interaction |
| --- | --- | --- | --- |
| 1. Accroche | Affiche Figma, puis bandeau de portraits | 13 blocs qui entrent un par un, travelling de portraits | Entrer avec ou sans le son |
| 2. Manifeste | Andy Warhol → Andy Wahloo, texte, parcours Larache → Londres | Lettres qui basculent, texte qui s'allume mot à mot, défilement horizontal | Lecture guidée |
| 3. Anatomie d'un portrait | Keziah Jones, 2011/1432 | 6 temps : œuvre, cadre, décor, stylisme, séance, récit | Points cliquables |
| 4. Rencontre sonore | Acid Arab, égaliseur, couleurs gnawa | Barres qui respirent au scroll | Table de mixage 4 pistes |
| 5. Infos pratiques | Dates, horaires, tarifs, accès | Bandes de couleur, encart qui monte | Réserver mon billet |

## Rythme, son et UX

- Alternance tension / respiration : scènes épinglées sur les moments forts, défilement libre entre elles.
- Le mouvement sert le sens : égaliseur, détournement, démontage du cadre.
- Le son n'est jamais imposé : le visiteur choisit d'entrer avec le son.
- Accessibilité : textes alternatifs, clavier, version sans animation (prefers-reduced-motion), mise en page mobile sous 760 px.
- Le son du prototype est synthétisé dans le navigateur ; il remplace la création d'Acid Arab, non fournie.
