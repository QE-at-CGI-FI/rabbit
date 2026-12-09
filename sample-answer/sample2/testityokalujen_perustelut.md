# Testityökalujen valintojen perustelut

## Tavoite

Rabbit koostuu selaimessa näkyvästä käyttöliittymästä, julkisesta API-palvelusta, sisäisestä laskentapalvelusta, laskentakoodista sekä Railway-ympäristössä ajettavista konteista. Työkalut valitaan näiden vastuurajojen testaamiseen.

Tavoite ei ole ottaa käyttöön mahdollisimman montaa testaustyökalua. Hyvä testikokonaisuus sisältää nopeita, kohdennettuja testejä, jotka epäonnistuvat oman vastuunsa vuoksi, sekä pienemmän määrän laajempia testejä, jotka tarkistavat komponenttien yhteistoiminnan.

## Suositeltu perustyökalusto

### `pytest` — Python-yksikkö- ja palvelutestit

`pytest` sopii `rabbit.py`-laskennan ja Python-palvelukerrosten testien suorittamiseen. Se mahdollistaa testien organisoinnin kerroksittain ja riippuvuuksien eristämisen.

Laskentakoodin testit kannattaa pitää erillään HTTP-palvelun testeistä. Kun laskentasääntö muuttuu väärin, laskennan testin tulisi kertoa siitä suoraan. API- tai selainajon ei pitäisi olla ainoa tapa löytää tämä virhe.

### `tox` — Python-versioiden testimatriisi

`tox` luo erilliset testausympäristöt eri Python-tulkeille ja suorittaa niissä saman komentosarjan, kuten `pytest`-testit. Tämä sopii Python-version päivitykseen: nykyisen ja tavoitellun tulkin tulokset voi erottaa ympäristöittäin. [tox-dokumentaatio kuvaa testien ajamista useilla Python-versioilla](https://tox.wiki/en/latest/how-to/usage.html).

`tox` tarkistaa Python-ympäristöjen yhteensopivuutta, mutta sen virtuaaliympäristö ei täysin vastaa Docker-kuvan käyttöjärjestelmäpaketteja, järjestelmäkirjastoja tai käynnistysasetuksia. Siksi se täydentää, ei korvaa, kohdeversiolla rakennettujen konttien integraatioajoa.

### `requests` — julkisen HTTP-rajapinnan testit

`requests` toimii `pytest`-testien HTTP-asiakkaana, kun testataan julkaistua API:a sen julkisen osoitteen kautta. Tällainen testi tarkistaa HTTP-sopimusta oikeasta asiakasnäkökulmasta.

Nämä testit tulee nimetä ja raportoida API-testauksena. Jos pyyntö epäonnistuu, virhe voi johtua esimerkiksi API:n saavutettavuudesta tai sopimuksesta; testi ei yksin paikanna sisäisen laskennan virhettä. Nopeampia ja rajatumpia palvelutestejä varten laskentapalvelun voi korvata mockilla.

### Playwright — rajattu selain- ja päästä päähän -testaus

Playwright sopii käyttöliittymän toiminnan ja pienen määrän keskeisiä käyttäjäpolkuja testaamiseen. Se pystyy tarkistamaan yhteisen polun selaimesta käyttöliittymän kautta API:in.

Playwright CLI on hyödyllinen tutkivaan tarkasteluun ja verkko- sekä konsolihavaintojen tekemiseen. Automaattisiin regressiotesteihin kannattaa ylläpitää toistettavia Playwright-testejä. Päästä päähän -testien määrän kannattaa pysyä rajattuna, koska epäonnistuminen voi johtua mistä tahansa ketjun osasta.

### Schemathesis — OpenAPI-kuvauksesta generoidut API-testit

Schemathesis voi generoida API-pyyntöjä OpenAPI-kuvauksesta ja tarkistaa rajapinnan käyttäytymistä monenlaisilla syötteillä. Se täydentää käsin kirjoitettuja, selkeästi nimettyjä sopimustestejä.

Generoidut testit voivat paljastaa reuna- ja syöteyhdistelmiä, joita käsin ei ole huomattu. Epäonnistuneesta ajosta pitää säilyttää raportti ja tarkka syöte, jotta havainto voidaan toistaa ja korjata oikeassa kerroksessa.

### Docker Compose — paikallinen monen kontin integraatioympäristö

Docker Compose käynnistää API- ja laskentapalvelun samanlaiseen kahden palvelun rakenteeseen kuin paikallinen käyttöönotto. Se soveltuu API:n ja sisäisen laskentapalvelun välisen todellisen yhteyden integraatiotarkistukseen.

Compose ei itsessään ole testirunneri eikä konttikuvan haavoittuvuusskanneri. Sen tehtävä on tarjota toistettava ajonaikainen ympäristö, jossa esimerkiksi `pytest`- tai `Playwright`-testit voidaan suorittaa. Mockattua API-testiä ei pidä merkitä aidoksi palveluiden integraatiotestiksi.

### Trivy — konttikuvan haavoittuvuuksien ja konfiguraation tarkistus

Trivy täydentää Composea eri riskissä: sillä voidaan tarkastaa rakennettu konttikuva tunnettujen haavoittuvuuksien ja kuvan konfiguraatio-ongelmien varalta. Se sopii ajettavaksi julkaisuputkessa kuvan rakentamisen jälkeen ja ennen julkaisua. [Trivyn konttikuvaskannerin dokumentaatio](https://trivy.dev/docs/latest/guide/target/container_image/) kuvaa kuvan haavoittuvuus- ja konfiguraatiotarkistuksia.

Trivy ei kerro, käynnistyykö Rabbitin API ja laskentapalvelu oikein tai toimiiko niiden välinen verkkoyhteys. Siihen tarvitaan edelleen Compose-pohjainen integraatioajo ja julkaistun palvelun savukoe. Jos ympäristö rakentaa kuvan vain etänä eikä skannattua artefaktia saada saataville, tarkistus on kytkettävä lähteisiin tai rakennusvaiheeseen tavalla, joka vastaa julkaistavaa kuvaa.

## Riskikohtaiset täydentävät työkalut

### WireMock — sisäisen palvelukutsun hallittu simulointi

WireMock sopii API:n tai muun kutsuvan palvelun testaamiseen, kun halutaan hallita laskentapalvelulta saatavia vastauksia, viiveitä tai virheitä. Tämä tekee esimerkiksi aikakatkaisu- ja virheenkäsittelytesteistä toistettavia.

Mockaus vastaa kysymykseen, miten kutsuva palvelu käsittelee tietyn vastauksen. Se ei todista, että oikea laskentapalvelu toimii tai että Railwayn yksityisverkko on kunnossa. Siksi rinnalle tarvitaan rajattu integraatioajo oikeaa palvelua vasten.

### `cosmic-ray` — mutaatiotestaus testien herkkyyden arviointiin

Mutaatiotestaus tekee lähdekoodiin pieniä tarkoituksellisia muutoksia ja tarkistaa, havaitsevatko testit ne. `cosmic-ray` auttaa löytämään testijoukon heikkoja kohtia: testit voivat mennä läpi, vaikka laskennan tai rajapinnan toiminta olisi muuttunut.

Mutaatiotestaus on testien laadun arvioinnin työkalu, ei korvaaja yksikkö- tai integraatiotesteille. Se voi olla hitaampi, joten sitä voi ajaa rajatusti tai erillisessä CI-vaiheessa.

### Bombadil — satunnaistettu käyttöliittymän tutkiminen

Bombadil voi ajaa käyttöliittymään vaihtelevia toimintoja ja auttaa löytämään odottamattomia tilayhdistelmiä. Se täydentää Playwrightin käsin rajattuja käyttäjäpolkuja.

Satunnaistettu ajo sopii parhaiten täydentäväksi tutkimukseksi. Jos sitä käytetään julkaisun estävänä CI-porttina, siemen, vaiheet ja virheen toistamiseen tarvittavat tiedot on tallennettava. Muuten testi voi epäonnistua syystä, jota on vaikea jäljittää.

### Approval testing — laajojen ja vakaiden tulosteiden vertailuun

Approval-kirjasto voi olla hyödyllinen, jos palvelun tuloste on laaja ja siitä halutaan tarkastella muutoksia kokonaisuutena. Pieniin, vakaisiin API-vastauksiin tavalliset eksplisiittiset odotusarvot ovat yleensä tarkempia: ne kertovat selkeämmin, mikä ominaisuus muuttui.

Laajat hyväksyntätiedostot voivat aiheuttaa paljon kohinaa tai niputtaa useita syitä yhteen epäonnistumiseen. Siksi tätä ei ehdoteta perustyökaluksi.

## Työkalut, joita ei tarvitse ottaa rinnakkain käyttöön

Seuraavat ovat saman tarpeen vaihtoehtoja tai ensisijaisesti tutkivan käytön apuvälineitä:

- **Bruno, Postman, Insomnia ja SoapUI:** API-pyyntöjen käsin tekemiseen ja jaettaviin kokoelmiin. CI-automaation ensisijaiseksi tavaksi riittää yksi valinta, jos käytetään ohjelmointikielellä kirjoitettuja testejä.
- **RESTler ja EvoMaster:** Schemathesisin vaihtoehtoja generatiiviseen API-testaukseen. Aloita yhdestä generointityökalusta, jotta raportit ja virheiden selvitys pysyvät hallittavina.
- **Swagger UI ja Scalar:** OpenAPI-kuvauksen tarkasteluun ja dokumentoituun API:in tutustumiseen. Ne eivät korvaa automaattista testirunneria.
- **curl ja REST Client:** nopeisiin manuaalisiin pyyntöihin ja diagnostiikkaan. Ne ovat hyödyllisiä kehityksessä ja vianrajauksessa, mutta eivät yksin tarjoa ylläpidettävää regressiotestisarjaa.

## Suositeltu testien etenemisjärjestys

1. **Nopeat yksikkötestit (`pytest`):** laskennan säännöt erillään HTTP:stä.
2. **Rajatut palvelu- ja API-testit (`pytest`, tarvittaessa mock):** API:n tai palvelun oman sopimuksen tarkistus ilman testaamattoman riippuvuuden aiheuttamaa epäselvyyttä.
3. **Rajapinnan generointi (Schemathesis):** OpenAPI-kuvauksen täydentäminen syötevariaatioilla; tallenna toistettavat havainnot.
4. **Palveluiden integraatio (`Docker Compose` + testirunner):** API:n ja oikean laskentapalvelun yhteys.
5. **Pieni päästä päähän -joukko (Playwright):** käyttäjän kriittinen polku selaimesta palveluun.
6. **Julkaisun savukoe (Railway-ympäristö):** oikea reititys ja palveluiden käytettävyys julkaisun jälkeen.
7. **Cold start -tarkistus:** käyttämättömyyden jälkeen mittaa erikseen käyttöliittymän lataus ja ensimmäinen laskentapyyntö. Jos kylmää tilaa ei voi hallita luotettavasti joka ajossa, pidä tarkistus omana ajastettuna tai julkaisuun liittyvänä kokeena.
8. **Täydentävät laatutyökalut:** `cosmic-ray` testien herkkyyden arviointiin ja Bombadil satunnaistettuun UI-tutkimukseen.

## Failaa oikeasta syystä

Jokaisella testillä tulisi olla nimetty kohde ja selkeä epäonnistumisen tulkinta:

- Laskentatestin epäonnistuminen kertoo laskennan odotuksesta.
- API-testin epäonnistuminen kertoo julkisen HTTP-sopimuksen tai API-palvelun toiminnasta.
- Mockattu riippuvuustesti kertoo, miten kutsuva palvelu käsittelee määritellyn vastauksen.
- Oikea integraatiotesti kertoo palveluiden yhteydestä ja yhteisestä sopimuksesta.
- Selainajo kertoo käyttäjän näkyvän polun toiminnasta.
- Julkaisun tai cold startin tarkistus kertoo ajonaikaisesta ympäristöstä, käynnistymisestä ja reitityksestä.

Testien otsikoiden, vaiheiden ja raporttien tulisi tehdä nämä rajat näkyviksi. Mockit pidetään erillään oikean verkon integraatioista, satunnaisajojen syötteet tallennetaan ja cold startin ajoitus erotetaan varsinaisesta API-sopimuksen tarkistuksesta. Näin testijoukon koko tai työkalujen määrä ei heikennä virheen paikannettavuutta.

## Tiivistetty valinta

Perusratkaisuksi riittää `pytest` laskenta- ja palvelutesteihin, `tox` Python-versioiden matriisiin, `requests` julkisen API:n HTTP-tarkistuksiin, Selenium WebDriver tuettujen selainten matriisiin sekä Docker Compose oikean monen kontin integraation ajamiseen. Selenium Grid voi jakaa selaimet ja käyttöjärjestelmät eri ajoalustoille. Trivy lisää konttikuvan haavoittuvuus- ja konfiguraatiotarkistuksen julkaisuun. Schemathesis lisää OpenAPI-pohjaista generointia. WireMock, `cosmic-ray` ja Bombadil tuovat kohdennettuja lisäominaisuuksia, kun niiden kattama riski on tärkeä. Muut saman tehtävän työkalut ovat vaihtoehtoja, eivät lisävaatimuksia.
