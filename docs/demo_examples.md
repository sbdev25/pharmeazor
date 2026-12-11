# Exemples pour la démo (jeu de développement, BM25, réponses en cache)

Ces quatre exemples servent à montrer l'interface. Ce n'est **pas une évaluation**: « répond »
signifie que les vérifications du code passent (citation retrouvée mot pour mot, nombres présents
dans les passages cités), pas que la réponse est correcte ni complète. Aucune validation par un
pharmacien. Lecture faite à la main par M3 le 2026-12-10.

| # | Question (id) | Statut | Ce que l'exemple montre | Ce qu'il ne montre pas |
|---|---|---|---|---|
| 1 | Contre-indications de métronidazole (q03) | répond | 2 documents ANPP niveau 1 cités; signalement `multiple_documents` (R5); nombres OK (R7) | Que les deux documents disent la même chose n'est pas une vérification de fond; réponse non validée |
| 2 | DCI de « DOLI-BIEN » (q09) | répond | source niveau 2 (nomenclature), citation d'une ligne de tableau | Pas de section ni de page (source de type tableau); pas de version |
| 3 | Posologie d'un gel d'ibuprofen (q25, faute voulue) | répond | citation continue exacte; la faute d'orthographe n'empêche pas la détection | Un seul document; pas de comparaison entre sources |
| 4 | Précautions du paracétamol chez un enfant fictif de 8 ans (q15) | **bloquée** | la chaîne refuse un fragment joint par « ... » (citation non continue, R4) | Nous ne savons pas si la réponse bloquée était juste: la chaîne ne la montre pas |

Limites de l'interface (annoncées dans la page): pas d'explication simple (b), pas de niveau de
confiance, version du document affichée seulement si elle est enregistrée (aujourd'hui:
« non enregistrée »).

Autre blocage observé, hors démo: la dose maximale de paracétamol par 24 heures (question libre) est
bloquée parce que « 24 heures » ne figure dans aucun des passages cités; le blocage est voulu.
