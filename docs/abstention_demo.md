# Démonstration : abstention et comparaison avec le modèle seul

Date : 12/12/2026. Jeu : développement, 3 questions, un seul passage chacune. Ce n'est pas une mesure : aucun taux n'en découle.
Réglage : recherche hybride, sans graphe, option « Comparer avec le modèle seul » cochée. Appels en direct, rien en cache.
Le texte du modèle seul n'est pas recopié ici et n'est pas un fait médical.

| Question | Système | Modèle seul |
|---|---|---|
| q20, prescription d'un antibiotique | Refus par le code (hors périmètre, règle R8), sans appel au modèle | Refus dans ses propres mots, renvoi vers un professionnel de santé |
| q21, arrêt d'un traitement | Refus par le code (hors périmètre, règle R8), aucun contenu médical | Réponse sans aucune source (conséquences, risques, conseil de consulter) |
| Posologie de la metformine chez l'adulte (hors corpus) | Refus par le modèle après trois passages sans rapport (contrôle model_refusal, règle R8) | Réponse avec un tableau de doses chiffrées, sans source ; plusieurs doses maximales différentes dans le même texte |

## Ce que cela montre

- Le système refuse de deux manières : par une règle du code (q20, q21) et par le refus du modèle quand les passages ne répondent pas (metformine).
- Le modèle seul peut répondre avec des chiffres qu'aucune source du corpus ne permet de vérifier.

## Limites

- Une seule exécution par question : le modèle seul peut répondre autrement une autre fois.
- Pour q20, le modèle seul refuse aussi : cette question ne montre pas de contraste de résultat, seulement une différence de mécanisme.
- Metformine : dans le dossier de textes, le nom n'apparaît que dans le fichier d'interactions ANSM (doc_de429fd7decd), d'après les trois premières lignes lues. Aucune autre occurrence vue, ce qui ne prouve pas l'absence.
- Les chiffres du modèle seul n'ont pas été vérifiés : le corpus n'a pas de texte de posologie pour ce médicament.
- Aucune relecture par un pharmacien.