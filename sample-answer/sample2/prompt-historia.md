# Prompt-historia

Keskustelun käyttäjän viestit alkuperäisessä järjestyksessä.

1. Laaditaan arkkitehtuurianalyysi testausta varten. Tarkastellaan playwright-cli:llä deployattua versiota https://api-production-d3790.up.railway.app/rabbit-ui ja nimetään arkkitehtuurikerrokset.

2. Kirjoitetaan tiedostoon arkkitehtuuri.md

3. Käytettävissä arkkitehtuurin kuvaamista tarkentamaan on myös https://github.com/QE-at-CGI-FI/rabbit, juuressa on toteutus. Ei kaivella testejä tai esimerkkivastausta. Miten tämä nmuuttaa suunnitelmaa?

4. Päivitetään.

5. Onko totta ettei laskentapalvelu ole suoraan internetistä tavoitettavissa?

6. Voisiko tämän testata eikä uskoa README:tä?

7. Tehtävänanto: '/Users/maaretp/Desktop/explore-rabbit-architecture/produce.txt' - piirretään ensimmäinen versio drawio:lla.

8. Miten kuvaan toisi mukaan elinkaarinäkökulman muutokseen, esim. kontti = käyttöjärjestelmä ja sen jatkuva päivittäinen on oleellista. Onko kaikki kerrokset yhtä todennököisiä muuttumaan?

9. Railwaysta tuli aamusta opittua että se on serverless-asetuksilla, joten sovellus menee cold-tilaan jonkin ajan kuluttua. Miten tämä muuttaa riskejä?

10. Lisätään kaavioon.

11. Mitä kaikki työkaluja testien tekemiseen pitäisi tässä arkkitehtuurissa käyttää? Päivitä työkaluehdotukset kuvaan.

12. Oliko kuvassa ehdotettu konttien testaukseen työkalua?

13. Pitäisikö ehdottaa?

14. Testien elinkaarinäkökulmasta hyvä testi on kohdistettu (granular) ja failaa oikeasta syystä. Muuttaako tämä tähän mennessä tekemiämme suosituksia?

15. Lisätään, jos kannattaa lisätä.

16. Kun maailmassa on noin miljoona testaustyökalua, kirjoita erillinen .md tiedosto perusteluina työkaluvalinnoista.

17. Miksi playwright eikä selenium webdriver bidi? Onko selaimen erilaisen toiminnan riski riittävästi huomioitu nykyisissä valinnoissa?

18. Kaikki selaimet kuuluvat tuettuihin selaimiin. Meillä ei ole syytä olettaa että niitä voi rajata.

19. Elinkaarinäkökulmasta on selvää että python 3.12 tarvitsee päivittää jossain kohden. Miten pythonin versioiden päivitys istuu suunnitelmaamme?

20. Mikä testaustyökalu siihen?

21. Mitenkäs tox?

22. Nyt on paljon työkaluja ja testattavaa. Mitenkä tehdään tiukka rajaus ja priorisointi riittävän hyvälle testaukselle?

23. Kirjoita prompt-historia keskustelusta tiedostoon.
