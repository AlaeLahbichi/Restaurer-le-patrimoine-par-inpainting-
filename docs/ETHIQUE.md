# Réflexion éthique

## 1. Une proposition, pas une vérité

Un modèle d'inpainting **invente** le contenu de la zone manquante à partir de ce qu'il a vu pendant l'entraînement. Pour le patrimoine, c'est le risque principal : une restauration numérique peut être prise pour l'état d'origine de l'œuvre.

**Ce que nous faisons :**
- le modèle donne **4 propositions** et non une seule « bonne réponse » : cela montre qu'il y a de l'incertitude ;
- la démo affiche toujours l'entrée abîmée à côté des propositions ;
- nous recommandons de marquer toute image restaurée comme *« reconstruction générée par IA »* et de conserver l'original.

## 2. Respect de la culture et des artisans

Le zellige est un savoir-faire marocain transmis par les maâlems. Le modèle n'a pas pour but de remplacer l'artisan : c'est un outil d'**aide à la décision** (visualiser des hypothèses de restauration, documenter un motif abîmé). Une vraie restauration doit être validée par des experts du patrimoine.

## 3. Données et licences

- Jeu Kaggle sous licence DbCL-1.0 ; les images ne sont pas redistribuées dans le dépôt.
- Les images d'origine viennent du web : nous ne garantissons pas la licence de chaque image prise séparément. Usage pédagogique uniquement.
- Aucune personne n'apparaît dans les images : pas de données personnelles.

## 4. Biais

- Le jeu contient environ 63 % de zelliges et 37 % d'autres carreaux (surtout des azulejos). Le modèle peut donc « azulejiser » un zellige (bleus et motifs floraux).
- Les styles régionaux (Fès, Meknès, Marrakech, Tétouan) ne sont pas identifiés : le modèle ne sait pas respecter une tradition locale.
- En 128 × 128, les petits détails (joints, émail, fissures) sont perdus.

## 5. Mauvais usages possibles

- Faire passer une image modifiée pour une photo authentique (faux état d'un monument, fausse preuve).
- Effacer un élément d'une image de façon trompeuse.

Ces risques restent faibles avec un modèle 128 × 128 entraîné sur des motifs, mais la règle reste la même : **transparence sur l'origine générée de l'image**.

## 6. Coût environnemental

Entraînement total d'environ 1 h 30 sur un GPU portable (Apple M3 Pro) ou un GPU T4. Pas de grand modèle pré-entraîné. L'empreinte est faible.
