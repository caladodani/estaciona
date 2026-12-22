#!/usr/bin/env python3
"""
cidades_osm.py — TABELA DE CONFIG das cidades que correm no engine generico
osm_zonas.py (padrao: parques fee + buffer eixo + pracas + recorte concelho).

So entram aqui as cidades com can_be_generic=True. As cidades com special_logic
(can_be_generic=False) ficam como scripts custom — ver lista CUSTOM_NAO_MIGRAR no
fim deste ficheiro e o cabecalho de design.

Correr uma cidade:
    python3 cidades_osm.py leiria
    python3 cidades_osm.py            # corre TODAS as genericas
    python3 cidades_osm.py leiria --offline   # usa raws ja em disco (sem rede)

Cada entrada e um dict consumido por osm_zonas.correr_cidade(). Chaves:
  slug, bbox (uma bbox [s,w,n,e] OU lista de bboxes), centro [lat,lon] (ref.),
  buffer_m, snap_m, alcance_m, praca_parq_m, operador, tarifa, horario,
  layers (subconjunto de {parques_fee, parquimetros_buffer, pracas}),
  recorte_concelho (bool), e flags opcionais:
    tag_zona=True          -> propaga a zona do parquimetro mais proximo p/ `tipo`
    parquimetros_poi=True  -> emite parquimetros como Point POIs (parking_only)
    tipo="..."             -> texto base do campo `tipo` no buffer de eixo
"""

from osm_zonas import correr_cidade


CIDADES = {

    # -------------------------------------------------------------------
    # alcobaca — referencia canonica. parques + buffer eixo + pracas + concelho.
    # -------------------------------------------------------------------
    "alcobaca": {
        "slug": "alcobaca",
        "bbox": [39.544, -8.986, 39.556, -8.971],
        "centro": [39.551, -8.9785],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Camara Municipal de Alcobaca",
        "tarifa": "0,10 / 0,15 / 0,20 EUR por 15 min (consoante o parquimetro)",
        "horario": "Dias uteis 09:30-19:00; Sab 09:30-13:00; restante gratis",
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": True,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro CM Alcobaca)",
    },

    # -------------------------------------------------------------------
    # braga — TUB. parques + buffer eixo + pracas, SEM recorte concelho (so bbox).
    # Zonas A/B nos parquimetros -> tag_zona propaga a etiqueta p/ `tipo`.
    # -------------------------------------------------------------------
    "braga": {
        "slug": "braga",
        "bbox": [41.53, -8.445, 41.56, -8.41],
        "centro": [41.5454, -8.4265],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "TUB - Transportes Urbanos de Braga, E.M. (Parkeon)",
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tag_zona": True,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro TUB)",
    },

    # -------------------------------------------------------------------
    # leiria — referencia canonica (ZEDL). parques + buffer eixo + pracas, so bbox.
    # -------------------------------------------------------------------
    "leiria": {
        "slug": "leiria",
        "bbox": [39.730, -8.825, 39.755, -8.790],
        "centro": [39.7436, -8.8071],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Camara Municipal de Leiria (gestao direta; paySimplex)",
        "tarifa": None,
        "horario": ("Seg-Sex 08:00-19:00; Sab 08:00-13:00 (Zona B ate 20:00 e Sab "
                    "ate 15:00; Domingos e feriados gratuito)"),
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "ZEDL eixo de rua (estacionamento de duracao limitada, parquimetro)",
    },

    # -------------------------------------------------------------------
    # loures — MULTI-BBOX (nucleo norte + cluster sul) + recorte concelho.
    # tag_zona: convencao OSM Loures Parque (zone=NNN) propagada p/ `tipo`.
    # -------------------------------------------------------------------
    "loures": {
        "slug": "loures",
        "bbox": [
            [38.815, -9.185, 38.845, -9.150],   # nucleo norte: cidade de Loures
            [38.770, -9.120, 38.800, -9.085],   # cluster sul: Sacavem/Moscavide/Portela
        ],
        "centro": [38.8309, -9.1685],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 45.0, "praca_parq_m": 80.0,
        "operador": "Loures Parque, E.M.",
        "tarifa": None,
        "horario": ("Loures Parque (ZEDL): dias uteis, horario diurno; "
                    "Domingos e feriados gratis (confirmar por zona)"),
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": True,
        "tag_zona": True,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro Loures Parque)",
    },

    # -------------------------------------------------------------------
    # nazare — Nazare Qualifica. parques + buffer eixo + pracas, so bbox.
    # -------------------------------------------------------------------
    "nazare": {
        "slug": "nazare",
        "bbox": [39.585, -9.082, 39.608, -9.060],
        "centro": [39.5975, -9.071],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 45.0, "praca_parq_m": 80.0,
        "operador": "Nazare Qualifica, E.M.",
        "tarifa": ("marginal ~1,20 EUR/h (epoca alta) / 0,60 EUR/h (baixa); "
                   "restantes ~0,80 EUR/h (alta) / 0,60 EUR/h (baixa); "
                   "max 3h (Sub-Vila 1h)"),
        "horario": "Todos os dias 08:00-20:00; restante gratis",
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro Nazare Qualifica)",
    },

    # -------------------------------------------------------------------
    # odivelas — parques + buffer eixo (SEM pracas) + recorte concelho.
    # Download lazy das vias: o engine so descarrega/bufferiza vias se houver
    # >=1 parquimetro DENTRO do concelho (hoje 0 -> so parques fee).
    # -------------------------------------------------------------------
    "odivelas": {
        "slug": "odivelas",
        "bbox": [38.760, -9.242, 38.831, -9.149],
        "centro": [38.795, -9.183],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 45.0, "praca_parq_m": None,
        "operador": None,
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee", "parquimetros_buffer"],
        "recorte_concelho": True,
    },

    # -------------------------------------------------------------------
    # proenca-a-nova — parking_only. SEM estacionamento pago esperado (0 features).
    # So parques fee=yes + parquimetros como POIs (parquimetros_poi). recorte concelho.
    # -------------------------------------------------------------------
    "proenca-a-nova": {
        "slug": "proenca-a-nova",
        "bbox": [39.5658, -8.0358, 39.8706, -7.7397],
        "centro": None,
        "buffer_m": None, "snap_m": None, "alcance_m": None, "praca_parq_m": None,
        "operador": None,
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee"],
        "recorte_concelho": True,
        "parquimetros_poi": True,
    },

    # -------------------------------------------------------------------
    # aveiro — MoveAveiro (CM Aveiro). parques + buffer eixo + pracas, so bbox.
    # 32 parquimetros OSM (vending=parking_tickets) sem zona tag -> tag_zona off.
    # Zonas A (1,20 EUR/h) e B (0,60 EUR/h) no regulamento; sem tag OSM -> tarifa
    # textual agregada. Horario: dias uteis 09:00-20:00.
    # -------------------------------------------------------------------
    "aveiro": {
        "slug": "aveiro",
        "bbox": [40.618, -8.678, 40.655, -8.635],
        "centro": [40.62534, -8.66684],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Camara Municipal de Aveiro (MoveAveiro)",
        "tarifa": ("Zona A: 1,20 EUR/h; Zona B: 0,60 EUR/h (max 3,00 EUR apos 5h); "
                   "Parque Rossio: 1,20 EUR/h (24h). Em vigor desde 01-03-2024"),
        "horario": "Dias uteis 09:00-20:00; restante gratuito",
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro CM Aveiro/MoveAveiro)",
    },

    # -------------------------------------------------------------------
    # coimbra — SMTUC (ZOE). parques + buffer eixo + pracas, so bbox.
    # 73 parquimetros OSM (vending=parking_tickets) com zone=1..7 -> tag_zona=True.
    # Tarifa unica para todas as zonas: 0,20 EUR/15 min (0,80 EUR/h), max 4,80 EUR/6h.
    # -------------------------------------------------------------------
    "coimbra": {
        "slug": "coimbra",
        "bbox": [40.188, -8.470, 40.228, -8.415],
        "centro": [40.20781, -8.44849],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "SMTUC - Servicos Municipalizados de Transportes Urbanos de Coimbra",
        "tarifa": ("ZOE: 0,20 EUR/15 min (0,80 EUR/h); maximo 4,80 EUR/6h "
                   "(tarifa unica para todas as zonas)"),
        "horario": ("ZOE standard: dias uteis 08:00-19:00; Sab 10:00-14:00; "
                    "dom/feriados gratuito. "
                    "Excecao Av. Conimbriga / Via Paralela Av. Joao das Regras: "
                    "dias uteis 09:00-19:00; Sab 09:00-15:00"),
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tag_zona": True,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro SMTUC / ZOE Coimbra)",
    },

    # -------------------------------------------------------------------
    # vila_nova_de_gaia — Telpark/Empark. parques + buffer eixo + pracas, so bbox.
    # 62 parquimetros OSM (vending=parking_tickets) sem tag de zona -> tag_zona off.
    # Zonas: Azul/Laranja (0,65 EUR/h, Seg-Sex 09:00-19:00) e Verde (0,75 EUR/h, 24/7).
    # Sem recorte concelho (bbox apertada ao nucleo urbano central).
    # -------------------------------------------------------------------
    "vila_nova_de_gaia": {
        "slug": "vila_nova_de_gaia",
        "bbox": [41.110, -8.640, 41.140, -8.595],
        "centro": [41.1248, -8.613],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Telpark / Empark (Camara Municipal de Vila Nova de Gaia)",
        "tarifa": ("Zona Azul/Laranja: 0,65 EUR/h (max 4h, Seg-Sex 09:00-19:00); "
                   "Zona Verde: 0,75 EUR/h (max 4h, todos os dias)"),
        "horario": "Zona Azul/Laranja: Seg-Sex 09:00-19:00 (fora deste horario gratis); "
                   "Zona Verde: todos os dias (24/7)",
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro Telpark / Gaia)",
    },

    # -------------------------------------------------------------------
    # seixal — parking_only. Sem parquimetros no OSM -> so parques fee=yes.
    # recorte concelho por centroide (descarta Almada/Sesimbra/Barreiro da bbox).
    # -------------------------------------------------------------------
    "seixal": {
        "slug": "seixal",
        "bbox": [38.540, -9.180, 38.657, -9.047],
        "centro": [38.6402, -9.1006],
        "buffer_m": None, "snap_m": None, "alcance_m": None, "praca_parq_m": None,
        "operador": None,
        "tarifa": None,
        "horario": "Todos os dias (parque tarifado de estacao/terminal); ver operador",
        "layers": ["parques_fee"],
        "recorte_concelho": True,
    },

    # -------------------------------------------------------------------
    # batalha — CM Batalha. parques fee=yes + buffer eixo + pracas, so bbox.
    # 5 parquimetros OSM (vending=parking_tickets) sem tag de zona, no
    # nucleo historico junto ao Mosteiro da Batalha (UNESCO). 2 parques
    # amenity=parking fee=yes (Largo Papa Paulo VI + bolsa street_side).
    # Sem recorte concelho (bbox apertada ao nucleo urbano com parquimetros).
    # Sem zone tag nos parquimetros OSM -> tag_zona off.
    # Centro real dos elementos: lat=39.6579, lon=-8.8244.
    # -------------------------------------------------------------------
    "batalha": {
        "slug": "batalha",
        "bbox": [39.650, -8.831, 39.663, -8.818],
        "centro": [39.6579, -8.8244],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Camara Municipal da Batalha",
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro CM Batalha)",
    },

    # -------------------------------------------------------------------
    # figueira_da_foz — Figueira Parques, E.M. / Dornier Portugal (Telpark).
    # 5 parques fee=yes no OSM (zona balnear/promenade: Av. 25 de Abril,
    # Av. de Espanha, area campismo). 0 parquimetros OSM (zonas tarifadas
    # urbanas existem — Azul/Amarela/Laranja/Vermelha, Dornier concessao —
    # mas nao mapeadas no OSM). So parques_fee.
    # bbox alargada para cobrir nucleo urbano (lat 40.168) e faixa balnear
    # (lat 40.148 ~2 km a sul). Sem recorte concelho (recorte_concelho=False).
    # Parques balneiros: cobranca sazonal 15-jun a 15-set; parques urbanos:
    # dias uteis e Sab manha (horario Dornier).
    # -------------------------------------------------------------------
    "figueira_da_foz": {
        "slug": "figueira_da_foz",
        "bbox": [40.143, -8.882, 40.182, -8.842],
        "centro": [40.16825, -8.86322],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Figueira Parques, E.M. / Dornier Portugal, SA (Telpark)",
        "tarifa": ("Zona balnear (Av. 25 de Abril / Av. de Espanha): sazonalidade "
                   "15 jun-15 set. Zonas urbanas Azul/Amarela/Laranja: 0,50 EUR/h; "
                   "Zona Vermelha: 1,20 EUR/h (0,30 EUR/15 min). Max 4h/8h/10h "
                   "consoante zona."),
        "horario": "Dias uteis 08:00-18:00; Sab 08:00-12:00; Dom/feriados gratuito",
        "layers": ["parques_fee"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (parque/bolsa; Figueira Parques / CM Figueira da Foz)",
    },

    # -------------------------------------------------------------------
    # caldas_da_rainha — parques fee=yes. 7 parques/bolsas OSM no nucleo
    # urbano (surface, multi-storey, underground). 0 parquimetros OSM
    # (concurso para 350 parcometros em 13 zonas aprovado em Jan-2019 —
    # concessao privada 8 anos — mas elementos nao mapeados no OSM).
    # So parques_fee; sem recorte concelho (bbox apertada ao centro).
    # bbox: [s=39.395, w=-9.150, n=39.425, e=-9.115] cobre os 7 parques
    # (centroides lat 39.402-39.414, lon -9.139 a -9.128).
    # Operadores variam por parque (Bombeiros, Montepio, privados/CM).
    # Tarifa mensal: 50 EUR/24h (parques CM); horario nao uniformizado.
    # -------------------------------------------------------------------
    "caldas_da_rainha": {
        "slug": "caldas_da_rainha",
        "bbox": [39.395, -9.150, 39.425, -9.115],
        "centro": [39.41157, -9.13822],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": None,
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (parque/bolsa; Caldas da Rainha)",
    },

    # -------------------------------------------------------------------
    # vila_franca_de_xira — Regulamento Municipal de Mobilidade e
    # Estacionamento aprovado em Camara (mai-2026) e em consulta publica
    # ate 16-Jul-2026. 4 zonas planeadas (Vermelha/Amarela/Verde/Azul):
    # 882 lugares tarifados em VFX, 3193 em Alverca, 1882 em Povoa de
    # Santa Iria. OSM: 0 elementos fee=yes / vending=parking_tickets /
    # parking_meter no municipio (jun-2026). Estacionamento GRATUITO em
    # jun-2026 ("aproveitar enquanto e gratis", O Mirante 11-jun-2026).
    # Config preparada p/ quando os parquimetros forem instalados.
    # Operador nao definido (concurso publico nao lancado).
    # Sem recorte concelho (bbox apertada ao nucleo urbano de VFX).
    # -------------------------------------------------------------------
    "vila_franca_de_xira": {
        "slug": "vila_franca_de_xira",
        # Multi-bbox: sede do concelho (vila de VFX, onde vigora a zona azul
        # municipal) + Povoa de Santa Iria (nucleo sul, freguesia grande). Cobre
        # ambos para o retry futuro apanhar o pago onde estiver mapeado no OSM.
        "bbox": [
            [38.943, -8.998, 38.966, -8.975],   # vila de Vila Franca de Xira
            [38.836, -9.085, 38.868, -9.048],   # Povoa de Santa Iria
        ],
        "centro": [38.9547, -8.9903],

        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": None,
        "tarifa": None,
        "horario": None,
        "layers": ["parques_fee", "parquimetros_buffer", "pracas"],
        "recorte_concelho": False,
        "tipo": "estacionamento tarifado (eixo de rua, parquimetro CM Vila Franca de Xira)",
    },

    # -------------------------------------------------------------------
    # porto_de_mos — CM Porto de Mos. ZEDL: 4 vias do centro listadas no
    # ANEXO I do Regulamento n.o 332/2015 (DRE 2.a serie N.o 112, 11-jun-
    # 2015): Av. Santo Antonio, Av. Igreja, Av. Dr. Francisco Sa Carneiro,
    # Rua Eng.o Adelino Amaro da Costa. Parquimetros reativados em
    # 01-02-2013 (noticia municipio-portodemos.pt) mas 0 nos mapeados no
    # OSM em jun-2026. Tarifa: Tabela Geral de Taxas CM Porto de Mos (sem
    # valor estruturado publico disponivel). Horario: Anexo II do regula-
    # mento (nao publicado online).
    # NOTA: o wrapper descarregar_porto_de_mos.py usa metodo CURADO
    # (buffer direto sobre eixo das 4 vias do ANEXO I, sem parquimetros
    # OSM). Quando os parquimetros forem adicionados ao OSM, substituir
    # pelo engine generico: correr_cidade(CIDADES["porto_de_mos"]).
    # Sem recorte concelho (bbox apertada ao nucleo ZEDL).
    # -------------------------------------------------------------------
    "porto_de_mos": {
        "slug": "porto_de_mos",
        "bbox": [39.595, -8.824, 39.605, -8.813],
        "centro": [39.5995, -8.8190],
        "buffer_m": 13.0, "snap_m": 28.0, "alcance_m": 60.0, "praca_parq_m": 80.0,
        "operador": "Camara Municipal de Porto de Mos",
        "tarifa": None,
        "horario": None,
        "layers": ["parquimetros_buffer"],
        "recorte_concelho": False,
        "tipo": "ZEDL eixo de rua (estacionamento de duracao limitada, parquimetro CM Porto de Mos)",
    },
}


# Cidades com special_logic (can_be_generic=False) que NAO migram para o engine
# generico. Ver cabecalho de design / notas de cada script. Mantem-se como
# scripts custom descarregar_<slug>.py.
CUSTOM_NAO_MIGRAR = [
    "almada",          # lista curada WeMob + 2 caixas CORE + tarifario por cor de zona
    "amadora",         # lista curada ZEDL + caixa CORE + tarifario por cor
    "guarda",          # 0 parquimetros OSM: lista curada + clip CORE + buffer manual
    "guimaraes",       # tarifario por cor de zona ZEDL (mapa zona->tarifa)
    "marinha_grande",  # 0 parquimetros: lista curada + 2 bbox + runs + buffer custom
    "sintra",          # lista curada EMES + caixa CORE + tarifario multi-zona + sazonal
    "torres_vedras",   # ancora curada centro civico + caixa CORE + zonas A..J
]


def correr(slug, descarregar=True):
    if slug not in CIDADES:
        raise SystemExit(
            f"'{slug}' nao esta na tabela generica. Genericas: "
            f"{', '.join(sorted(CIDADES))}. Custom (nao migrar): "
            f"{', '.join(CUSTOM_NAO_MIGRAR)}")
    return correr_cidade(CIDADES[slug], descarregar=descarregar)


if __name__ == "__main__":
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    offline = "--offline" in sys.argv
    if args:
        correr(args[0], descarregar=not offline)
    else:
        for s in CIDADES:
            try:
                correr(s, descarregar=not offline)
            except Exception as e:  # noqa: BLE001
                print(f"!! {s} falhou: {e}")
