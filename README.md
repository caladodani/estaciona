# estaciona-pt

> *Diz-te se a rua onde estás tem estacionamento pago.*

A small web app (PWA) that takes your GPS position, finds which parking zone it
falls in and answers **paid**, **residents only** or **free**, on a map. Cities
in Portugal. Python standard library only, no database.

The answer is only as good as the data. Some cities use official municipal
data, many are approximations built from OpenStreetMap. **Always check the
street signs.** The code comments are in Portuguese.

The app is in Portuguese and English: it follows the browser language, has a
PT | EN switch that is remembered on the device, and `?lang=en` or `?lang=pt`
in the link wins over both.

## Cities

- **Official municipal data:** Lisboa, Porto, Cascais, Oeiras (approximated
  around the official parking meters).
- **OpenStreetMap based:** Alcobaça, Almada, Amadora, Aveiro, Batalha, Braga,
  Caldas da Rainha, Coimbra, Figueira da Foz, Guarda, Guimarães, Leiria,
  Loures, Marinha Grande, Nazaré, Odivelas, Porto de Mós, Seixal, Sintra,
  Torres Vedras, Vila Franca de Xira, Vila Nova de Gaia.
- Proença-a-Nova was checked and has no paid parking data (empty file).

Coverage and confidence vary; see the notes in `dados/<CITY>.md`.

## Run

    python3 api/servidor.py      # http://localhost:8000

or with Docker (listens on `127.0.0.1:3002`):

    docker compose up -d --build

Browsers only give GPS access on HTTPS or localhost, so put an HTTPS reverse
proxy in front to use it on a phone.

The server proxies OpenStreetMap tiles and uses Nominatim for address search.
Their usage policies require you to identify your deployment: set
`PUBLIC_URL` and `CONTACT_EMAIL` to real values before running it publicly,
and set the canonical URL in `app/index.html`. The tile cache goes to
`/estado/tiles` (override with `TILES_DIR`).

API: `GET /zona?lat=..&lon=..`, `GET /cidades` (see `api/README.md`).

## Refresh the data

One script per source, for example:

    python3 dados/descarregar_zonas.py      # Lisboa
    python3 dados/descarregar_porto.py
    python3 dados/validar.py porto 41.1496 -8.6109

The Oeiras data needs `descarregar_oeiras.py` followed by
`descarregar_oeiras_patch.py`.

## Data sources and licences

The MIT licence applies to the code only. Each data file keeps the licence of
its source. If you reuse the data, give the attribution below.

| Files in `dados/` | Source | Licence |
|---|---|---|
| `zonas_lisboa.geojson` | [EMEL open data](https://dados.emel.pt), "Áreas reguladas de estacionamento na via pública" | [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/) |
| `zonas_porto.geojson` | [Município do Porto open data](https://opendata.porto.digital), ZEDL and residents' zones | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `zonas_cascais.geojson` | [Cascais open data](https://dadosabertos.cascais.pt), "Zonas de Parqueamento Tarifado" | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `zonas_oeiras.geojson` | [Município de Oeiras open data](https://oeirasinterativa.oeiras.pt/dadosabertos/dataset/mobilidade-parquimetros), "Mobilidade: Parquímetros", plus street geometry from OpenStreetMap | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); OpenStreetMap parts [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| all other `zonas_*.geojson` | [© OpenStreetMap contributors](https://www.openstreetmap.org/copyright), via Overpass | [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |
| `concelhos_pt.geojson` | [E-REDES Open Data](https://e-redes.opendatasoft.com/explore/dataset/municipalities-portugal/), simplified | Public domain |

Street lists, tariffs and opening hours added on top of OpenStreetMap geometry
were compiled by hand from municipal regulations and parking operators' public
pages (cited in the per-city notes). They may be out of date.

Third-party code: [Leaflet](https://leafletjs.com) (BSD 2-Clause, see
`app/vendor/leaflet/LICENSE`).

## Layout

| Folder | What it is |
|---|---|
| `dados/` | Fetch scripts, zone files and per-city notes. |
| `api/` | HTTP server: answers paid/free from coordinates and serves the app. |
| `app/` | The web app. |

## Licence

Code: [MIT](LICENSE).
