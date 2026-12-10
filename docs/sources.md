# Classement des sources (règle des trois cas)

Base : docs/source_audit.md et docs/evidence/. Règle rappelée par l'enseignant le 05/12/2026 : automatisation limitée seulement en cas 2 (copie datée du robots.txt et des conditions, débit limité, script identifié) ; jamais pour l'ANPP, ni pour une source qui l'interdit ou dont le cas est flou.

Cas 1 : l'automatisation est interdite. Cas 2 : rien ne l'interdit. Cas 3 : conditions floues.

| Source | Niveau | Cas | Collecte | Documents au corpus | Preuves datées (docs/evidence/) |
|---|---|---|---|---|---|
| Nomenclature du ministère | 2 | 3 : aucune page de conditions trouvée | manuelle | 10 | ministry_robots_2026-11-09.txt, ministry_terms_2026-11-09.txt, miph_terms_2026-11-20.txt |
| Pharm'Net | 4 | 3 : aucune page de conditions trouvée, éditeur privé | manuelle ; interactions jamais utilisées | 2 | pharmnet_robots_2026-11-09.txt, pharmnet_terms_2026-11-09.txt |
| MEDAlgérie | 4 | 3 : pas de robots.txt (404), conditions sans contenu, droits réservés | manuelle, aucune inscription | 0 | medalgerie_robots_2026-11-09.txt, medalgerie_terms_2026-11-09.txt |
| dzair-pharma | 4 | 1 : robots.txt exclut les robots d'IA nommés et /api/ | non utilisée sans accord | 0 | dzairpharma_robots_2026-11-09.txt, dzairpharma_privacy_2026-11-09.png |
| ANPP (RCP) | 1 | 3 : aucune condition trouvée, « tous droits réservés » | manuelle (confirmé par l'enseignant) | 10 | anpp_rcp_robots_2026-11-10.txt, anpp_terms_2026-11-15.txt |
| ANSM Thésaurus (version du 15/09/2023) | 3 | 2 : accès non interdit, conditions de réutilisation à respecter | téléchargement manuel d'un PDF ; aucune automatisation prévue | 1 | ansm_robots_2026-11-10.txt, ansm_legal_2026-11-10.png |
| DailyMed | 3 | 3 : contenu de tiers possiblement protégé | manuelle, petit échantillon | 14 | dailymed_robots_subpath_2026-11-10.txt, dailymed_terms_2026-11-10.png, dailymed_terms_2026-11-20.txt |
| EMA | 3 | 3 : contenu de tiers exclu de l'autorisation | manuelle, échantillon non ingéré | 0 | ema_robots_2026-11-21.txt, ema_legal_2026-11-21.txt |

Total au corpus : 37 documents.

Aucune collecte de documents n'est automatisée. Des contrôles ponctuels de robots.txt ont été faits avec un outil.

Dernière recherche ANPP pour clarithromycine, amoxicilline et ramipril : 28/11/2026, 0 résultat. Cela ne signifie pas que ces médicaments ne sont pas enregistrés.
