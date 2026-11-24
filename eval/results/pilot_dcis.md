# Pilot DCIs through the matcher

Command: `python scripts/run_pilot_dcis.py`. DCIs are used exactly as spelled in configs/drug_list.csv. Matcher: cutoff 85, margin 5. No ATC code is ever returned.

| DCI as spelled | status | kind | DCI found | candidates |
|---|---|---|---|---|
| paracétamol | match | exact | PARACETAMOL |  |
| ibuprofène | match | exact | IBUPROFENE |  |
| acide acétylsalicylique | match | exact | ACIDE ACETYLSALICYLIQUE |  |
| clarithromycine | match | exact | CLARITHROMYCINE |  |
| métronidazole | match | exact | METRONIDAZOLE |  |
| amoxicilline | ambiguous | salt_or_longer_form | AMOXICILLINE SODIQUE; AMOXICILLINE/ACIDE CLAVULANIQUE; AMOXICILLINE SODIQUE AMOXICILLINE | AMOXICILLINE SODIQUE; AMOXICILLINE/ACIDE CLAVULANIQUE; AMOXICILLINE SODIQUE AMOXICILLINE; AMOXICILLINE SOUS FORME TRIHYDRATEE; AMOXICILLINE TRIHYDRATEE AMOXICILLINE; AMOXICILLINE SODIQUE EXPRIME EN AMOXICILLINE (+10 more) |
| ramipril | match | exact | RAMIPRIL |  |
| valsartan | match | exact | VALSARTAN |  |
| bisoprolol | ambiguous | salt_or_longer_form | BISOPROLOL FUMARATE; BISOPROLOL FUMARATE/HYDROCHLOROTHIAZIDE | BISOPROLOL FUMARATE; BISOPROLOL FUMARATE/HYDROCHLOROTHIAZIDE |
| amlodipine | ambiguous | salt_or_longer_form | IRBESARTAN/AMLODIPINE; TELMISARTAN/ AMLODIPINE; AMLODIPINE BESILATE AMLODIPINE | IRBESARTAN/AMLODIPINE; TELMISARTAN/ AMLODIPINE; AMLODIPINE BESILATE AMLODIPINE; AMLODIPINE SOUS FORME BESYLATE; AMLODIPINE/VALSARTAN/HYDROCHLOROTHIAZIDE; VALSARTAN/AMLODIPINE/HYDROCHLOROTHIAZIDE (+8 more) |
