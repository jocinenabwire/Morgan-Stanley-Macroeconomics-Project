# Morgan Stanley PPNR – mi működik és mi nem (összefoglaló, 2026-11-27)

## A lényeg
1. **A tanulóadatokból (2009 Q1–2024 Q2) igazolható legjobb modell továbbra is a régi, rögzített modell (F).** Kilenc előre rögzített PPNR-alternatívát próbáltunk ki (plusz nyolc mérlegpálya-szabályt), egyik sem jobb nála a tanulóidőszakon.
2. **F a 2024 Q3–2026 Q3 teszten elbukott:** PPNR MAPE 40,3%, az utolsó érték továbbvitelénél (27,2%) rosszabb; mintán kívüli R² a naivhoz képest −1,01. A hiány oka főleg a nem kamatjellegű bevétel (−29,5 mrd USD), azon belül egy előre nem látható mérleg- és piaci bővülés (mérlegfőösszeg +39,6%).
3. **9 negyedéves PPNR-pontelőrejelzésben makróváltozókkal nagyon nehéz megverni a naiv előrejelzést.** Ez nem egyedi: a szakirodalom (Guerrieri–Welch, Bolotnyy–Edge–Guerrieri) ugyanezt mutatja. A VAR-dekompozíció szerint a bevétel és a költség 4 negyedéves ingadozásának több mint 90%-a a bank saját sokkjaiból jön.
4. **Ami működik:** a nettó kamatjövedelem jól előre jelezhető; a bérköltség ugyanabban a negyedévben követi a bevételt; a bevétel és a költség *külön-külön* 4 negyedévre mérsékelten előre jelezhető; rövid horizonton (1 negyedév) a „vagyon × díjráta” összefüggés jól működik a Wealth Management díjakra.
5. **Reális célok** (GPT‑6.2 Sol auditja alapján): gyorsjelentés előtti becslés 10–12% MAPE, 1 negyedéves gördülő előrejelzés 12–20%, 9 negyedéves pálya 20–30%. Egy számjegyű pontossághoz új negyedévekből származó bizonyíték kell.

## Minden kipróbált modell (PPNR, 20 tanulási indulópont × 9 negyedév = 180 előrejelzés)
| Modell | Átl. hiba (mrd USD) | MAPE | Mintán kívüli R² (naivhoz) | Döntés | Tájékoztató teszt 2024 Q3–2026 Q3* |
|---|---:|---:|---:|---|---|
| **F – régi, rögzített modell** | **0,690** | **19,16%** | **+0,53** | marad | MAPE 40,3%, R² −1,01 |
| Az utolsó érték továbbvitele | 1,019 | 28,7% | 0 | viszonyítás | MAPE 27,2% |
| NII-csere (modellátlag a NII-re) | 0,704 | 20,47% | – | elbukott | MAPE 41,0% |
| Kéttagú szerkezet (NII + NNI, VAR-ok) | 0,896 | 24,09% | – | elbukott | – |
| Hamilton-gap F-ben (1 negyedéves késleltetés) | 0,722 | 19,32% | – | elbukott | MAPE 40,9% |
| Hamilton-gap, indulóponton ismert, közvetlen | 0,993 | – | – | elbukott | MAPE 37,0% |
| K – teljes költséghíd | 0,727 | 20,24% | – | elbukott | – |
| N1 – közvetlen NNI F változóival | 0,851 | 26,97% | – | elbukott | MAPE 28,6% |
| D – díjhíd (C888 = IB + ráta × díjalapú vagyon) | 0,833 | 23,47% | +0,35 | elbukott | MAPE 35,3%, R² −0,69 |
| CF – C888 az indulóponti szinten | 0,822 | 22,62% | +0,34 | viszonyítás | MAPE 41,8%, R² −1,15 |
| P1.1 – átlátható futási ütem kontroll | 0,999 | 26,7% | +0,04 | elbukott | MAE 2,45, R² −0,76 |
| C2 – F és naiv 50/50 átlaga | 0,775 | 21,8% | +0,42 | elbukott (F-nél rosszabb) | MAE 2,12, R² −0,46 |

\* A teszt időszakát már elhasználtuk; ezek a számok leíró jellegűek, döntést nem alapozunk rájuk. A tesztidőszakon minden változat rosszabb volt a naivnál.

Mérlegpálya-szabályok (8 változat, 32 indulópont): egyik sem ad valódi javulást a változatlan eszközállományhoz képest; a tényleges (utólag ismert) eszközpálya 38%-kal csökkentené a NIR-hibát, de előre nem látható.

## Mi működik
- **NII:** a kamatbevétel és -ráfordítás együtt mozog (változások korrelációja 0,89–0,95), a nettó stabil. Az egyszerű kamat–marzs modellátlag a NII-t a tanulóidőszakon (0,259 vs 0,327) és a teszten is (0,248 vs 0,298) jobban jelezte előre – a PPNR-ben ez mégsem jelent meg, mert F komponenshibái kioltják egymást.
- **Bérköltség:** a bérköltség/bevétel arány ≈ 0,44, 32 indulópontból 30-on stabil; a VAR szerint a bevételi sokk ugyanabban a negyedévben 1,56 bp-vel emeli a bérköltség/eszköz arányt, késleltetett hatás nincs.
- **Bevétel és költség külön:** a csak banki VAR mintán kívüli R²-e 4 negyedévre NIR 28–38%, NIE 34–37% (osztótól függően). A nettó tétel és a PPNR viszont nem jelezhető előre így.
- **Díjak rövid távon:** „utolsó díjalapú vagyon × utolsó díjráta” a WM díjbevételre 1 negyedévre R² +0,67 (17 előrejelzés).
- **Szezonalitás:** NIR Q1 +0,41, Q4 −0,55 mrd USD; kereskedés Q1 +0,47, Q4 −0,39. A PPNR egészének szezonális korrekciója viszont rontott (0,690 → 0,729).

## Mi nem működik
- **Makró- és mérlegváltozók a PPNR előrejelzésére:** az 50 változós rotációs VAR-szűrőben 200–220 tesztből 14–26 nominálisan szignifikáns (véletlenből 10–11 várható); hamis felfedezésre korrigálva 1 marad (CBO természetes munkanélküliségi ráta – instabil, valószínűleg álkorreláció), a szigorúbb korrekció után 0.
- **Hamilton-gap:** a ChatGPT-munkamenet állításai (−35% NIR-hiba, −33% IB-hiba) a mi adatainkon egyik formában sem jöttek ki.
- **Részvénypiaci csatorna:** a C888 díjsor 4 negyedéves varianciájának 26–30%-át a részvénypiac magyarázza, de előre nem jelezhető, mert a jövőbeli tőzsdemozgás nem ismert (R² −17%).
- **A régi modellen belüli egyedi javítások** (NII, költség, díj, NNI): egy-egy komponens javul, a PPNR romlik – a komponenshibák kioltása megszűnik.

## R² – válasz a Morgan Stanley-visszajelzésre
Eddig MAPE-t és dollárhibát jelentettünk; az R²-et innentől minden modellnél jelentjük kétféleképpen:
- **Mintán belüli (korrigált) R²:** mennyit magyaráz a modell a becslési mintán. Megtévesztő lehet: a munkanélküliségi rátás PPNR-egyenlet 44%, a C888 díjsoros VAR 88% mintán belüli R²-t ad, előrejelzésben mégsem jobbak a naivnál.
- **Mintán kívüli R² a naivhoz képest** (1 − MSE_modell / MSE_naiv): ez a valódi mérce. F: tanulóidőszakon +0,53, a teszten −1,01.
- A VAR-dekompozíció szerint a makró- és piaci változók a bevétel és költség 4 negyedéves varianciájának kevesebb mint 10%-át magyarázzák.

## A ChatGPT-munkamenet modelljei (GPT‑6.2 Sol auditja, 125 állítás, 29 ábra)
- Nincs ellenőrizhető tiszta, pozitív teszteredmény; a jó számok már ismert időszakon (13,27%, 11,32%, 7,01%), 8 vagy kevesebb különböző negyedéven, vagy utólag választott feltevéssel (5,83%) születtek. A kódcsomagok nem érhetők el, így pontos reprodukció nem lehetséges.
- Két ígéretes irány: a bejelentés-alapú modell (9 negyedév) és a társbanki gyorsjelentés-becslés (gyorsjelentés előtt). Az átlátható újraépítés (P1.1) nem verte F-et; a társbanki panelből az időbélyeg-réteg kész (254/255 jelentés), az értékréteg még nem használható.

## Őszinteségi megjegyzések
- A 2024 Q3–2026 Q3 időszak elhasznált; minden rá vonatkozó szám tájékoztató.
- Minden visszajátszás „pszeudo-valós idejű”: a Y-9C első közzétételi dátumai visszamenőleg nem igazolhatók (0/50).
- Több alkalommal egy agent véletlenül látott tesztidőszaki adatot vagy módosított, majd visszaállított egy rögzített fájlt; minden esetet errata-fájl rögzít, egyik sem változtatta meg a döntést.
- Az 50 változós adatbázisban 10 változó üres (a FRED nem érhető el erről a gépről).

## Javasolt következő lépések
1. **Rövid horizont:** a társbanki panel értékrétegének befejezése, majd előre rögzített gyorsjelentés előtti becslés (P1.3) a Sol tervéből.
2. **Valós idejű napló:** rögzített előrejelzések minden új negyedévre (2026 Q4: határidő 2027-01-14, a gyorsjelentés napja); a bevétel- és költség-VAR, F, a 75/25 keverék és a naiv párhuzamosan.
3. **Forgatókönyv-modell:** a VAR feltételes előrejelzésként („ha a részvénypiac / mérleg X-szel nő …”) a prezentációhoz és a stresszteszthez.
4. **Adatpótlás:** a 10 üres változó, és a VAR-szűrő újrafuttatása egy paranccsal.

## Fő fájlok
- Végső teszt: `final_test_protocol/FINAL_primary/report.md`
- Hibaelemzés: `research_diagnosis_20261126/DIAGNOSIS.md`
- Rezsimek: `research_regimes_20261126/training_diagnosis/`, `extended_regimes/`
- Modellteszt-döntések: `research_regimes_20261126/model_2024Q2/` (k_test, nni_direct_test, d_fee_bridge), `rebuild_P1_1/`, `rebuild_P1_2/`, `hamilton_gap*/`, `research_drivers_20261126/nii_swap_test/`
- VAR: `research_regimes_20261126/var_decomposition/`, `var_screen/` (újrafuttatás: `python3 research_regimes_20261126/var_screen/run_screen.py`)
- ChatGPT-audit: `research_regimes_20261126/chatgpt_models_audit/`
- Szakirodalom: `research_regimes_20261126/literature_chatgpt_methods/`, `research_drivers_20261126/haiku_literature/`
