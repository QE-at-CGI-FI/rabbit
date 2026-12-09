# Arkkitehtuurianalyysi testausta varten

## Tarkastelun kohde ja lähteet

- Deployattu käyttöliittymä: <https://api-production-d3790.up.railway.app/rabbit-ui>
- Toteutus ja sen README: <https://github.com/QE-at-CGI-FI/rabbit>

Kuvaus yhdistää selainhavainnot, repositorion dokumentaation ja rajatun saavutettavuustarkistuksen. Selainhavainnot paljastavat käyttöliittymän ja julkisen API:n; repositorion README kuvaa sisäisen laskentapalvelun ja Railway-julkaisun.

## Arkkitehtuurikerrokset

### 1. Selain

Selain lataa käyttöliittymän, vastaanottaa käyttäjän syötteen ja näyttää API:n kautta saadun tuloksen. Selain on järjestelmän ulompi suoritusympäristö, ei palvelinpuolen kerros.

### 2. Käyttöliittymä

Rabbit Explorer -näkymä tarjoaa syötekentän, toiminnon laskentapyynnön käynnistämiseen sekä tulosalueen. Repositorion README:n mukaan käyttöliittymä sisältyy API-palveluun.

### 3. Julkinen API-palvelu (`main.py`)

API-palvelu tarjoaa ulkoisen HTTP-rajapinnan ja käyttöliittymän. Käyttöliittymän toiminto kutsuu API:n `/rabbit/{n}`-reittiä. README nimeää API-palvelun ainoaksi julkisesti saavutettavaksi palveluksi.

### 4. Sisäinen laskentapalvelu (`rabbit_service.py`)

Laskentapalvelu ajetaan erillisessä kontissa. README:n mukaan se ei ole suoraan internetistä tavoitettavissa. API-palvelu ottaa siihen yhteyden Railwayn yksityisverkon kautta osoitteeseen `rabbit.railway.internal:8080`.

Ulkopuolisesta Playwright-selaimesta tehty rajattu tarkistus osoitteeseen `http://rabbit.railway.internal:8080` epäonnistui nimenselvitykseen (`ERR_NAME_NOT_RESOLVED`). Tämä tukee sitä, ettei dokumentoitu sisäinen osoite ole ulkopuolelta saavutettavissa. Tarkistus ei sulje pois vaihtoehtoista, erikseen julkaistua osoitetta.

### 5. Laskennan toteutus (`rabbit.py`)

`rabbit.py` sisältää laskennan, jota sisäinen laskentapalvelu käyttää. Näin laskennan toteutus erotetaan HTTP-rajapinnasta ja käyttöliittymästä.

### 6. Kontit ja ajoalusta

README kuvaa kaksi konttia yhdessä Railway-projektissa: `api`-kontin (API ja käyttöliittymä) sekä `rabbit`-kontin (sisäinen laskentapalvelu). Railway tarjoaa niiden ajoalustan ja yksityisen palveluverkon.

## Palveluiden yhteydet

```text
selain
  │
  ├── lataa käyttöliittymän ──► api-kontti: käyttöliittymä
  │                                  │
  └── HTTP-pyyntö /rabbit/{n} ──────► API (main.py)
                                         │
                             Railwayn yksityisverkko
                                         │
                                         ▼
                               rabbit-kontti:
                               laskentapalvelu
                               (rabbit_service.py)
                                         │
                                         ▼
                                     rabbit.py
```

Kaavio kuvaa repositorion dokumentoimaa liikennepolkua. Julkisen isäntänimen yhteisyys ei tarkoita, että API ja laskenta olisivat sama palvelu: laskentapalvelu on erillinen ja dokumentoitu sisäiseksi.

## Testauksen arkkitehtuurirajat

Kerrosjako auttaa nimeämään testattavat vastuurajat ilman oletusta, että jokainen raja olisi oma itsenäinen ohjelmistopakettinsa:

- **Selain ja käyttöliittymä:** käyttäjän toiminnan sekä näkymän yhteys julkiseen API:in.
- **API:** ulkoisen HTTP-rajapinnan ja käyttöliittymän tarjoaminen.
- **Palveluiden välinen yhteys:** API:n kutsu laskentapalveluun yksityisverkossa.
- **Laskentapalvelu ja laskentakoodi:** HTTP-palvelun välitys laskennan toteutukseen.
- **Julkaisuympäristö:** kahden kontin käynnistyminen, julkisen API:n reititys sekä sisäisen palvelun saavutettavuus API-kontista.

Yksikkö-, rajapinta-, integraatio- ja päästä päähän -testien rajat voidaan valita näiden vastuiden mukaan. Tämä dokumentti nimeää kerrokset ja yhteydet; se ei määritä yksittäisiä testitapauksia.

## Rajaukset

- Palveluiden ja konttien jako perustuu repositorion README:hen.
- Käyttöliittymän näkyvät elementit ja sen API-kutsu havaittiin Playwright CLI:llä.
- Sisäisen isäntänimen tarkistus tehtiin ulkopuolisesta selaimesta. Se todentaa nimenselvityksen epäonnistumisen kyseisessä tarkistusympäristössä, ei vaihtoehtoisten julkaisuosoitteiden puuttumista.
- Tämä kuvaus on looginen ja käyttöönoton arkkitehtuurikuva; se ei väitä, että jokainen nimetty kerros olisi erikseen deployattu komponentti.
