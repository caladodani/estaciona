# api/ — servidor

Servidor HTTP em Python **puro (stdlib)**, sem base de dados. Lê os ficheiros de
zonas para memória e responde a partir de coordenadas. Serve também a web app (`app/`).

Arranque: `python3 api/servidor.py` (porta 8000; pode correr em container atrás de um
reverse proxy).

## Endpoints

- `GET /zona?lat=38.72&lon=-9.14` — diz se o ponto é pago. Exemplo:

      {"pago": true, "categoria": "pago", "tarifa": "Verde",
       "horario": "2ª A 6ª 9-19H", "mensagem": "Pago — tarifa Verde · 2ª A 6ª 9-19H"}

  `categoria` ∈ `pago` | `residentes` | `livre` | `nao_mapeado`. Se o ponto cair
  num concelho que ainda não temos, devolve `nao_mapeado` e regista o pedido.
- `GET /cidades` — lista das cidades cobertas (`{"cidades": [...]}`), deduzida dos
  ficheiros `dados/zonas_*.geojson`.
- Qualquer outro caminho — serve os ficheiros estáticos de `app/`.

## Por dentro

- `localizar.py` — carrega todas as `dados/zonas_*.geojson` e descobre a zona com
  **ray-casting** (ponto-em-polígono em Python puro) + pré-filtro por *bounding box*.
- `pedidos.py` — reverse-geocode offline (ponto → concelho, via
  `dados/concelhos_pt.geojson`) e a fila de pedidos de cidades não cobertas
  (`/estado/pedidos.jsonl`).
- `servidor.py` — o servidor HTTP que junta tudo.
