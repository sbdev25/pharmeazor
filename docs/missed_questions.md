# Questions manquées du jeu tenu à l'écart (v3): diagnostic de 6 questions

Jeu: held-out v3 (q44-q63), rédigé par M3 avec l'aide de Claude, **non indépendant**; 12 questions annotées.
Les 6 questions ci-dessous sont manquées dans toutes les lignes du tableau Hit@3
(3 méthodes x 5 modes, oracles compris). Date du diagnostic: 2026-12-09.
Rien sous `src/` n'a été modifié ni réglé; aucun nouveau passage n'a été annoté.
Passages: `d1a3367b...` (4 536); vecteurs de questions: `30cbbfd0...`; fichier annoté: `ca8bb846...`.

## Lire les rangs

Rang = position du passage attendu dans la liste complète renvoyée par la méthode (script
`scripts/rank_missed.py`). Chaque cellule: **sans filtre / détecté** (médicament et catégorie
calculés par `query_names`, pas d'oracle). `>N`: le passage attendu n'est pas parmi les N passages
renvoyés (en mode détecté, N est la taille du pool filtré). Pour l'hybride sans filtre, `>N`
signifie hors des 50 premiers de chaque méthode (k_pool = 50, non réglé).

## Tableau

| Question | Passage attendu | BM25 | e5-small | Hybride | Cause (fait / hypothèse) |
|---|---|---|---|---|---|
| q45 « posologie d'amoxiciline » (faute) | Pharm'Net, niv. 4, `doc_c99fc43b6d63-00011`, section vide | 41 / >38 | 404 / >38 | 71 / >38 | **Fait**: médicament non détecté, catégorie `patient_context` au lieu de posologie, passage absent du pool filtré (38), 1er résultat = ANPP acide acétylsalicylique. **Hypothèse**: le passage ne contient pas la DCI écrite dans la question (fait); il ne cite ni BIOPAMOX ni BIOCARE (fait, contrôle sur le texte): la raison reste inconnue |
| q46 « dose initiale d'Amlor » (marque) | ANPP, niv. 1, `doc_2efb77d94d7a-00003`, posologie | 4 / 4 | 9 / 7 | 4 / 4 | **Fait**: à un rang du top-3 (BM25, hybride); 1er résultat = ANPP amlodipine; médicament non détecté (marque), catégorie `patient_context`; note annotateur « autre produit ». **Hypothèse**: les passages mieux classés sont d'un autre produit à même substance (contenu non comparé) |
| q47 « ibuprofene en comprimés » (faute) | DailyMed, niv. 3, `doc_1bc5adafa9da-00004`, section vide | 4047 / >3 | 3529 / >3 | >91 / >3 | **Fait**: médicament détecté malgré la faute, catégorie `patient_context`, pool filtré de 3 passages ANPP qui ne contient pas le passage; rang très bas sans filtre. **Fait** (comptage de mots): le passage est en anglais (6 occurrences de « the/and », 0 de « le/la/les/de/des »); question en français. **Hypothèse**: c'est la cause du rang bas |
| q53 « contre-indications de l'ibuprofène » | DailyMed, niv. 3, `doc_1bc5adafa9da-00002`, section vide | 3991 / >1 | 3574 / >1 | >99 / >1 | **Fait**: détection correcte (ibuprofène, contre-indications) mais pool filtré = 1 passage ANPP. **Documenté** (`docs/retrieval_results.md`): le périmètre de catégorie ne regarde que l'ANPP. **Fait**: passage en anglais (6 « the/and », 0 mot français courant). **Hypothèse**: c'est la cause du rang bas sans filtre |
| q57 « What is ibuprofène indicated for? » (FR/EN) | DailyMed, niv. 3, `doc_1bc5adafa9da-00001`, section vide | 421 / 59 | 2517 / 57 | >100 / >56 | **Fait**: avec le seul filtre médicament, le passage reste au rang 57-59. **Indice, pas preuve**: sans filtre, BM25 donne 421 (question mixte) contre ~4000 pour q47 et q53 (français, même document). Passage en anglais (4 « the/and », 0 mot français courant, fait). Cause du rang non établie |
| q58 « contre-indications de l'amoxicilline » | Pharm'Net, niv. 4, `doc_c99fc43b6d63-00038`, section vide | 69 / >12 | 1750 / >12 | >94 / >12 | **Fait**: médicament non détecté malgré l'orthographe correcte, pool filtré de 12 passages ANPP, 1er résultat = ANPP amlodipine (autre médicament). **Hypothèse**: le dictionnaire ne reconnaît pas la DCI (`pilot_set.csv` note « salt/hydrate entries only ») |

## Constats communs (faits mesurés)

- 6 questions, 3 documents: DailyMed `doc_1bc5adafa9da` (q47, q53, q57), Pharm'Net `doc_c99fc43b6d63` (q45, q58), ANPP `doc_2efb77d94d7a` (q46).
- 5 passages attendus sur 6 n'ont pas de section; seule q46 en a une.
- La DCI écrite dans la question n'apparaît pas dans le texte du passage attendu pour les 6 questions.
- Catégorie détectée: `patient_context` (q45, q46, q47), `contraindications` (q53, q58), `other` (q57). Aucune n'est « posologie ».
- Aucun des passages attendus n'est parmi les 106 passages tronqués par le modèle d'embeddings (contrôle fait avant le run).
- Pour q47, q53 et q57, les trois méthodes ratent aussi sans aucun filtre.

## Hypothèses non vérifiées

1. **Langue** (q47, q53, q57): les passages DailyMed sont en anglais (fait, comptage de mots) et les questions en français; que cela explique les rangs bas n'est **pas** prouvé.
2. **Pharm'Net (q45, q58)**: contrôle fait, les passages ne citent pas BIOPAMOX ni BIOCARE; pourquoi la DCI n'y apparaît pas reste inconnu.
3. **Dictionnaire**: `amoxicilline` et la marque `Amlor` non reconnues par le détecteur.
4. **« Autre produit, même substance »** (q46): non mesuré.

## Limites

12 questions annotées, une seule référence par question: un autre passage valable compte comme raté.
Un seul run; jeu rédigé avec Claude, non indépendant, dont 9 questions écrites après connaissance
d'un résultat d'annotation. Aucune cause ci-dessus n'a été testée par une modification du système.

## Reproduire (lecture seule)

    PYTHONPATH=src:. python3 scripts/rank_missed.py --questions eval/heldout_questions_v2_annotated.jsonl --query-tag multilingual-e5-small_heldout_v3_2026-12-05 q45 q46 q47 q53 q57 q58

Nécessite les fichiers locaux `data/cache/` (passages, vecteurs), ignorés par Git.
