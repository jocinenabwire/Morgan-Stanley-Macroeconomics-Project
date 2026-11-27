# PPNR 9 negyedéves előrejelzés – módszertani javaslatok

Nov 15, 2026 · @Benjamin

## Kontextus és használat

Ez a dokumentum javaslatgyűjtemény egy 9 negyedéves, Fed-stílusú PPNR-előrejelző modellhez. Egy másik AI-asszisztens írta a konkrét modell ismerete nélkül, ezért semmi sem utasítás: csak azt vedd át, ami a meglévő modellre releváns.

- **Feladat:** a Morgan Stanley PPNR-jének (kamatbevétel, kamatköltség és kapcsolódó tételek) előrejelzése 9 negyedévre, a Fed forgatókönyv-pályái mellett. Ez feltételes előrejelzés.
- **Adat:** negyedéves, 2009-től; a tanítóminta 2024 végéig tart (kb. 64 megfigyelés); az eszköz RStudio.
- **Állapot:** a modellek már léteznek. Stacionaritási és multikollinearitási problémák lehetségesek, ezeket a szerző már figyeli.
- **Kamatrezsim:** 2009–2021 között nagyjából 0–1% körüli kamatok, 2022–23-ban éles emelkedés, azóta magas szint.

Megbízhatósági jelölések: **\[Alap\]** = általános módszertani konszenzus; **\[Mérlegelendő\]** = gyakori, de a konkrét adaton eldöntendő választás; **\[Ellenőrizendő\]** = feltevés, amelyet a tényleges adaton vagy forrásban meg kell erősíteni.

## Diagnosztika: stacionaritás és törések

A kamatsor nem tiszta egységgyök, hanem nagyon perzisztens, rezsimváltó sor, ezért az egységgyökteszteket csak a törések figyelembevételével szabad értelmezni.

- **ADF/PP és KPSS együtt** \[Alap\]: az ADF nullhipotézise az egységgyök, a KPSS-é a stacionaritás. Kis mintán mindkettő gyenge erejű, az ellentmondó eredmény nem hiba. A p-érték nem bizonyítja a nullhipotézist.
- **Törést megengedő tesztek** \[Alap\]: Zivot–Andrews, Perron, Lee–Strazicich. A 2022 körüli ugrás egységgyöknek látszhat a hagyományos tesztekben.
- **Determinisztikus tagok** \[Alap\]: a konstans és trend megválasztása befolyásolja az eredményt. A trend levonása nem szünteti meg az egységgyököt, a felesleges differenciálás pedig túldifferenciálást okoz.
- **Változónként külön vizsgálat** \[Alap\]: a szint, az arány (például NIM), a spread és a változás integráltsági rendjét külön teszteld. Ne feltételezd, hogy minden sor I(1).
- **Rezsimek szemrevételezése** \[Alap\]: ábrázolj gördülő átlagot és szórást, hogy látszódjon, mikor vált a viselkedés.
- **Szezonalitás** \[Mérlegelendő\]: negyedéves bevételi és költségsorokban szezonális minta lehet. Mérlegeld a q/q és az éves (y/y) változás közötti választást.
- **Log-transzformáció** \[Alap\]: dollárszinteknél csak pozitív értékekre alkalmazható, ezt előbb ellenőrizd.

## Specifikáció: szint és differencia együtt

Ahol a differenciálás információt dobna el, az ARDL vagy a hibakorrekciós forma megtartja a hosszú távú kapcsolatot, miközben a rövid távú hatást is modellezi.

```latex
\Delta y_t = \alpha + \lambda\,(y_{t-1} - \theta\, r_{t-1}) + \gamma\,\Delta r_t + \sum_{i=1}^{p} \phi_i\,\Delta y_{t-i} + \varepsilon_t
```

Itt θ a hosszú távú kamatérzékenység, γ a gyors, rövid távú hatás, λ pedig a korrekció sebessége (értelmes értéke −1 és 0 között van).

- **Arányok és spreadek a dollárszintek helyett** \[Mérlegelendő\]: NIM, kamatköltség-ráta, nettó kamatbevétel az átlagos eszközökhöz. Egy spread, például a kamatköltség-ráta mínusz a politikai kamat, valószínűleg stacionáriusabb, és a kointegráló vektor előre rögzíthető (például 1, −1).
- **ARDL és Pesaran–Shin–Smith bounds teszt** \[Alap\]: akkor jó választás, ha a változók vegyesen I(0) és I(1). Kis mintán megbízhatóbb, mint a Johansen.
- **Engle–Granger** \[Alap\]: a becsült reziduum egységgyöktesztjéhez kointegrációra való kritikus értékek kellenek, nem a szokásos ADF-értékek.
- **Johansen-teszt** \[Alap\]: sok változónál, kis mintán gyakran téves rangot ad. Legfeljebb 2–3 változós rendszerben érdemes használni.
- **A hosszú távú vektor becslése** \[Alap\]: ha szintben becsülsz, DOLS vagy FMOLS használható. A sima OLS t-statisztikái ilyenkor nem standard eloszlásúak.
- **Ha nincs kointegráció** \[Alap\]: a differenciák modellje megengedett, de elveszíti a hosszú távú kapcsolatot. Ennek a hatását a 9 negyedéves horizonton érdemes megmérni.
- **Túldifferenciálás gyanúja** \[Alap\]: ha a differenciált sor első autokorrelációja erősen negatív (nagyjából −0,5 körüli), a differenciálás valószínűleg felesleges volt.

## Kamatrezsim és nemlinearitás

A kamatszint hatását gyakorlatilag a 2022–24-es emelkedés azonosítja, ezért a becsült szintérzékenység törékeny, és ezt külön kezelni kell.

- **Kevés variancia a szintben** \[Alap\]: 2009–2021-ben a kamat alig mozgott, a magas kamatú rezsimből pedig nagyjából 12 negyedév van. A szintegyüttható lényegében egyetlen kamatemelési ciklusból származik.
- **Aszimmetria** \[Mérlegelendő\]: a betéti béta (a betéti kamat átgyűrűzése a politikai kamatból) különbözhet emelkedő és csökkenő kamatnál, és késéssel követi a politikai kamatot. Érdemes elosztott késleltetést (distributed lag) vagy külön emelkedés/csökkenés változót kipróbálni.
- **Alsó korlát** \[Alap\]: a betéti kamat nulla közelében nem tud tovább csökkenni, így a kamatköltség és a kamat viszonya nemlineáris. Küszöbös (threshold), spline vagy piecewise lineáris specifikáció segíthet.
- **Rezsimjelző** \[Mérlegelendő\]: rezsimdummy (nulla közeli kamat és normál rezsim), valamint a kamatszint és a dummy interakciója.
- **Hozamgörbe meredeksége** \[Mérlegelendő\]: a 10 éves és a 3 hónapos hozam különbsége hat a NIM-re. A szint és a meredekség együtt mozoghat, ezért kollinearitásra figyelj.
- **Mintaérzékenység** \[Alap\]: becsüld újra a modellt a 2022–24-es szakasz nélkül és vele, és hasonlítsd össze a kamatszint-együtthatót.
- **Forgatókönyv és minta viszonya** \[Ellenőrizendő\]: a súlyosan kedvezőtlen Fed-forgatókönyvekben a rövid kamatok jellemzően lefelé mozognak, amit a 2009–2021-es alacsony kamatú minta lefed. Az élesen felfelé irányuló kamatmozgásról kevés adat van. Az aktuális forgatókönyv pályáját a közzétett Fed-dokumentumban kell megnézni.

## Üzleti struktúrából fakadó törések

A bevételi és eszközszintek nem csak a kamat miatt nem stacionáriusak, mert a bank üzleti összetétele is változott, és ezt a modell könnyen a kamatnak tulajdonítja.

- **Felvásárlások** \[Ellenőrizendő\]: a Morgan Stanley kb. 2020 októberében megvette az E\*TRADE-et, kb. 2021 márciusában az Eaton Vance-t. Az időpontok közelítők. Nézd meg, hogy az adatsorban szintugrást okoznak-e (eszközök, betétek, vagyonkezelési bevételek).
- **Kezelés** \[Mérlegelendő\]: arányosítás (például az eszközhöz vagy az ügyfélvagyonhoz), törésdummy, vagy a törés körüli negyedévek külön kezelése. Különítsd el a szerves és a felvásárlásból származó növekedést.
- **Komponensenkénti modell** \[Mérlegelendő\]: a nettó kamatbevételt és a nem kamat jellegű bevételeket (vagyonkezelés, befektetési banki és kereskedési tevékenység) külön modellezd, eltérő magyarázókkal, például piaci volatilitással, részvényindexszel és kezelt vagyonnal. Az összetevőnkénti becslés kevesebb keresztbehatást okoz, mint az aggregált PPNR.
- **Szabályozói és számviteli törések** \[Ellenőrizendő\]: ellenőrizd, hogy a sor definíciója vagy besorolása változott-e a mintában, mert az is törést okoz.

## Multikollinearitás és túlparaméterezés

Kis mintán, egymáshoz hasonló kamatsorokkal a multikollinearitás várható, és a stressztesztnél nem a pontbecslés, hanem az együtthatók instabilitása a fő veszély.

- **Kamatok és spreadek** \[Mérlegelendő\]: a rövid és a hosszú kamat szinte együtt mozog. Használhatsz egy szintet és egy spreadet (például 10 éves mínusz 3 hónapos) a két szint helyett, ami kevésbé korrelált magyarázópár.
- **Diagnosztika** \[Alap\]: VIF és a feltételességi szám (condition number). Az 5–10 feletti VIF figyelmeztető jel, de önmagában nem ítélet.
- **Forgatókönyv-kockázat** \[Alap\]: a Fed forgatókönyve megtörheti a történeti korrelációkat. Ilyenkor az instabil együtthatók mellett a pálya értelmetlenné válhat, még ha a mintán belüli illeszkedés jó volt.
- **Regularizáció** \[Alap\]: ridge vagy elastic net, főkomponens-/faktoralapú redukció, illetve bayesi zsugorítás (Minnesota-prior). Ezek stabilabb együtthatókat adnak, de torzítást visznek be.
- **Túlparaméterezés** \[Alap\]: kb. 64 megfigyelésnél néhány magyarázó és késleltetés fölött gyors a túlilleszkedés. Ez heurisztika, nem szabály. A BIC kisebb modellt választ, de a mintán kívüli teljesítmény a döntő mérce.
- **Előjel- és nagyságrendi megszorítások** \[Mérlegelendő\]: gazdasági elméletből, például a kamatköltség nem csökkenhet a kamatszint emelkedésével. Ezek stabilizálják a becslést.
- **Együtthatók időbeli stabilitása** \[Alap\]: gördülő vagy rekurzív becslés, CUSUM. Nézd meg, mennyire érzékenyek az együtthatók a minta kezdetére és végére.

## Inferencia és reziduumdiagnosztika

Autokorrelált és heteroszkedasztikus hibák mellett a szokásos standard hibák félrevezetnek, ezért HAC-hiba vagy bootstrap kell, és a reziduumokat minden modellnél ellenőrizni kell.

- **Autokorreláció** \[Alap\]: Breusch–Godfrey-teszt (a Durbin–Watson késleltetett függő változónál nem megbízható) és Ljung–Box-teszt a reziduumon.
- **Heteroszkedaszticitás** \[Alap\]: Breusch–Pagan vagy White. A 2022 utáni nagyobb volatilitás miatt valószínű.
- **HAC- és bootstrap-hibák** \[Alap\]: Newey–West standard hibák, kis mintán gördülő blokk-bootstrap (moving block bootstrap).
- **Szerkezeti törés a reziduumon** \[Alap\]: Chow-teszt ismert töréspontnál, CUSUM és CUSUMSQ, illetve Bai–Perron ismeretlen töréspontoknál.
- **Nem stacionárius reziduum** \[Alap\]: egységgyökös magyarázóknál ál-regresszió gyanúját jelzi, azaz a kointegráció hiányát. Ilyenkor a t-értékek nem értelmezhetők szignifikanciaként.
- **Normalitás** \[Alap\]: a Jarque–Bera-teszt csak az intervallumoknál számít, a pontbecslést nem érinti.

## A 9 negyedéves feltételes előrejelzés

A magyarázó változók pályáját a Fed adja, így nem kell azokat előrejelezni, és a fő kockázat a mintán kívüli extrapoláció, nem az előrejelzés bizonytalansága.

- **Iterált és direkt módszer** \[Mérlegelendő\]: az iterált dinamikus előrejelzésben a hiba halmozódik. A direkt, h lépéses regresszió hibái átfedőek (MA(h−1) szerkezetűek), ezért HAC-hiba kell. Érdemes mindkettőt összevetni.
- **Hibakorrekciós modell viselkedése** \[Alap\]: ha van kointegráció, az előrejelzés a hosszú távú kapcsolat felé konvergál. A korrekciós sebesség legyen közgazdaságilag értelmes, és a rendszer legyen dinamikusan stabil (a sajátértékek az egységkörön belül).
- **Pályák ésszerűsége** \[Alap\]: nézd meg, hogy az arányok (például NIM) a történeti tartományon belül maradnak-e. Ha nem, az gyakran a kamatszint extrapolációját jelzi.
- **Intervallumok** \[Alap\]: reziduum-bootstrap vagy szimuláció, amely a paraméterbizonytalanságot is tartalmazza. A stacionárius feltevésű képletek nem stacionárius változóknál túl szűk intervallumot adnak.
- **A Fed-változók** \[Ellenőrizendő\]: a modellbe csak a forgatókönyvben ténylegesen megadott változók kerülhetnek. Tipikusan ilyenek a rövid és hosszú állampapír-hozamok, a GDP, a munkanélküliség, az infláció, a részvényindex és a volatilitás. A pontos, aktuális listát a közzétett forgatókönyv-dokumentumban kell megnézni.
- **Horizonthoz igazított mérés** \[Alap\]: a hibákat a h = 1…9 horizontokra külön jelentsd, ne csak egyetlen átlagot.

## Validáció, benchmarkok és ésszerűségi vizsgálat

A kevés megfigyelés miatt a validációnak több egymást kiegészítő vizsgálatból kell állnia, mert egyetlen mintán kívüli szakasz kevés információt ad.

- **Gördülő vagy bővülő kezdőpontú backtest** \[Alap\]: ismételd meg a 9 negyedéves előrejelzést több kezdőponttal. A 2024 utáni adatok további, de egyetlen pályát adnak, így kevés információt hordoznak.
- **Naiv benchmarkok** \[Alap\]: random walk, utolsó érték plusz átlagos drift, AR(1) és egyszerű arányalapú modell (például állandó NIM). Ha a modell 9 negyedéves horizonton nem veri a naiv benchmarkot, a kifinomult specifikáció nem indokolt. A Diebold–Mariano-tesztet kis mintán óvatosan értelmezd.
- **Challenger modellek** \[Mérlegelendő\]: legalább 2–3 eltérő specifikáció (hibakorrekciós, differenciamodell, bayesi VAR), valamint előrejelzés-kombináció vagy modellátlagolás.
- **Szenzitivitás** \[Mérlegelendő\]: tolj el párhuzamosan a kamatpályán (például ±100–200 bázisponttal), és nézd meg, hogy a kimenet előjele és nagysága észszerű-e. Hasonlítsd össze a bank közzétett kamatérzékenységi (NII sensitivity) adataival.
- **Mintaérzékenység** \[Alap\]: becslés a 2022–24-es szakasszal és nélküle, rövidebb és hosszabb tanítóablakkal.
- **Dokumentáció** \[Alap\]: a modellkockázat-kezelés szerint (Fed SR 11-7 irányelv) a feltevések, korlátok, ismert gyengeségek és a folyamatos monitoring is a modell részei.

## Prioritási lista és nyitott bizonytalanságok

Ha a javaslatok közül választani kell, ez a sorrend adja a legtöbb információt a legkisebb munkával.

1. Vizsgáld meg változónként az integráltsági rendet, törésekkel együtt.
2. Térj át arányokra és spreadekre ott, ahol most dollárszintek vannak.
3. Ha hosszú távú kapcsolat kell: ARDL vagy hibakorrekciós forma bounds teszttel, a szintvektorra DOLS.
4. Specifikálj rezsim- vagy küszöbhatást a kamatszintre, és mérd a mintaérzékenységet 2022–24-gyel és nélküle.
5. Kezeld a kollinearitást: spread, regularizáció, előjelmegszorítások.
6. Kezeld az üzleti struktúra miatti töréseket (felvásárlások).
7. Végezz 9 negyedéves backtestet naiv benchmarkkal és challenger modellekkel.
8. Ellenőrizd a szenzitivitást és a pályák ésszerűségét a Fed-forgatókönyvvel.

Nyitott bizonytalanságok, amelyeket ez a dokumentum nem tud eldönteni:

- Nem ismert a meglévő modellek specifikációja, a függő változó pontos definíciója (dollárszint vagy arány) és a felhasznált Fed-változók köre.
- A kointegráció léte kb. 64 megfigyelésen statisztikailag alig bizonyítható, ezért gazdasági érvelés is kell mellé.
- A 2022–24-es rezsim egyetlen kamatemelési ciklus, és nem tudni, mennyire általánosítható.
- A felvásárlások időzítése közelítő adat, ellenőrizendő.
