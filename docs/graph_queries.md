# Requêtes d'exemple sur le graphe

Produit par scripts/kg_report.py à partir du graphe réel (graph.json, hors Git).
Interactions : ANSM, Thésaurus des interactions, version du 15 septembre 2023
(version ancienne, à ne pas présenter comme actuelle).
Une provenance bien formée ne prouve pas que le contenu est correct. L'absence
d'interaction dans le graphe ne signifie pas absence de risque.

## Requête 1 : FLAGYNEX

Substance(s) : métronidazole

| # | De | Relation | Vers | Niveau (ANSM) | Provenance |
|---|---|---|---|---|---|
| 1 | FLAGYNEX | BRAND_OF | métronidazole |  | doc_f3677cd8ea18 ; configs/nomenclature.csv row_number=3082 |
| 2 | doc_53b8d726b64e | DOCUMENTS | métronidazole |  | doc_53b8d726b64e ; manifest_anpp.csv data_row=5 |
| 3 | doc_662b313ac9f2 | DOCUMENTS | métronidazole |  | doc_662b313ac9f2 ; manifest_anpp.csv data_row=6 |
| 4 | doc_7edcb424b006 | DOCUMENTS | métronidazole |  | doc_7edcb424b006 ; manifest_dailymed_verified.csv data_row=14 |
| 5 | doc_f3677cd8ea18 | DOCUMENTS | métronidazole |  | doc_f3677cd8ea18 ; manifest_nomenclature.csv data_row=7 |
| 6 | métronidazole | INTERACTS_WITH | BUSULFAN | association déconseillée | doc_de429fd7decd ; interactions_ansm.csv data_rows=525,2014 sha256_16=39a5e8c318a45bf1 ; page 45 (base 0) |
| 7 | métronidazole | INTERACTS_WITH | DISULFIRAME | association déconseillée | doc_de429fd7decd ; interactions_ansm.csv data_rows=966,2015 sha256_16=39a5e8c318a45bf1 ; page 81 (base 0) |
| 8 | métronidazole | INTERACTS_WITH | FLUOROURACILE (ET, PAR EXTRAPOLATION, AUTRES FLUOROPYRIMIDINES) | à prendre en compte | doc_de429fd7decd ; interactions_ansm.csv data_rows=1228,2016 sha256_16=39a5e8c318a45bf1 ; page 102 (base 0) |
| 9 | métronidazole | INTERACTS_WITH | INDUCTEURS ENZYMATIQUES PUISSANTS | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=1549,2017 sha256_16=39a5e8c318a45bf1 ; page 128 (base 0) |
| 10 | métronidazole | INTERACTS_WITH | LITHIUM | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=1897,2018 sha256_16=39a5e8c318a45bf1 ; page 156 (base 0) |
| 11 | métronidazole | INTERACTS_WITH | RIFAMPICINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=2019,2608 sha256_16=39a5e8c318a45bf1 ; page 167 (base 0) |

## Requête 2 : clarithromycine

Substance(s) : clarithromycine

| # | De | Relation | Vers | Niveau (ANSM) | Provenance |
|---|---|---|---|---|---|
| 1 | doc_391eed4ba55e | DOCUMENTS | clarithromycine |  | doc_391eed4ba55e ; manifest_dailymed_verified.csv data_row=6 |
| 2 | doc_6c6d592e972f | DOCUMENTS | clarithromycine |  | doc_6c6d592e972f ; manifest_dailymed_verified.csv data_row=5 |
| 3 | doc_a9c25fa5a049 | DOCUMENTS | clarithromycine |  | doc_a9c25fa5a049 ; manifest_nomenclature.csv data_row=5 |
| 4 | clarithromycine | INTERACTS_WITH | ATAZANAVIR | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=382,690 sha256_16=39a5e8c318a45bf1 ; page 34 (base 0) |
| 5 | clarithromycine | INTERACTS_WITH | ATORVASTATINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=393,691 sha256_16=39a5e8c318a45bf1 ; page 35 (base 0) |
| 6 | clarithromycine | INTERACTS_WITH | CARBAMAZEPINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=557,692 sha256_16=39a5e8c318a45bf1 ; page 48 (base 0) |
| 7 | clarithromycine | INTERACTS_WITH | ETRAVIRINE | à prendre en compte | doc_de429fd7decd ; interactions_ansm.csv data_rows=693,1132 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 8 | clarithromycine | INTERACTS_WITH | FIDAXOMICINE | association déconseillée | doc_de429fd7decd ; interactions_ansm.csv data_rows=694,1176 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 9 | clarithromycine | INTERACTS_WITH | IMMUNOSUPPRESSEURS | association déconseillée | doc_de429fd7decd ; interactions_ansm.csv data_rows=695,1438 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 10 | clarithromycine | INTERACTS_WITH | INHIBITEURS DE PROTÉASES BOOSTÉS PAR RITONAVIR | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=696,1623 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 11 | clarithromycine | INTERACTS_WITH | LINEZOLIDE | à prendre en compte | doc_de429fd7decd ; interactions_ansm.csv data_rows=697,1881 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 12 | clarithromycine | INTERACTS_WITH | PRAVASTATINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=698,2435 sha256_16=39a5e8c318a45bf1 ; page 58 (base 0) |
| 13 | clarithromycine | INTERACTS_WITH | REPAGLINIDE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=699,2534 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 14 | clarithromycine | INTERACTS_WITH | RIFABUTINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=700,2553 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 15 | clarithromycine | INTERACTS_WITH | RIFAMPICINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=701,2580 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 16 | clarithromycine | INTERACTS_WITH | SUBSTANCES SUSCEPTIBLES DE DONNER DES TORSADES DE POINTES | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=702,2791 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 17 | clarithromycine | INTERACTS_WITH | SULFAMIDES HYPOGLYCÉMIANTS | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=703,2829 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 18 | clarithromycine | INTERACTS_WITH | TALAZOPARIB | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=704,2878 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 19 | clarithromycine | INTERACTS_WITH | THÉOPHYLLINE (ET, PAR EXTRAPOLATION, AMINOPHYLLINE) | à prendre en compte | doc_de429fd7decd ; interactions_ansm.csv data_rows=705,2958 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |
| 20 | clarithromycine | INTERACTS_WITH | VENLAFAXINE | à prendre en compte | doc_de429fd7decd ; interactions_ansm.csv data_rows=706,3121 sha256_16=39a5e8c318a45bf1 ; page 59 (base 0) |

## Requête 3 : ARICLARE + ATORVASTATINE

Substance(s) : clarithromycine

| # | De | Relation | Vers | Niveau (ANSM) | Provenance |
|---|---|---|---|---|---|
| 1 | ARICLARE | BRAND_OF | clarithromycine |  | doc_a9c25fa5a049 ; configs/nomenclature.csv row_number=3024 |
| 2 | doc_391eed4ba55e | DOCUMENTS | clarithromycine |  | doc_391eed4ba55e ; manifest_dailymed_verified.csv data_row=6 |
| 3 | doc_6c6d592e972f | DOCUMENTS | clarithromycine |  | doc_6c6d592e972f ; manifest_dailymed_verified.csv data_row=5 |
| 4 | doc_a9c25fa5a049 | DOCUMENTS | clarithromycine |  | doc_a9c25fa5a049 ; manifest_nomenclature.csv data_row=5 |
| 5 | clarithromycine | INTERACTS_WITH | ATORVASTATINE | précaution d'emploi | doc_de429fd7decd ; interactions_ansm.csv data_rows=393,691 sha256_16=39a5e8c318a45bf1 ; page 35 (base 0) |
