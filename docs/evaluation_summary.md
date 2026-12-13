# Résultats d'évaluation (résumé pour l'interface)

Chaque nombre vient d'un fichier du dépôt, nommé à côté. Aucune validation par un pharmacien.
Les jeux de développement et les questions neuves sont séparés. Aucun résultat ne prouve qu'une méthode en vaut une autre.

## 1. Jeu de développement

**Recherche de passages, 21 questions annotées** (`docs/retrieval_results.md`, `docs/retrieval_embeddings.md`).
Mesure : un passage de référence est parmi les 3 premiers. Ligne réaliste = sans filtre.

| Mode | BM25 | Embeddings | Hybride |
|---|---|---|---|
| Sans filtre (réaliste) | 7 sur 21 (33 %) | 9 sur 21 (43 %) | 8 sur 21 (38 %) |
| Filtre médicament (oracle) | 7 sur 21 | 10 sur 21 | 9 sur 21 |
| Filtre catégorie (oracle) | 13 sur 21 | 16 sur 21 | 14 sur 21 |
| Médicament + catégorie (oracle) | 16 sur 21 | 18 sur 21 | 17 sur 21 |

Les lignes « oracle » prennent le médicament et la catégorie dans l'annotation, pas dans le système.
Un résultat avec 3 passages ou moins dans le pool est garanti par la taille du pool.
Le rejeu local des embeddings (11/12/2026) donne les mêmes valeurs que ce tableau.

**Option graphe, mêmes 21 questions** (`scripts/compare_graph.py`, recherche seule, sans appel au modèle) :

| Mode | BM25 | Embeddings | Hybride | Graphe + BM25 | Graphe + embeddings | Graphe + hybride |
|---|---|---|---|---|---|---|
| Sans filtre | 7 sur 21 (33 %) | 9 sur 21 (43 %) | 8 sur 21 (38 %) | 8 sur 21 (38 %) | 9 sur 21 (43 %) | 8 sur 21 (38 %) |
| Filtre détecté par le système (réaliste) | 13 sur 21 (62 %) | 17 sur 21 (81 %) | 14 sur 21 (67 %) | 14 sur 21 (67 %) | 17 sur 21 (81 %) | 14 sur 21 (67 %) |

Le graphe n'agit que sur 3 questions sur 21 (q22, q30, q31). BM25 gagne 1 question sur 21 dans chaque mode (en filtre détecté : q31) ; embeddings et hybride ne changent pas.
Pour les questions d'interaction, le graphe ajoute les lignes ANSM dont il est construit : ce n'est pas une preuve indépendante. Les lignes « oracle » ne sont pas mesurées avec le graphe. Un seul passage, jeu de développement.
**Normaliseur de noms, 91 variantes** (`eval/results/normalizer_v1.md`) :
82 sur 91 (90,1 %) corrects, 9 signalés, 0 erreur silencieuse. Sur les 55 variantes de médicaments pilotes : 49 sur 55 (89,1 %).

**Modèle seul sans sources, 5 questions partagées** (`eval/results/baseline5.md`) :
28 affirmations relues à la main : 10 correctes, 4 fausses, 14 non vérifiables.
Lecture informelle, un annotateur ; aucun taux de précision n'est annoncé.

**Modèle seul, une question par médicament pilote** (`eval/results/baseline_llm_alone.md`) :
8 réponses sur 10 contiennent des affirmations cliniques sans source, 2 sur 10 des doses sans source, 1 réponse vide, 1 coupée.
Seule 1 réponse sur 10 a pu être comparée à la feuille de nomenclature.

## 2. Questions neuves (tenues à l'écart)

**Normaliseur sur 30 variantes écrites par M2** (`eval/results/normalizer_heldout30.md`, lancé une fois le 03/12/2026) :
27 notées : 14 sur 27 (52 %) corrects, 1 signalé, **12 sur 27 (44 %) erreurs silencieuses**. 3 non notées (DCI attendue vide).
Lecture après coup (un lecteur, pas un score) : 10 des 12 erreurs renvoient la bonne substance sous une forme plus longue du dictionnaire.
Jeu non totalement indépendant : 18 lignes tirées au hasard ont été passées par un outil d'IA.

**Recherche de passages, jeu v3 (12 questions annotées)** (`docs/missed_questions.md`, 09/12/2026) :
6 questions sur 12 sont manquées par les 3 méthodes dans tous les modes, oracles compris.
Causes : faits mesurés pour la détection et la langue des passages ; l'explication reste une hypothèse non testée.
Le jeu a été rédigé avec l'aide de Claude et n'est pas indépendant.

## 3. Limites du système

- Le graphe ne couvre que les 10 médicaments pilotes et trois types de liens : marque, document, interaction.
- Cinq médicaments pilotes n'ont aucune paire d'interaction ANSM sous leur nom exact : ce n'est pas « pas d'interaction ».
- Les questions neuves ont été rédigées avec une IA et ne sont pas indépendantes du corpus (`docs/heldout_provenance.md`).
- Une seule référence par question : un autre passage valable compte comme raté.
- Le périmètre de catégorie ne regarde que l'ANPP (`docs/retrieval_results.md`).
- Les réponses ne sont pas validées par un pharmacien.