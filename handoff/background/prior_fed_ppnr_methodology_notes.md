# Fed PPNR-modellezési tanulmány – tanulságok a Morgan Stanley PPNR-kódhoz

Oct 25, 2026 · @Benjamin

## Vezetői összefoglaló

A Fed PPNR-modellje nem a teljes PPNR-t jelzi előre, hanem 23 komponenst. Mindegyiket egy mérlegtételhez viszonyított arányként modellezi, legfeljebb három makróváltozóval. A kódod ezzel szemben a PPNR dollárszintjét modellezi, akár nyolc makrófaktorral. Ez a két legnagyobb eltérés, és mindkettő javítható nyilvános adatokból.

A hét legfontosabb tanulság a kódra nézve:

1. **Arányt modellezz, ne szintet.** A Fed minden komponenst egy mérlegtétellel (pl. összes eszköz, kereskedési eszközök) elosztva modellez. Ez kezeli a méretet, és szinte mindig stacionárius célváltozót ad. A dollárpályát a végén, állandó mérleggel visszaszorozva kapja meg.
2. **Bontsd komponensekre.** Legalább a nettó kamatbevétel, a nem-kamat bevétel és a nem-kamat költség legyen külön. A Morgan Stanley 2024-es, 61,7 milliárd dolláros nettó bevételének kb. 81%-a nem-kamat bevétel. Ezért ennek a bontása számít a legtöbbet: kereskedés, befektetési banki díjak, vagyonkezelés.
3. **Kevés makróváltozó, szigorú szűrővel.** A Fed legfeljebb 3 makróváltozót enged. Új változót csak akkor tart meg, ha az legalább 5%-kal csökkenti a 9 negyedéves out-of-sample RMSE-t, nem rontja a stabilitást, és közgazdaságilag értelmes az előjele. A 8 faktorig futó kimerítő keresés ennek az ellentéte.
4. **Az autoregresszív tag az előző négy negyedév átlaga.** A Fed becsült AR-együtthatói 0,40 és 0,94 között vannak, tehát a perzisztencia a legerősebb magyarázó erő. A négynegyedéves átlag az egy negyedéves késleltetéssel szemben a szezonalitást is kisimítja.
5. **Szezonális dummyk ott, ahol a Fed is használja őket.** Pont a Morgan Stanley-típusú tételeknél (kereskedés, befektetési banki díjak, kompenzáció) van negyedéves dummy, és jellemzően az első negyedév az erős. A kódod 4. szakasza már kimutatja a szezonalitást, de az előrejelző modellek nem használják.
6. **Változásokat használj, ne trendelő szinteket.** A Fed a VIX éves változását, a BBB-felár változását és a részvényindex hozamát használja. A log Dow Jones szint (a Core3 egyik változója) trendel, ami látszólagos (spurious) regressziót okozhat.
7. **Döntsd el: előrejelzés vagy forgatókönyv-vetítés.** A Fed modelljei egy adott makrópályára kondicionált vetítések, egyidejű makróváltozókkal. A kódod késleltetett makróval jelez előre. A Fed 2025-ös forgatókönyv-csomagja, amelyből a historikus makróadataid származnak, a baseline és a súlyosan kedvezőtlen pályát is tartalmazza.

## A tanulmány röviden

A dokumentum a Fed hivatalos modelldokumentációja a felügyeleti stresszteszt PPNR-moduljáról (*Supervisory Stress Test Model Documentation: PPNR Model*, 2025. október, frissítve 2025. decemberben, 255 oldal). Két modellcsomagot ír le: a 2025-ös stresszteszten használtat, és a 2026-ra javasoltat. Mindkettőhöz nyilvános véleményezést kér, ezért minden alfejezet végén kérdéslista van.

A cél nem pontos előrejelzés, hanem 9 negyedéves vetítés minden stresszteszt-bankra, a Fed által adott makró-forgatókönyv mellett. A PPNR definíciója ugyanaz, mint a kódodban: kamatbevétel − kamatkiadás + nem-kamat bevétel − nem-kamat költség. A Fed kivesz belőle néhány tőkesemleges vagy máshol modellezett tételt (goodwill-értékvesztés, működési kockázati veszteségek, egyszeri fúziós költségek).

|  | 2025-ös modellcsomag (jelenlegi) | 2026-ra javasolt csomag |
| --- | --- | --- |
| Fő módszer | Panelregresszió négynegyedéves AR-taggal, banki fix hatásokkal | Strukturális modellek, iparági diszkontfaktorok, hatékonysági ráta |
| Kamatbevétel és -kiadás | 14 komponens: 11 regresszió, 3 strukturális modell | Tételes (pozíciószintű) strukturális modellek; kereskedési nettó kamat regresszióval |
| Nem-kamat bevétel | 5 regresszió + 1 medián modell | 10 üzletági diszkontfaktor-pálya a bankok saját vetítéseiből |
| Nem-kamat költség | Kompenzáció, tárgyi eszköz, egyéb külön | Egyetlen modell: költség = hatékonysági ráta × bevétel |
| Adat | FR Y-9C 1991-től, pro forma fúziós korrekcióval | FR Y-14Q/14A (tételes és bankvetítési adatok, nem nyilvánosak) |
| Váltás oka | – | Az AR-tag volatilissé teszi a vetítéseket, a fix hatások nehezen értelmezhetők |

A kódod szempontjából a 2025-ös csomag a közvetlenül átvehető. Ez FR Y-9C-adatokon fut, és ezekből egyetlen bankra is reprodukálható. A 2026-os javaslat ötletei (nettósítás, költség a bevételhez kötve, diszkontfaktor-pálya) adaptálhatók, de a becslésükhöz használt adatok nem nyilvánosak.

## Mit érdemes modellezni

A Fed célváltozója mindig egy arány: a komponens negyedéves bevétele vagy költsége osztva a hozzá tartozó mérlegtétellel. A dokumentum ezt két okkal indokolja: így kezelhető a bankok közötti méretkülönbség, és ez szinte mindig stacionárius célváltozót ad. Nem stacionárius célváltozónál látszólagos korreláció és robbanó előrejelzés jöhet ki. A dollárpályát a Fed a végén kapja meg: a vetített arányt megszorozza az induló negyedév mérlegtételével, amelyet a teljes 9 negyedévre állandónak vesz.

A kódod a PPNR szintjét modellezi milliárd dollárban, és ADF/KPSS-tesztekkel vizsgálja a stacionaritást. Az arányos célváltozó ezt a problémát nagyrészt megkerüli. A PPNR-t utána a komponensek összegeként kapod meg, pontosan az A1 egyenlet szerint, ahogy a kódod 2. szakasza is számolja.

**A nettósítás a Morgan Stanley-nél különösen fontos.** 2024-ben a kamatbevétel 57,3, a kamatkiadás 45,5 milliárd dollár volt, a nettó kamatbevétel csak 11,8 milliárd. Ha a két bruttó áramlást külön modellezed, kis relatív hibáik is nagy hibát adnak a nettóban. A Fed 2026-os javaslata pont ezért modellezi nettóként a kereskedési kamatbevételt és -kiadást, a nettó kereskedési eszközökkel osztva.

Javasolt célváltozók a Morgan Stanley-re. A számlálók és a nevezők a dokumentum A2 és A3 táblája szerinti FR Y-9C mnemonikok, így ugyanabból a forrásból tölthetők le, amellyel a kódod már most egyeztet (RSSD 2162966).

| Komponens | Számláló (FR Y-9C) | Skálázó mérlegtétel | Fed-modell 2025-ben |
| --- | --- | --- | --- |
| Nettó kamatbevétel | összes kamatbevétel − összes kamatkiadás | összes eszköz (BHCK2170) | 14 külön komponens; az egyben kezelés a nettósítási elv adaptációja |
| Kereskedési bevétel | BHCKA220 | kereskedési eszközök (BHCK3545) | Regresszió, AR-tag, szezonális dummyk |
| Befektetési banki díjak | BHCKC886 + BHCKC888 + BHCKB491 | összes eszköz | Regresszió, AR-tag, szezonális dummyk |
| Bizalmi és biztosítási díjak | BHCK4070 + BHCKC887 + BHCKC386 + BHCKC387 | összes eszköz − kereskedési eszközök | Regresszió, AR-tag, szezonális dummyk |
| Egyéb nem-kamat bevétel | a maradék | összes eszköz | Az utolsó 8 negyedév mediánja, lapos pálya |
| Kompenzáció | BHCK4135 | összes eszköz | Regresszió, AR-tag, szezonális dummyk (nagy bankoknál) |
| Egyéb nem-kamat költség | a maradék (benne a tárgyi eszköz, BHCK4217) | összes eszköz | Medián modell; a tárgyi eszköz külön regresszió |

Néhány aránynál a Fed nullás alsó korlátot alkalmaz. Ha a kódodban egy arány negatívra vetülne (pl. díjbevétel), érdemes ugyanezt beépíteni.

## Módszercsaládok és teljesítményük

A 2025-ös csomagban a 23 komponensből 18-at panelregresszió, 3-at strukturális modell, 2-t medián modell vetít. A Fed szerint a regressziók out-of-sample jól teljesítettek, válságidőszakokban is. A 2026-os javaslat mégis eltávolodna tőlük, mert az AR-tag a késleltetett teljesítménytől teszi függővé a vetítést, és ez cikluson át ingadozó eredményt ad.

| Modelltípus | Hogyan működik | Mikor használja a Fed | Mit vehetsz át |
| --- | --- | --- | --- |
| Panelregresszió AR-taggal (2025) | Arány = ρ · (előző 4 negyedév átlaga) + makróváltozók + banki fix hatás + 7 éves gördülő fix hatás + szezonális dummyk | 18 komponens, ahol hosszú FR Y-9C-idősor és erős makróérzékenység van | A teljes specifikáció egyetlen bankra is felírható; a fix hatás itt egyszerűen konstans |
| Strukturális modell | Bevétel = k · 3 hónapos hozam · mérleg, ahol k az induló negyedév hozamaránya; vagy tételes instrumentumadat | Homogén, közvetlenül kamatlábhoz kötött tételek (repo, alárendelt adósság) | A repo- és kereskedési kamatra egyszerű „kalkulátor” benchmark |
| Medián modell | Az utolsó 8 negyedév arányának mediánja, lapos pálya | Ahol nincs stabil makrókapcsolat („egyéb” tételek) | Erős, egyszerű benchmark a nem makróérzékeny maradékra |
| Diszkontfaktor (2026, javasolt) | Üzletági bevétel = utolsó 12 negyedév átlaga × iparági pálya, a pálya regresszió a forgatókönyv változóira | 10 nem-kamat üzletág, a bankok saját stresszvetítései alapján | A Fed által közölt együtthatók külső benchmarkként alkalmazhatók |
| Hatékonysági ráta (2026, javasolt) | Költség = max(0, ER × bevétel), ahol ER = konstans + trend + bevételi mix | Teljes nem-kamat költség egy modellben | A költség a bevételhez kötve, nem függetlenül vetítve |

A regressziós keret részletei, amelyek a kódodba is átültethetők:

- **Előrejelzés iterálva.** A Fed negyedévről negyedévre lép. Minden lépésben újraszámolja az AR-tagot a saját előző előrejelzéseiből, és csak a legvégén szoroz mérleggel. Ez a 9 negyedéves pálya rekurzív (iterált) előállítása, nem horizontonként külön becsült (direkt) modell.
- **AR-tag csak akkor, ha megéri.** A Fed BIC-cel hasonlítja össze az AR-taggal és anélkül becsült modellt, ugyanazon a mintán. Ha a különbség legfeljebb 5%, az egyszerűbb, AR nélküli modell nyer.
- **Szerkezeti törések dummykkal.** Fúziók és számviteli változások miatt cégspecifikus törésdummyk vannak, az AR-tesztben pedig 2009 Q1 utáni dummy. A 7 éves gördülő fix hatás a vetítést a bank közelmúltbeli átlagához húzza vissza; 3–7 éves ablakot teszteltek, és a 7 év lett a legjobb.
- **Linearitás.** Az egyetlen nemlinearitás a VIX négyzete egy kamatkiadás-modellben. Aszimmetrikus válaszokat is teszteltek, de nem vették át, mert out-of-sample nem voltak jobbak.

A dokumentum által idézett irodalom egybevág a kódod eddigi tapasztalatával. Albertazzi és Gambacorta (2009) szerint a magyarázó erő nagy része a késleltetett függő változóból jön, nem a makróváltozókból. Stiroh (2004) gyenge kapcsolatot talált az üzleti ciklus és a nettó kamat-, illetve nem-kamat bevétel között. Ez alapján várható, hogy egy naiv vagy AR-benchmarkot nehéz lesz makróval megverni.

## Makróváltozók és forgatókönyvek

A Fed a változókat előre rögzített közgazdasági kapcsolatokból indítja, és csak szigorú szűrőkön át bővíti őket. A Morgan Stanley-szerű tételeknél a kulcsváltozók a BBB-felár változása, a VIX változása és a részvényindex hozama. A kódod 16 hazai makróváltozója ugyanaz a készlet, amelyből a Fed is választ.

A kiválasztás menete a dokumentum szerint:

1. **Benchmark:** makróváltozó nélküli modell, fix hatásokkal és az AR-tagról hozott BIC-döntéssel.
2. **Intuitív modell:** tankönyvi (Mishkin, Cecchetti) kapcsolatok alapján előre kiválasztott változók; csak a szignifikánsak maradnak.
3. **Kiterjesztett modell:** az összes változót és transzformációt egyenként hozzáadja, és a 10 legjobb BIC-ű szignifikánsat tartja meg. Ez felső korlát, nem cél.
4. **Stepwise:** legfeljebb 3 makróváltozós kombinációk az előző lépések jelöltjeiből.
5. **Szűrők:** a 9 negyedéves out-of-sample RMSE aránya az előző modellhez képest legfeljebb 0,95 legyen; az out-of-sample előrejelzések szórása a 2010 Q2–2018 Q4 indulópontokon ne nőjön; nagyobb legyen a különbség a súlyosan kedvezőtlen és a baseline vetítés között; az előjel feleljen meg a közgazdasági várakozásnak.

A dimenziócsökkentési szabályok közvetlenül átvehetők a kódodba. Minden változóból csak egy transzformáció maradhat (a legkisebb BIC-ű). Erősen korrelált változók közül csak egy maradhat. Ha a késleltetett és az egyidejű változat is szignifikáns, az egyidejű marad, de szint és változás együtt szerepelhet. A 3 hónapos hozamon kívül kamatláb csak a 3 hónapos hozamhoz mért felárként kerülhet be.

### A Morgan Stanley szempontjából releváns komponensek

Az együtthatók a dokumentum A4, A5, A9 és A10 táblájából valók. A célváltozók mértékegysége ott nincs feltüntetve, ezért az előjelek és az arányok az informatívak, nem az abszolút méret.

| Komponens | 2025-ös makróváltozók (együttható) | AR-tag (ρ) | Szezonalitás | 2026-os javaslat |
| --- | --- | --- | --- | --- |
| Kereskedési bevétel, fix kamatozású (nagy bankok) | BBB-felár változása / (1 + előző BBB-hozam): −3,918 | 0,519 | Q1: +3,08, Q2: +2,05 | Sales & trading pálya: Dow Jones negyedéves hozama, 1,748 |
| Kereskedési bevétel, egyéb (nagy bankok) | nincs makróváltozó | 0,493 | Q1: +1,17, Q2: +0,52 | ua. |
| Befektetési banki díjak (nagy bankok) | VIX éves változása: −0,001; BBB-felár változása: −0,071 | 0,833 | Q3: −0,044 | Dow Jones negyedéves hozama: 1,810; BBB-felár: −0,081 |
| Bizalmi és biztosítási díjak | VIX éves változása: −0,0003 | 0,792 | van, de nem szignifikáns | Vagyonkezelés: Dow Jones kumulált hozama, 0,605 |
| Kompenzáció (nagy bankok) | BBB-felár változása: −0,081 | 0,885 | Q1: +0,085, Q2: +0,031 | Teljes költség a hatékonysági rátán át |
| Kereskedési eszközök kamatbevétele | 3 hónapos hozam: 0,161; BBB-felár: 0,083 | 0,543 | nincs | Nettó kereskedési kamat: 3 hónapos hozam, 0,278 |
| Kereskedési kötelezettségek és egyéb hitel kamatkiadása (nagy bankok) | 3 hónapos hozam: 0,403; VIX: 0,0005; VIX²: −0,00001 | 0,449 | nincs | Egyéb hitelfelvétel: BBB-hozam, 0,254 |

Két tanulság emelkedik ki. A nem-kamat tételeknél a Fed szinte mindig **változást** használ (felárváltozás, VIX éves változása, részvényhozam), nem szintet. A Core3 benchmarkod (log Dow Jones szint, VIX szint, BBB−10 éves felár szint) ezért nem a Fed logikáját követi. A kereskedési bevételre a Fed egy egyszerűbb alternatívát is mérlegel: egyetlen modellt a log Dow Jones változásával, AR-tag és szezonalitás nélkül. Ezt robusztusnak találta a 2008-as válságra és a Volcker-szabály utáni időszakra is.

**A forgatókönyv-adat a kezedben van.** A Fed modelljei egyidejű makróváltozókkal dolgoznak, és a vetítés egy adott makrópályára kondicionált. A Fed 2025-ös forgatókönyv-csomagja a kódod által használt historikus tábla mellett a baseline és a súlyosan kedvezőtlen pályát is tartalmazza, ugyanazokkal a változókkal. Ezekkel a modelled pontosan azt tudja kiszámolni, amire a Fed használja a sajátját: milyen PPNR-pálya adódik egy adott makrópályára.

## Validáció és értékelés

A Fed elsődleges mércéje a 9 negyedéves out-of-sample RMSE, amelyet arányban és dollárban is kiszámol. Ezt két további szempont egészíti ki: a vetítések stabilitása az újrabecslések között, és a makróérzékenység. Egy jobb RMSE önmagában nem elég egy változó megtartásához.

A dokumentumban leírt értékelési elemek:

- **Pontosság:** 9 negyedéves out-of-sample RMSE, elsősorban bankszinten, másodsorban iparági aggregátumban. A recessziós időszakokra 7 negyedéves horizontot is néznek.
- **Elfogadási küszöb:** új változó csak akkor marad, ha az új és a régi modell RMSE-jének aránya legfeljebb 0,95.
- **Stabilitás:** a modellt negyedévente újrabecsülik a 2010 Q2–2018 Q4 indulópontokra, és az out-of-sample előrejelzések szórását mérik. Ez a szórás egy új változótól nem nőhet.
- **Makróérzékenység:** korábbi stressztesztciklusokban összevetik a súlyosan kedvezőtlen és a baseline vetítést; azonos pontosság mellett az érzékenyebb modell nyer.
- **Illeszkedés a mintán belül:** csak másodlagos szempont, a teljes mintán, 2010 után, NBER-recessziókban és a 2008-as válságban vizsgálják.

A dokumentum nem írja ki, milyen makrópályával készülnek a visszatesztelt vetítések. Stresszteszt-modelleknél a szokásos megoldás a ténylegesen realizált makrópálya, mert a modell kérdése az, hogy egy ismert pályára jól vetít-e.

| Szempont | Fed | A kódod jelenleg |
| --- | --- | --- |
| Horizont | 9 negyedév; recesszióban 7 | 1–3 negyedév |
| Előrejelzés módja | Iterált pálya, egyidejű makróra kondicionálva | Direkt, horizontonként külön modell, késleltetett makróval |
| Indulópontok | 2010 Q2–2018 Q4, negyedévente újrabecsülve | 2018–2022 kiválasztás, 2023–2024 ellenőrzés, bővülő ablak |
| Benchmark | Makró nélküli modell (fix hatás + AR) | Naiv, differenciált AR(1), Core3 |
| Kiválasztás | ≥5% RMSE-javulás, stabilitás, érzékenység, előjel | A legkisebb kiválasztási RMSE akár milliónyi modell közül |
| Mértékegység | Arány és dollár | Milliárd dollár |
| Stabilitás mérése | Az előrejelzések szórása az indulópontok között | Nincs |

A kódodban van egy elem, ami a Fed leírásánál szigorúbb: a kiválasztástól elkülönített 2023–2024-es ellenőrzési időszak (bár a kódod kommentje szerint ezt már megnézted). Ezt érdemes megtartani. Horizontonként csak kb. 6–8 megfigyelés esik bele, ezért önmagában zajos, de a kiválasztástól független.

## Összevetés a jelenlegi kóddal

A kódod a PPNR-definícióban, a forrásegyeztetésben és a benchmarkokban egyezik a Fed gyakorlatával. A célváltozóban, a makróváltozók számában és a kiválasztás módjában viszont ellentmond neki. Az alábbi tábla a dokumentum keretrendszer-fejezetét veti össze a kód 1–9. szakaszával.

| Téma | Fed (2025-ös csomag) | A kódod | Értékelés |
| --- | --- | --- | --- |
| PPNR-definíció, forrás | A1 egyenlet, FR Y-9C | Ugyanaz, a 2024-es FR Y-9C-adatokkal egyeztetve | Egyezik |
| Célváltozó | Komponens / mérlegtétel arány | PPNR szintje milliárd dollárban | Ellentmond |
| Bontás | 23 komponens | A komponenseket kiszámolja, de csak a teljes PPNR-t modellezi | Hiányzik |
| Perzisztencia | Négynegyedéves átlag mint AR-tag, BIC-döntéssel | PPNR\[t\] kötelező regresszorként (ARX), differenciált AR(1) benchmark | Részben |
| Makróváltozók száma | Legfeljebb 3 | 1–8 | Ellentmond |
| Kiválasztás | Stepwise, BIC, ≥5% OOS-javulás, stabilitás, előjel | Kimerítő keresés, a legkisebb kiválasztási RMSE nyer | Ellentmond |
| Transzformációk | Változónként egy; kamatlábak a 3 hónapos hozamhoz mért felárként | Szint és változás is; 6 hozam szintben, egymással erősen korrelálva | Részben |
| Szezonalitás | Negyedéves dummyk az együttes szignifikancia alapján | Tesztelve (4. szakasz), de a modellekben nincs | Részben |
| Szerkezeti törések | Törésdummyk, 2009 utáni dummy, 7 éves gördülő fix hatás | Nincs | Hiányzik |
| Előrejelzés módja | Iterált 9 negyedéves pálya, egyidejű makróra kondicionálva | Direkt 1–3 negyedéves, késleltetett makróval | Részben |
| Benchmark | Makró nélküli modell (fix hatás + AR) | Naiv, differenciált AR(1), Core3 | Egyezik |
| Stabilitás mérése | Az előrejelzések szórása az indulópontok között | Nincs | Hiányzik |
| Stacionaritás | Az arányos célváltozó megoldja | ADF/KPSS-tesztek, de a keresés szinteken fut | Részben |
| Keresztmetszet | Panel 30+ bankkal, mérlegsúlyos becslés | Egyetlen bank, 64 negyedév | Hiányzik |

A keresztmetszetnél a különbség adatkorlát, nem hiba. A Fed maga írja, hogy az egyedi bankokra becsült regressziók kevesebb megfigyelésből dolgoznak, ezért az együtthatóik és a vetítéseik szórása nagyobb. Ez pontosan a kódod helyzete, és ez indokolja a kevés változót és a szigorú kiválasztást.

## Javasolt fejlesztések

Az első hat lépés a meglévő adatokból és néhány letölthető FR Y-9C-tételből megvalósítható, és együttesen kiváltja a C++-os kimerítő keresést. A sorrend fontossági sorrend: az 1–2. lépés dönti el, mit modellezel, a többi erre épül.

| # | Fejlesztés | Fed-alap | Konkrét lépés a kódban | Ráfordítás |
| --- | --- | --- | --- | --- |
| 1 | Kondicionált vetítés a Fed forgatókönyveire | Egyidejű makró, 9 negyedéves pálya | Töltsd be a 2025-ös baseline és súlyosan kedvezőtlen táblát; a modellek egyidejű makróval fussanak; a visszateszt a realizált makrópályával | Kicsi |
| 2 | Arányos célváltozó, három komponens | Arány × állandó mérleg | Töltsd le a BHCK2170 és BHCK3545 tételt; modellezd külön a nettó kamatbevétel, a nem-kamat bevétel és a nem-kamat költség összes eszközhöz mért arányát | Közepes |
| 3 | Négynegyedéves AR-tag BIC-döntéssel | A1 tábla, BIC-szabály | `year_ar()` minden komponensre; AR-taggal és anélkül becsült modell ugyanazon a mintán; legfeljebb 5% BIC-különbségnél AR nélkül | Kicsi |
| 4 | Kiválasztás a Fed szabályaival | Legfeljebb 3 makró, ≥5% javulás, előjel, stabilitás | A 7–9. szakasz helyett `fed_select()`; kiinduló változók komponensenként a Fed tábláiból (lásd a Makróváltozók fejezetet) | Közepes |
| 5 | Stacionárius transzformációk | Változások és felárak | A Core3 helyett: Dow Jones negyedéves hozama, VIX éves változása, BBB-felár változása; hozamok csak a 3 hónaposhoz mért felárként | Kicsi |
| 6 | Szezonalitás és szerkezeti törés | Negyedéves dummyk, 7 éves gördülő fix hatás | A 4. szakasz `quarterly_test()`-je a komponensmodellekre; egy banknál a gördülő fix hatás egy 2018 Q1-től 1-es dummy, out-of-sample tesztelve | Kicsi |
| 7 | 9 negyedéves értékelés és stabilitás | 9 negyedéves RMSE, szórás az indulópontok között | Iterált pálya; RMSE arányban és dollárban; az indulópontonkénti vetítések szórása mint stabilitási mutató | Közepes |
| 8 | Költség a bevételhez kötve | 2026: hatékonysági ráta | Nem-kamat költség = hatékonysági ráta × bevétel; a ráta 2024-ben 71,1% volt (43,9 / 61,7 mrd USD) | Közepes |
| 9 | Bevételbontás és Fed-benchmark | 2025: komponensek; 2026: diszkontfaktor-együtthatók | Kereskedés, befektetési banki díjak, bizalmi díjak külön; a Fed közölt diszkontfaktor-együtthatói külső viszonyítási pontként | Nagy |
| 10 | Opcionális: társbanki panel | Panel + mérlegsúlyos becslés | Goldman Sachs, JPMorgan, Citi, Bank of America FR Y-9C-adatai; banki fix hatás, mérlegsúly | Nagy |

### Kódvázlat az 1–4. lépéshez

A vázlat a kódod meglévő objektumaira épül (`ms_ppnr_2025`, `ppnr_forecast_origins()`). Nem futtattam, mert az adatfájlok nincsenek nálam. A `total_assets` oszlop az FR Y-9C BHCK2170 tétele, ezt hozzá kell csatolni.

```r
# Component ratios to total assets (FR Y-9C BHCK2170), as in the Fed's Equation A2
ratios <- with(ms_ppnr_2025, data.frame(
  nii   = (Total.interest.income - Total.interest.expense) / total_assets,
  nonii = Total.noninterest.income / total_assets,
  nie   = Total.noninterest.expense / total_assets))

# Year AR term: mean of the previous four quarters
year_ar <- function(z) {
  out <- rep(NA_real_, length(z))
  for (t in 5:length(z)) out[t] <- mean(z[(t - 4):(t - 1)])
  out
}

# Iterated projection: recompute the AR term from projected values each step
project_path <- function(fit, history, macro_path, quarter, h = 9, floor = -Inf) {
  path <- numeric(h)
  for (s in seq_len(h)) {
    new <- data.frame(year_ar = mean(tail(history, 4)), macro_path[s, , drop = FALSE],
                      quarter = factor(quarter[s], levels = paste0("Q", 1:4)))
    path[s] <- max(floor, predict(fit, newdata = new))
    history <- c(history, path[s])
  }
  path
}

# Forward selection with the Fed's guardrails (adapted for one bank)
# oos_rmse(): 9-quarter iterated out-of-sample RMSE; Inf if a sign is wrong
fed_select <- function(base, candidates, oos_rmse, max_macro = 3, threshold = 0.95) {
  chosen <- character(0); best <- oos_rmse(base)
  while (length(chosen) < max_macro) {
    left <- setdiff(candidates, chosen)
    if (!length(left)) break
    trial <- vapply(left, function(v) oos_rmse(c(base, chosen, v)), numeric(1))
    if (min(trial) / best > threshold) break
    chosen <- c(chosen, names(which.min(trial))); best <- min(trial)
  }
  chosen
}
```

A `fed_select()` egyszerűsített előre lépő kiválasztás, nem a Fed teljes háromszintű eljárása. A lényeges elemeket tartja meg: legfeljebb három makróváltozó, 5%-os javítási küszöb, előjelellenőrzés. A stabilitási feltétel az `oos_rmse()` mellé egy második függvényként építhető be.

## Korlátok és nyitott kérdések

A Fed modelljei 30-nál több bank paneljére és részben nem nyilvános adatokra (FR Y-14Q/14A) épülnek. Egyetlen bank 64 negyedévére ezekből a logika és a szabályok vehetők át, a becsült együtthatók csak viszonyítási pontként. A 2026-os csomag javaslat, nyilvános véleményezésre bocsátva, és véglegesítése nem biztos.

Amit a riport lefed: a keretrendszer-fejezetet (6–40. oldal) teljes egészében, a Morgan Stanley szempontjából releváns komponenseket (kereskedés, befektetési banki és bizalmi díjak, kompenzáció, kereskedési kamatbevétel és -kiadás), a becsült paraméterek tábláit, valamint a 2026-os javaslatok fejezetét (167–255. oldal). A lakossági banki komponenseket (hitelek, betétek, jelzáloglevelek tételes modelljei) csak átfutottam, mert a Morgan Stanley bevételeiben kis súlyúak.

Nyitott kérdések, amelyek eldöntik, melyik javaslat mennyit ér:

- [ ] A kurzusfeladat célja pont-előrejelzés vagy forgatókönyv-vetítés? Ettől függ, hogy késleltetett vagy egyidejű makróváltozókkal érdemes dolgozni.
- [ ] Van-e a céges CSV-ben mérlegadat (összes eszköz, kereskedési eszközök)? Ha nincs, az FR Y-9C-ből kell letölteni.
- [ ] Belefér-e a projekt kereteibe a nem-kamat bevétel üzletági bontása, vagy maradjon a három fő komponens?
- [ ] Elfogadható-e a feladatban társbankok adatainak bevonása (panel), vagy kifejezetten egybankos modell a cél?

Forrás: Federal Reserve Board, *Supervisory Stress Test Model Documentation: Pre-Provision Net Revenue (PPNR) Model*, 2025. október, frissítve 2025. december (feltöltött PDF). A Morgan Stanley 2024-es számai a kódodban szereplő FR Y-9C-egyeztetésből valók.
