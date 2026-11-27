# Morgan Stanley PPNR – mi működik és mi nem (összefoglaló, 2026-11-27)

## A lényeg
1. A vizsgált kilencnegyedéves modellek közül F marad a történeti viszonyítási modell. A 2024 Q2-ig tartó fejlesztési időszak gördülő visszatesztjén F érte el a legkisebb összevont PPNR MAE-t és MAPE-t. Az első két horizonton az utolsó érték továbbvitele kisebb MAE-t adott.
2. F nem teljesítette az egyszeri, 2024 Q3–2026 Q3-as végső teszt elfogadási feltételeit. PPNR MAPE-ja 40,3% volt a naiv 27,2%-ával szemben, az előrejelzési R² −1,01, és F mind a kilenc negyedévben nagyobbat hibázott. Az összesített tény 52,89 mrd USD, az előrejelzés 30,23 mrd USD, az előre rögzített 80%-os sáv felső határa 38,34 mrd USD. Az alábecslés legnagyobb tétele a nem kamatjellegű bevétel (−29,5 mrd USD), amit részben ellensúlyozott a költségek alábecslése. A mérlegfőösszeg 39,6%-kal nőtt. A tényeszközpálya utólag jelentősen mérsékli a modell bevételi hibáját, de az indulóponton használható mérlegpálya-szabályok javulása gyenge és időszakfüggő.
3. **9 negyedéves PPNR-pontelőrejelzésben makróváltozókkal nagyon nehéz megverni a naiv előrejelzést.** A Guerrieri–Welch vizsgálatban a legjobb PPNR-modell sem múlta felül minden horizonton a naiv előrejelzést. Bolotnyy–Edge–Guerrieri a nettó kamatmarzsra talált szerény javulást. A feltételes VAR-dekompozíció szerint a bevétel és a költség 4 negyedéves hibavarianciájának nagy része a bankblokk maradékából ered (főspecifikációban NIR/eszköz 92,8%, NIE/eszköz 91,3%); az érzékenységi futásokban a makro- és piaci részarány akár 25,8%-ig (NIR/eszköz) és 22,7%-ig (NIE/eszköz) nő.
4. A történeti visszatesztekben az egyszerű kamat–marzs modellek javították az NII előrejelzését. Az eszközarányos NIR és NIE külön-külön mutatott négy negyedéves előnyt a naivhoz képest, a SEC Wealth Management díjbevételre pedig az egy negyedéves vagyon–díjráta kontroll adott kedvező eredményt egy kis mintán. A bérköltség és a bevétel azonos negyedévben együtt mozog. Ezekből még nem következik igazolt előny a teljes PPNR új negyedévekre készített előrejelzésében.
5. Tájékoztató tervezési sávok a Sol-audit alapján: kedvező esetben 10–12% MAPE a gyorsjelentés előtti becslésre, 12–20% a gördülő egynegyedéves előrejelzésre és 20–30% a fix kilencnegyedéves pályára. Ezeket az azonos információs határidővel számolt naiv előrejelzéshez kell mérni új negyedéveken. Nagy rezsimváltásban a hiba a sáv fölé kerülhet.

## Kiválasztott PPNR-változatok a fejlesztési visszateszten

A 20 indulópontból egyenként 9 előrejelzés készült. A 180 előrejelzési pont 28 különböző célnegyedévre esik. A táblázat a fő jelölteket és kontrollokat mutatja. A dollárhiba oszlopban a negyedévenkénti átlagos abszolút hiba (MAE) szerepel.

| Modell | Átl. hiba (mrd USD) | MAPE | Mintán kívüli R² (naivhoz) | Döntés | Tájékoztató teszt 2024 Q3–2026 Q3* |
|---|---:|---:|---:|---|---|
| **F – régi, rögzített modell** | **0,690** | **19,16%** | **+0,53** | marad | MAPE 40,3%, R² −1,01 |
| Az utolsó érték továbbvitele | 1,018 | 28,7% | 0 | viszonyítás | MAPE 27,2% |
| NII-csere (modellátlag a NII-re) | 0,704 | 20,47% | – | elbukott | MAPE 41,0% |
| Kéttagú szerkezet (NII + NNI, VAR-ok) | 0,896 | 24,09% | – | elbukott | – |
| Hamilton-gap F-ben (1 negyedéves késleltetés) | 0,722 | 19,32% | – | elbukott | MAPE 40,9% |
| Hamilton-gap, indulóponton ismert, közvetlen | 0,993 | – | – | elbukott | MAPE 37,0% |
| K – teljes költséghíd | 0,727 | 20,24% | – | elbukott | – |
| N1 – közvetlen NNI F változóival | 0,851 | 26,97% | – | elbukott | MAPE 28,6% |
| D – C888-díjhíd (a SEC IS befektetési banki bevétel négynegyedéves átlaga + az összetett maradvány rátája × indulóponti WM díjalapú vagyon) | 0,833 | 23,47% | +0,35 | elbukott | MAPE 35,2%, R² −0,69 |
| CF – a C888 utolsó négy ismert negyedévének átlaga változatlanul továbbvíve | 0,822 | 22,62% | +0,34 | viszonyítás | MAPE 41,8%, R² −1,15 |
| P1.1 – átlátható futási ütem kontroll | 0,999 | 26,7% | +0,04 | elbukott | MAE 2,45, R² −0,76 |
| C2 – F és naiv 50/50 átlaga | 0,775 | 21,8% | +0,42 | elbukott (F-nél rosszabb) | MAE 2,12, R² −0,46 |

\* F elsődleges eredménye az egyszeri végső tesztből, S eredménye a másodlagos futásból származik. A többi közölt eredmény ugyanazon, már felhasznált időszak leíró összevetése. A táblázatban szereplő és ezen a fix pályán értékelt PPNR-jelöltek összesített MAPE-ja meghaladta az utolsó érték továbbvitelének hibáját.

A 32 indulópontos mérlegpálya-vizsgálatban a változatlan eszközpálya mellett hét előre alkalmazható szabályt néztünk. A négynegyedéves medián növekedés felezése átment a rögzített szabályon, de a NIR MAE-ja összesítve csak 1,1%-kal javult, az eredeti 20 indulóponton pedig 0,4%-kal romlott. Az utólag ismert tényleges eszközpálya ezen a mintán 38%-kal csökkenti a NIR MAE-ját a változatlan eszközpályához képest.

## Mi működik
- A bruttó kamatbevétel és kamatráfordítás negyedéves dollárváltozásainak korrelációja 0,89 a fejlesztési időszakon és 0,95 az utolsó 32 fejlesztési negyedévben. A kamat–marzs modellátlag NII MAE-ja 0,259, F-é 0,327 mrd USD/negyedév a történeti visszateszten. A már felhasznált tesztidőszakon a két érték 0,248 és 0,298 mrd USD/negyedév. Az aggregált PPNR javulása a választott mutatótól és horizonttól függ.
- A bérköltség a nem kamatjellegű bevétel és a nettó kamatjövedelem összegének nagyjából 44%-a volt a vizsgált történeti ablakokban. A 32 indulópontból 30-nál a következő kilenc negyedév tényleges aránya az indulóponti modellaránytól legfeljebb 5 százalékponttal tért el. A bevételt előre soroló VAR-ban egy szórásnyi NIR-innováció mellett a bérköltség/eszköz arány az adott negyedévben 1,56 bázisponttal magasabb. Ez a sorrendtől függő becslés az együttmozgást támasztja alá. Stabil pozitív késleltetett kapcsolatot nem mutatott ki a vizsgálat.
- A csak banki adatokat használó VAR négy negyedéves előrejelzési R²-e az eszközarányos történeti előrejelzésekben, a változónként illesztett minták mediánjaként, NIR-re 38,4%, NIE-re 34,2%. Késleltetett eszköznevezővel 27,7% és 36,9%. Ugyanez a banki modell nettó nem kamatjellegű eredményre és PPNR-re a naiv alatt maradt. A dollárban mért előrejelzést külön, az indulóponton rendelkezésre álló eszközpályával kell vizsgálni.
- A SEC Wealth Management vagyonkezelési bevételére az utolsó ismert díjalapú vagyon és az utolsó számított effektív díjráta szorzata az előző negyedéves 10-Q/K benyújtásakor indított, egy negyedéves történeti becslésben 17 célnegyedéven +0,67 előrejelzési R²-et adott az utolsó bevétel továbbviteléhez képest. Az összetettebb P1.2 modell ezen a mintán elbukott. A már felhasznált kilenc későbbi célnegyedéven az összetettebb modell hibája kisebb volt a kontrollénál, leíró eredményként. A díjmodell Y-9C PPNR-re gyakorolt hatását még nem teszteltük.
- **Szezonalitás (tanulóidőszak, trend-korrigált szintek):** NIR Q1 +0,41, Q4 −0,55 mrd USD; kereskedés Q1 +0,47, Q4 −0,39. A PPNR egészének szezonális korrekciója viszont rontott (0,690 → 0,729).

## Mi nem működik
- Az egyváltozós VAR-szűrés fő tesztcsaládjában a 200–220 névleges tesztből 14–26 adott 5% alatti p-értéket. A teljes nullhipotézis és érvényes p-értékek mellett 10–11 volna várható. Benjamini–Hochberg után egy maradt, a CBO természetes munkanélküliségi rátája, Benjamini–Yekutieli után egy sem. A CBO-változat négy negyedéves pozitív PPNR-eredménye érzékeny a specifikációra és a gördülő becslések stabilitására. A talált jelzés további ellenőrzést igényel.
- A Hamilton-gap helyi próbájában az egy negyedévvel késleltetett gap 9,9%-kal javította a NIR negyedik horizonton mért MAE-ját a gap nélküli változathoz képest, és körülbelül 4%-kal romlott F-hez képest. Az elosztott késleltetés a C888 MAE-ját 7,0%-kal növelte ezen a horizonton. Az eredeti −35%-os NIR- és −33%-os befektetési banki állítást a helyi próbák nem reprodukálták. Az eredeti kód és az illesztett célváltozók hiányában a teljes egyezés ellenőrzése nyitott.
- A C888/eszköz mutató négy negyedéves hibavarianciájából a fő dekompozíció 25,7%-ot, a Nasdaq-hozamos szűrés 30,4%-ot rendel a részvénypiaci innovációhoz. Utóbbi előrejelzési R²-e ugyanitt −16,7% az utolsó érték továbbviteléhez képest. Ez a specifikáció a történeti visszateszten nem adott négy negyedéves előrejelzési előnyt.
- A komponensjavulás önmagában nem teljesítette a PPNR kiválasztási feltételeit. Az NII-csere a fejlesztési időszakon csökkentette a PPNR RMSE-jét (0,871 → 0,848 mrd USD) és az első négy horizont MAE-ját, miközben az összesített MAE és MAPE romlott. A tesztelt egyszerű hibakioltási magyarázat nem igazolódott. A teljes költséghíd csökkentette a NIE MAE-ját, de emelte a PPNR MAE-ját. A díjhíd egyes indulópontokon javította a C888 előrejelzését az egyszerű C888-kontrollhoz képest, a PPNR-hiba mégis nőtt.

## R² – válasz a Morgan Stanley-visszajelzésre
A becslési illeszkedést és az előrejelzési teljesítményt külön közöljük. A becslési mintán az egyenlet R²-e azt mutatja, hogy a modell a függő változó mintabeli szóródásából mennyit fed le. A korrigált R² figyelembe veszi a regresszorok számát. A CBO természetes munkanélküliségi rátáját tartalmazó PPNR/eszköz egyenletben a két érték 44,3% és 39,3%. A Nasdaq-hozamot tartalmazó C888/eszköz egyenletben 86,2% és 84,9%, miközben ugyanez a modell a négy negyedéves történeti előrejelzésekben −16,7%-ot ér el az utolsó érték továbbviteléhez képest.

Az előrejelzési R² = 1 − MSE(modell) / MSE(naiv), azonos előrejelzési pontokra és súlyokkal. A nulla egyenlő négyzetes hibát, a pozitív érték kisebb, a negatív nagyobb négyzetes hibát jelez. F értéke +0,53 a fejlesztési időszak gördülő visszatesztjén és −1,01 az egyszeri végső teszten. Az MAE és a MAPE külön információt ad, és továbbra is ezek a rögzített kiválasztási mutatók. Becsült egyenletnél a szokásos és korrigált illeszkedési R²-et, a pontelőrejelzéseknél a viszonyítási előrejelzéshez mért R²-et közöljük.

- A VAR fő specifikációjában a GDP-, a Nasdaq- és a hitelpiaci innováció együtt a NIR/eszköz négy negyedéves előrejelzési hibavarianciájának 7,2%-át, a NIE/eszköz hibavarianciájának 8,7%-át adja a megadott kamatpálya mellett. A két arány az érzékenységi futásokban 6,2–25,8%, illetve 6,6–22,7%. A banki blokk a modellben külön nem azonosított közös tényezőket és összetételváltozást is tükrözhet.

## A ChatGPT-munkamenet modelljei (GPT‑6.2 Sol auditja, 125 állítás, 29 ábra)
- A külső vizsgálat a már ismert kilenc negyedéven 13,27% MAPE-t közölt a rögzített, beadványalapú pályára és 11,32%, illetve 10,39% MAPE-t két változatára. A gyorsjelentés előtti társbanki frissítés ugyanazon kilenc célnegyedéven 8,92%-ról 7,01%-ra csökkentette a MAPE-t az azonos időpontú alapmodellhez képest. A javulás érzékeny a két legnagyobb nyereségű negyedévre. Egyes gördülő és 50. napi eredmények legfeljebb nyolc célnegyedévre épülnek. Az 5,83%-os eredmény utólag választott növekedési feltevéshez tartozik. A külső futtatási csomagok nélkül ezek részben ellenőrizhető, új tesztre váró eredmények.
- A helyben felépített P1.1 átlátható kontrollként gyengébb volt F-nél. A társbanki panelben 255 helyből 254 SEC-közzétételhez van dokumentált beadvány és elfogadási idő. A kibocsátói nyilvánosságra hozatal pontos ideje és a kinyert pénzügyi értékek többsége még ellenőrzésre szorul.

## Őszinteségi megjegyzések
- A 2024 Q3–2026 Q3 időszak elhasznált; minden rá vonatkozó szám tájékoztató.
- A történeti Y-9C-visszatesztek pszeudo-valós idejűek. A vizsgált 50 korábbi Y-9C jelentésből egynek sem sikerült igazolni az első nyilvános megjelenési dátumát. A rendelkezésre állás és az akkori adatverzió külön ellenőrzést igényel.
- A K-, N1- és P1.2-futtatás döntési feljegyzései dokumentálják a tesztadatok futtatás előtti megjelenítését. A díjhídnál egy rögzített fájl szerkesztését visszavonták, és a fájl hash-ellenőrzése utána sikerült. A feljegyzések szerint a megjelenített tényadatokat a tanulási pontszámokhoz és a rögzített kiválasztási szabályokhoz nem használták. A tesztidőszak új jelöltekre már csak leíró célra használható.
- A 60 jelölt változót tartalmazó adatbázisban 10 sorozat teljesen üres. Ezekhez nem volt helyi forrásállomány, és az adatbázis építésekor a FRED CSV-letöltése hibára futott. A végleges szűrésben 44 egyedi változót próbáltunk ki.

## Javasolt következő lépések
1. **Valós idejű napló.** Elsőként az F pályáját és a vele azonos időpontban elérhető naiv kontrollokat rögzítsük. A 2026 Q4 első célnegyedév határideje 2027. január 14. 00:00 UTC. A 75% F + 25% utolsó érték keverékét és a bevételi, illetve költség-VAR-t előre meghatározott kihívóként lehet naplózni, ha az információs határidő és a modellváltozat rögzíthető. Pontozás azonos célnegyedéveken, horizontonként és komponensenként.
2. **Gyorsjelentés előtti becslés.** Ellenőrizzük a társbanki forrásértékeket és a nyilvánosságra hozatal idejét. A P1.3 egy előre meghatározott időpontban készüljön a napló határideje előtt, az azonos időpontú társbanki adat nélküli NIR-kontrollal és hiányzó társbanki jel esetére rögzített szabállyal.
3. **Feltételes forgatókönyvek.** Adjunk meg kamat-, eszköz- és piaci pályákat, majd mutassuk be, hogyan változik az előrejelzés különböző feltevésekkel. A sávoknál tüntessük fel az azonosítás és a specifikáció érzékenységét.
4. **Adatpótlás és szűrés.** A hiányzó sorozatok pótlása mellett ellenőrizzük a korabeli adatverziókat és a gördülő VAR-becslések stabilitását. Új futásnál a meglévő eredmények megőrzéséhez válasszunk új kimeneti könyvtárat a `--out` argumentummal.

## Fő fájlok
- Végső teszt: `final_test_protocol/FINAL_primary/report.md`
- Hibaelemzés: `research_diagnosis_20261126/DIAGNOSIS.md`
- Rezsimek: `research_regimes_20261126/training_diagnosis/`, `extended_regimes/`
- Modellteszt-döntések: `research_regimes_20261126/model_2024Q2/` (k_test, nni_direct_test, d_fee_bridge), `rebuild_P1_1/`, `rebuild_P1_2/`, `hamilton_gap*/`, `research_drivers_20261126/nii_swap_test/`
- VAR: `research_regimes_20261126/var_decomposition/`, `var_screen/` (újrafuttatás: `python3 research_regimes_20261126/var_screen/run_screen.py --out <új_könyvtár>`; az alapértelmezett kimenet a `var_screen/full/`, ezt nem írjuk felül)
- ChatGPT-audit: `research_regimes_20261126/chatgpt_models_audit/`
- Szakirodalom: `research_regimes_20261126/literature_chatgpt_methods/`, `research_drivers_20261126/haiku_literature/`

## Javítások (GPT-6.2 Sol átnézése alapján)

| Megállapítás | Mi változott | Szakasz |
|---|---|---|
| 1 | Az utolsó érték továbbvitelének MAE-ja 1,018 mrd USD/negyedév (kerekítés javítva) | Minden kipróbált modell |
| 2 | D tájékoztató MAPE-je 35,2%-ra javítva | Minden kipróbált modell |
| 3 | A 60 jelöltből 10 sorozat üres; 44 egyedi változót próbáltunk ki; az 50-es darabszám-állítás kikerült | Mi nem működik; Őszinteségi megjegyzések |
| 4 | R²: becslési és előrejelzési R² külön, skála és horizont megadva; 44,3% / 39,3%; a C888-példa a Nasdaq-modellre cserélve (86,2% / 84,9%) | R² – válasz |
| 5 | Főcím, táblázatcím és lábjegyzet: F a történeti viszonyítási modell; a többi változat leíró összevetés | A lényeg; Minden kipróbált modell |
| 6 | F végső tesztje: az elfogadási feltételek nem teljesültek; a hiba oka feltételesen (utólagos eszközpálya) fogalmazva | A lényeg |
| 7 | D és CF modellcímkék pontosítva (C888-díjhíd; C888 utolsó négy ismert negyedévének átlaga) | Minden kipróbált modell |
| 8 | Mérlegpálya-szabályok: 32 indulópont, hét előre alkalmazható szabály; a felezési szabály összesen 1,1%-kal javított, az eredeti 20 indulóponton 0,4%-kal rontott | Minden kipróbált modell |
| 9 | „Ami működik” rövidebb megfogalmazása; NII-korreláció és MAE-k; a komponensjavulás nem elegendő a PPNR-hez | A lényeg (4.); Mi működik |
| 10 | Bérköltség: a bérköltség/bevétel arány 44% körüli, 30/32 indulóponton stabil; sorrendfüggő hatás, késleltetett hatás nincs | Mi működik |
| 11 | FEVD: feltételes dekompozíció, érzékenységi tartományok, C888 25,7% (fő) és 30,4% (Nasdaq-szűrő) | A lényeg (3.); Mi nem működik; R² – válasz |
| 12 | Bank-only VAR: medián R² NIR 38,4%, NIE 34,2%; a 200–220 teszt közül 14–26 nominálisan szignifikáns; BH után 1, BY után 0 | Mi működik; Mi nem működik |
| 13 | Díjkontroll: egy negyedéves SEC WM modell +0,67 (17 célnegyed); P1.2 elbukott; a kilenc utólagos célnegyed leíró eredmény | Mi működik |
| 14 | Szakirodalom (Guerrieri–Welch, Bolotnyy–Edge–Guerrieri), Hamilton-gap, tervezési sávok pontosítva; szezonalitás: trend-korrigált tanulóidőszaki szintek | A lényeg (3., 5.); Mi működik; Mi nem működik |
| 15 | ChatGPT-munkamenet: kilenc célnegyed, 13,27% / 11,32% / 10,39% / 7,01% MAPE; 254/255 időbélyeg; P1.1 kontroll F alatt maradt | A ChatGPT-munkamenet modelljei |
| 16 | Y-9C-visszatesztek pszeudo-valós idejűek; az 50 korábbi jelentésből egynek sem igazolt első megjelenési dátum; döntési feljegyzések: megjelenítés, nem felhasználás | Őszinteségi megjegyzések |
| 17 | Következő lépések átrendezve: valós idejű napló először (határidő 2027. jan. 14. 00:00 UTC); VAR-szűrő újrafuttatása új `--out` könyvtárral | Javasolt következő lépések; Fő fájlok |
