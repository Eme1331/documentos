"""Gera um modelo 3D de um forno de indução com 2 cadinhos de 700 kg (COLLADA .dae).

Uso:  python3 gerar_forno_inducao.py  -> cria nesta pasta:
        forno_inducao_2x700kg.dae          (fornos elevados, com mezanino)
        forno_inducao_2x700kg_tablado.dae  (fornos baixos, tablado a meia altura do cadinho)

Unidades em metros, eixo Z para cima, sem dependências externas.

Conteúdo:
  * Forno_A e Forno_B: carcaças basculantes (cadinho refratário, bobina de cobre,
    culatras magnéticas, bica, tampa). A origem de cada grupo fica no eixo de
    basculamento (munhão), então girar o grupo em Y simula o vazamento.
    O Forno_A está fechado; o Forno_B está basculado vazando metal na panela.
  * Instalacao: plataforma com guarda-corpo e escada, painéis de potência
    (retificador, inversor, bancos de capacitores), cabos refrigerados a água,
    cilindros e unidade hidráulica, resfriador de água, mesa de comando,
    panela de vazamento sobre carro com trilhos.

Dimensionamento (ferro fundido, ~7,0 t/m3): 700 kg ~ 0,10 m3.
Cadinho útil: diâmetro 0,50 m x profundidade 1,00 m ~ 0,19 m3 (com borda livre).
"""
import math
import os

# ------------------------------------------------------------------ vetores
def soma(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norma(a):
    m = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / m, a[1] / m, a[2] / m)


def base_ortonormal(d, lado=None):
    """Retorna (u, w, d) ortonormal e destro; u segue 'lado' se dado."""
    d = norma(d)
    ref = lado if lado else ((0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
    u = sub(ref, mul(d, dot(ref, d)))
    if dot(u, u) < 1e-9:
        u = cross(d, (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0))
    u = norma(u)
    return u, cross(d, u), d


# ------------------------------------------------------------------ materiais
# nome: (difusa, emissao, brilho especular 0..1)
MATERIAIS = {
    "azul":           ((0.10, 0.28, 0.55), None, 0.25),
    "cinza_escuro":   ((0.18, 0.19, 0.21), None, 0.20),
    "cobre":          ((0.80, 0.45, 0.25), None, 0.70),
    "refratario":     ((0.80, 0.76, 0.68), None, 0.05),
    "metal_fundido":  ((1.00, 0.55, 0.10), (1.00, 0.50, 0.08), 0.10),
    "concreto":       ((0.62, 0.62, 0.60), None, 0.05),
    "amarelo":        ((0.95, 0.75, 0.08), None, 0.25),
    "grade":          ((0.55, 0.57, 0.60), None, 0.30),
    "painel":         ((0.86, 0.87, 0.85), None, 0.20),
    "preto":          ((0.06, 0.06, 0.06), None, 0.20),
    "vermelho":       ((0.80, 0.08, 0.06), None, 0.30),
    "verde_luz":      ((0.10, 0.75, 0.25), (0.05, 0.40, 0.12), 0.30),
    "amarelo_luz":    ((1.00, 0.80, 0.10), (0.50, 0.40, 0.05), 0.30),
    "tela":           ((0.05, 0.15, 0.25), (0.05, 0.25, 0.45), 0.60),
    "aco":            ((0.75, 0.76, 0.78), None, 0.70),
}


# ------------------------------------------------------------------ cena
_ids = set()


def id_unico(nome):
    base, n = nome, 2
    while nome in _ids:
        nome = f"{base}_{n}"
        n += 1
    _ids.add(nome)
    return nome


class Grupo:
    def __init__(self, nome, matriz=None):
        self.nome = id_unico(nome)
        self.matriz = matriz      # 4x4 (lista de linhas) ou None
        self.pecas = []
        self.filhos = []

    def grupo(self, nome, matriz=None):
        g = Grupo(nome, matriz)
        self.filhos.append(g)
        return g


class Malha:
    def __init__(self):
        self.v, self.n, self.f = [], [], []

    def vert(self, p):
        self.v.append(p)
        return len(self.v) - 1

    def norm(self, n):
        self.n.append(norma(n))
        return len(self.n) - 1

    def face(self, cantos):            # [(vi, ni), ...]
        self.f.append(cantos)

    def face_plana(self, vis, centro=None):
        nx = ny = nz = 0.0
        for i in range(len(vis)):
            a, b = self.v[vis[i]], self.v[vis[(i + 1) % len(vis)]]
            nx += (a[1] - b[1]) * (a[2] + b[2])
            ny += (a[2] - b[2]) * (a[0] + b[0])
            nz += (a[0] - b[0]) * (a[1] + b[1])
        n = (nx, ny, nz)
        if centro is not None:   # garante normal para fora (sólidos convexos)
            c = mul(tuple(map(sum, zip(*[self.v[i] for i in vis]))), 1 / len(vis))
            if dot(n, sub(c, centro)) < 0:
                vis, n = list(reversed(vis)), mul(n, -1)
        ni = self.norm(n)
        self.face([(vi, ni) for vi in vis])


def _add(g, nome, mat, m):
    g.pecas.append((id_unico(nome), mat, m))


# ------------------------------------------------------------------ primitivas
def _prisma(g, nome, mat, cantos):
    """8 cantos: índice = 4*a + 2*b + c (a,b,c em {0,1})."""
    m = Malha()
    for p in cantos:
        m.vert(p)
    centro = mul(tuple(map(sum, zip(*cantos))), 1 / 8)
    for face in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        m.face_plana(list(face), centro)
    _add(g, nome, mat, m)


def caixa(g, nome, mat, c, s):
    """Caixa alinhada aos eixos: centro c, tamanho s."""
    _prisma(g, nome, mat, [(c[0] + a * s[0] / 2, c[1] + b * s[1] / 2, c[2] + e * s[2] / 2)
                           for a in (-1, 1) for b in (-1, 1) for e in (-1, 1)])


def caixa_lim(g, nome, mat, x0, x1, y0, y1, z0, z1):
    caixa(g, nome, mat, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))


def viga(g, nome, mat, p0, p1, larg, alt, lado=None):
    """Barra retangular de p0 a p1; 'larg' na direção 'lado', 'alt' na perpendicular."""
    u, w, _ = base_ortonormal(sub(p1, p0), lado)
    cantos = []
    for p in (p0, p1):
        for a in (-1, 1):
            for e in (-1, 1):
                cantos.append(soma(p, soma(mul(u, a * larg / 2), mul(w, e * alt / 2))))
    _prisma(g, nome, mat, cantos)


def tronco(g, nome, mat, p0, p1, r0, r1=None, seg=32):
    """Cilindro (ou tronco de cone) maciço de p0 a p1."""
    r1 = r0 if r1 is None else r1
    u, w, d = base_ortonormal(sub(p1, p0))
    comp = math.sqrt(dot(sub(p1, p0), sub(p1, p0)))
    m = Malha()
    for p, r in ((p0, r0), (p1, r1)):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            m.vert(soma(p, soma(mul(u, r * math.cos(a)), mul(w, r * math.sin(a)))))
    ns = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        radial = soma(mul(u, math.cos(a)), mul(w, math.sin(a)))
        ns.append(m.norm(soma(radial, mul(d, (r0 - r1) / comp))))
    for i in range(seg):
        j = (i + 1) % seg
        m.face([(i, ns[i]), (j, ns[j]), (seg + j, ns[j]), (seg + i, ns[i])])
    m.face_plana(list(range(seg - 1, -1, -1)))
    m.face_plana(list(range(seg, 2 * seg)))
    _add(g, nome, mat, m)


def tubo(g, nome, mat, p0, p1, ri, ro, seg=40, fundo=False):
    """Cilindro oco (parede de espessura ro - ri)."""
    u, w, d = base_ortonormal(sub(p1, p0))
    m = Malha()
    idx = {}
    for k, (p, r) in enumerate(((p0, ro), (p1, ro), (p0, ri), (p1, ri))):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            idx[k, i] = m.vert(soma(p, soma(mul(u, r * math.cos(a)), mul(w, r * math.sin(a)))))
    nr = [m.norm(soma(mul(u, math.cos(2 * math.pi * i / seg)), mul(w, math.sin(2 * math.pi * i / seg))))
          for i in range(seg)]
    ni = [m.norm(mul(m.n[k], -1)) for k in nr]
    nt, nb = m.norm(d), m.norm(mul(d, -1))
    for i in range(seg):
        j = (i + 1) % seg
        m.face([(idx[0, i], nr[i]), (idx[0, j], nr[j]), (idx[1, j], nr[j]), (idx[1, i], nr[i])])
        m.face([(idx[2, j], ni[j]), (idx[2, i], ni[i]), (idx[3, i], ni[i]), (idx[3, j], ni[j])])
        m.face([(idx[1, i], nt), (idx[1, j], nt), (idx[3, j], nt), (idx[3, i], nt)])
        m.face([(idx[2, i], nb), (idx[2, j], nb), (idx[0, j], nb), (idx[0, i], nb)])
    _add(g, nome, mat, m)
    if fundo:
        tronco(g, nome + "_Fundo", mat, p0, soma(p0, mul(d, ro - ri)), ri, seg=seg)


def varredura(g, nome, mat, pts, r, seg=12):
    """Tubo de raio r ao longo de uma polilinha (cabos, mangueiras, bobina)."""
    n = len(pts)
    tang = []
    for i in range(n):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, n - 1)]
        tang.append(norma(sub(b, a)))
    u, _, _ = base_ortonormal(tang[0])
    m = Malha()
    nidx = []
    for i, (p, t) in enumerate(zip(pts, tang)):
        u = norma(sub(u, mul(t, dot(u, t))))
        w = cross(t, u)
        linha = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            radial = soma(mul(u, math.cos(a)), mul(w, math.sin(a)))
            m.vert(soma(p, mul(radial, r)))
            linha.append(m.norm(radial))
        nidx.append(linha)
    for i in range(n - 1):
        for k in range(seg):
            k1 = (k + 1) % seg
            a, b, c, e = i * seg + k, i * seg + k1, (i + 1) * seg + k1, (i + 1) * seg + k
            m.face([(a, nidx[i][k]), (b, nidx[i][k1]), (c, nidx[i + 1][k1]), (e, nidx[i + 1][k])])
    m.face_plana(list(range(seg - 1, -1, -1)))
    m.face_plana(list(range((n - 1) * seg, n * seg)))
    _add(g, nome, mat, m)


def bezier(p0, p1, p2, p3, n=32):
    out = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        out.append(soma(soma(mul(p0, a), mul(p1, b)), soma(mul(p2, c), mul(p3, d))))
    return out


def polilinha_suave(pts, raio=0.15, n=4):
    """Arredonda os cantos de uma polilinha (para tubulações)."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        da, dc = norma(sub(a, b)), norma(sub(c, b))
        pa, pc = soma(b, mul(da, raio)), soma(b, mul(dc, raio))
        for k in range(n + 1):
            t = k / n
            out.append(soma(soma(mul(pa, (1 - t) ** 2), mul(b, 2 * t * (1 - t))), mul(pc, t * t)))
    out.append(pts[-1])
    return out


# ------------------------------------------------------------------ transformações
def matriz_basculamento(pivo, graus):
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    return [[c, 0, s, pivo[0]], [0, 1, 0, pivo[1]], [-s, 0, c, pivo[2]], [0, 0, 0, 1]]


def aplicar(M, p):
    return tuple(M[i][0] * p[0] + M[i][1] * p[1] + M[i][2] * p[2] + M[i][3] for i in range(3))


# ------------------------------------------------------------------ forno (local)
# Origem = eixo de basculamento (borda da bica). Cadinho centrado em C.
CX = -0.75
R_INT, R_REV, R_BOB, R_TUBO_BOB = 0.25, 0.40, 0.43, 0.028
Z_TOPO_PLACA, Z_FUNDO = -0.05, -1.25
PONTO_CILINDRO = (-1.25, 0.45, -1.55)      # olhal do cilindro hidráulico (±y)
TERMINAIS = [(-1.55, 0.0, -0.25), (-1.55, 0.0, -1.00)]
BOCA_BICA = (0.12, 0.0, -0.02)


def forno(raiz, nome, matriz, tampa_aberta=False, metal_visivel=False):
    g = raiz.grupo(nome, matriz)
    C = (CX, 0.0)

    P = lambda x, y, z: (x, y, z)  # noqa: E731  (ponto no sistema local do forno)

    # Estrutura de aço
    caixa(g, "Placa_Fundo", "azul", P(CX, 0, -1.30), (1.30, 1.30, 0.10))
    for s in (-1, 1):
        caixa(g, "Viga_Base", "cinza_escuro", P(CX, s * 0.45, -1.40), (1.30, 0.12, 0.10))
        caixa(g, "Olhal_Cilindro", "cinza_escuro", P(-1.25, s * 0.45, -1.50), (0.12, 0.12, 0.10))
    caixa_lim(g, "Placa_Topo_Tras", "azul", -1.40, -1.15, -0.65, 0.65, -0.13, Z_TOPO_PLACA)
    caixa_lim(g, "Placa_Topo_Frente", "azul", -0.35, -0.10, -0.65, 0.65, -0.13, Z_TOPO_PLACA)
    caixa_lim(g, "Placa_Topo_Esq", "azul", -1.15, -0.35, -0.65, -0.40, -0.13, Z_TOPO_PLACA)
    caixa_lim(g, "Placa_Topo_Dir", "azul", -1.15, -0.35, 0.40, 0.65, -0.13, Z_TOPO_PLACA)

    # Culatras magnéticas (pacotes de chapas) em volta da bobina
    for k in range(6):
        a = math.radians(30 + 60 * k)
        radial = (math.cos(a), math.sin(a), 0)
        base = (CX + 0.52 * radial[0], 0.52 * radial[1])
        viga(g, "Culatra", "cinza_escuro", P(base[0], base[1], Z_FUNDO), P(base[0], base[1], -0.13),
             0.10, 0.16, radial)

    # Revestimento refratário (cadinho) e anel superior
    tubo(g, "Cadinho_Refratario", "refratario", P(CX, 0, Z_FUNDO), P(CX, 0, -0.13), R_INT, R_REV)
    tronco(g, "Fundo_Refratario", "refratario", P(CX, 0, Z_FUNDO), P(CX, 0, -1.05), R_INT, seg=40)
    tubo(g, "Anel_Topo_Refratario", "refratario", P(CX, 0, -0.13), P(CX, 0, -0.03), R_INT, 0.57)

    # Bobina de indução (tubo de cobre refrigerado), saídas para trás
    espiras, ppe = 9, 24
    z0, z1 = -1.00, -0.25
    pts = [P(-1.50, 0, z0), P(-1.30, 0, z0)]
    total = espiras * ppe
    for i in range(total + 1):
        a = math.pi + 2 * math.pi * i / ppe
        pts.append(P(CX + R_BOB * math.cos(a), R_BOB * math.sin(a), z0 + (z1 - z0) * i / total))
    pts += [P(-1.30, 0, z1), P(-1.50, 0, z1)]
    varredura(g, "Bobina_Cobre", "cobre", pts, R_TUBO_BOB, seg=10)
    for t in TERMINAIS:
        caixa(g, "Terminal_Bobina", "cobre", t, (0.10, 0.14, 0.12))

    # Bica de vazamento
    caixa_lim(g, "Bica_Refratario", "refratario", -0.55, 0.12, -0.09, 0.09, -0.07, -0.02)
    for s in (-1, 1):
        caixa_lim(g, "Bica_Lateral", "azul", -0.22, 0.12, min(s * 0.09, s * 0.14), max(s * 0.09, s * 0.14),
                  -0.13, 0.06)
    caixa_lim(g, "Bica_Suporte", "azul", -0.10, 0.12, -0.14, 0.14, -0.13, -0.07)

    # Munhões (eixo de basculamento)
    for s in (-1, 1):
        caixa_lim(g, "Suporte_Munhao", "azul", -0.15, 0.05, min(s * 0.64, s * 0.70), max(s * 0.64, s * 0.70),
                  -0.23, 0.03)
        tronco(g, "Munhao", "aco", P(0, s * 0.64, 0), P(0, s * 0.88, 0), 0.06, seg=24)

    # Tampa articulada
    H = (-1.30, 0.58)
    tronco(g, "Coluna_Tampa", "azul", P(H[0], H[1], -0.05), P(H[0], H[1], 0.25), 0.05, seg=20)
    braco = (C[0] - H[0], C[1] - H[1])
    if tampa_aberta:
        L = math.hypot(*braco)
        dirr = norma((-0.55, 0.17, 0))
        Lc = (H[0] + L * dirr[0], H[1] + L * dirr[1])
    else:
        Lc = C
    tronco(g, "Tampa_Refratario", "refratario", P(Lc[0], Lc[1], -0.03), P(Lc[0], Lc[1], 0.03), 0.50, seg=40)
    tronco(g, "Tampa_Aco", "azul", P(Lc[0], Lc[1], 0.03), P(Lc[0], Lc[1], 0.10), 0.55, seg=40)
    viga(g, "Braco_Tampa", "azul", P(H[0], H[1], 0.20), P(Lc[0], Lc[1], 0.14), 0.06, 0.08, (0, 0, 1))
    tronco(g, "Pega_Tampa", "preto", P(Lc[0], Lc[1], 0.10), P(Lc[0], Lc[1], 0.18), 0.04, seg=16)

    if metal_visivel:
        tronco(g, "Metal_Fundido", "metal_fundido", P(CX, 0, -0.42), P(CX, 0, -0.40), R_INT - 0.002, seg=40)
    return g


# ------------------------------------------------------------------ instalação
def corrimao(g, nome, a, b, z_piso, altura=1.10, passo=1.5):
    n = max(1, math.ceil(math.dist(a, b) / passo))
    for i in range(n + 1):
        t = i / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        tronco(g, nome + "_Poste", "amarelo", (x, y, z_piso), (x, y, z_piso + altura), 0.024, seg=10)
    for h, r in ((altura, 0.024), (altura / 2, 0.018)):
        tronco(g, nome + "_Barra", "amarelo", (a[0], a[1], z_piso + h), (b[0], b[1], z_piso + h), r, seg=10)
    viga(g, nome + "_Rodape", "amarelo", (a[0], a[1], z_piso + 0.05), (b[0], b[1], z_piso + 0.05),
         0.10, 0.015, (0, 0, 1))


# Variantes da instalação:
#   mezanino: fornos elevados (eixo a 2,30 m), plataforma a 2,25 m no nível do topo do forno.
#   tablado:  fornos baixos (eixo a 1,60 m), tablado a 0,95 m = metade da altura do cadinho;
#             os cilindros de basculamento ficam num fosso no piso.
VARIANTES = {
    "mezanino": dict(arquivo="forno_inducao_2x700kg.dae", z_pivo=2.30, z_deck=2.25, x_deck=-1.00,
                     z_pino=0.12, fosso=False, degraus=12, z_coletor=1.70, z_panela=1.37),
    "tablado":  dict(arquivo="forno_inducao_2x700kg_tablado.dae", z_pivo=1.60, z_deck=0.95, x_deck=-1.35,
                     z_pino=-0.58, fosso=True, degraus=5, z_coletor=0.62, z_panela=1.07),
}


def montar(variante="mezanino"):
    cfg = VARIANTES[variante]
    _ids.clear()
    raiz = Grupo("Forno_Inducao_2x700kg")
    ANG_B = 25.0
    ZP = cfg["z_pivo"]
    PIVO_A, PIVO_B = (0.75, -1.40, ZP), (0.75, 1.40, ZP)
    MA, MB = matriz_basculamento(PIVO_A, 0.0), matriz_basculamento(PIVO_B, ANG_B)
    forno(raiz, "Forno_A_700kg", MA, tampa_aberta=False)
    forno(raiz, "Forno_B_700kg", MB, tampa_aberta=True, metal_visivel=True)

    g = raiz.grupo("Instalacao")
    Z_DECK, XD = cfg["z_deck"], cfg["x_deck"]

    # Piso
    if not cfg["fosso"]:
        caixa_lim(g, "Piso_Concreto", "concreto", -6.0, 4.0, -6.5, 6.5, -0.10, 0.0)
    else:
        # Piso com dois fossos (um por forno) para os cilindros hidráulicos
        fx0, fx1, zf = -1.55, 0.0, cfg["z_pino"] - 0.12
        fossos = [(-2.15, -0.65), (0.65, 2.15)]
        caixa_lim(g, "Piso_Concreto", "concreto", -6.0, fx0, -6.5, 6.5, -0.10, 0.0)
        caixa_lim(g, "Piso_Concreto", "concreto", fx1, 4.0, -6.5, 6.5, -0.10, 0.0)
        for y0, y1 in ((-6.5, -2.15), (-0.65, 0.65), (2.15, 6.5)):
            caixa_lim(g, "Piso_Concreto", "concreto", fx0, fx1, y0, y1, -0.10, 0.0)
        for y0, y1 in fossos:
            caixa_lim(g, "Fosso_Fundo", "concreto", fx0, fx1, y0, y1, zf - 0.10, zf)
            caixa_lim(g, "Fosso_Parede", "concreto", fx0, fx0 + 0.10, y0, y1, zf, 0.0)
            caixa_lim(g, "Fosso_Parede", "concreto", fx1 - 0.10, fx1, y0, y1, zf, 0.0)
            caixa_lim(g, "Fosso_Parede", "concreto", fx0 + 0.10, fx1 - 0.10, y0, y0 + 0.10, zf, 0.0)
            caixa_lim(g, "Fosso_Parede", "concreto", fx0 + 0.10, fx1 - 0.10, y1 - 0.10, y1, zf, 0.0)
            for a0, a1, b0, b1 in ((fx0 - 0.08, fx1 + 0.08, y0 - 0.08, y0), (fx0 - 0.08, fx1 + 0.08, y1, y1 + 0.08),
                                   (fx1, fx1 + 0.08, y0, y1)):
                caixa_lim(g, "Faixa_Fosso", "amarelo", a0, a1, b0, b1, 0.0, 0.005)
    for x0, x1, y0, y1 in ((0.55, 3.6, -2.7, -2.62), (0.55, 3.6, 2.62, 2.7),
                           (3.52, 3.6, -2.7, 2.7), (0.55, 0.63, -2.7, 2.7)):
        caixa_lim(g, "Faixa_Seguranca", "amarelo", x0, x1, y0, y1, 0.0, 0.005)

    # Pedestais e mancais de basculamento
    for nomef, (px, py, pz) in (("A", PIVO_A), ("B", PIVO_B)):
        for s in (-1, 1):
            y = py + s * 0.80
            caixa_lim(g, f"Base_Pedestal_{nomef}", "cinza_escuro", px - 0.18, px + 0.18, y - 0.18, y + 0.18, 0, 0.03)
            caixa_lim(g, f"Pedestal_{nomef}", "azul", px - 0.08, px + 0.08, y - 0.08, y + 0.08, 0.03, pz - 0.10)
            caixa(g, f"Mancal_{nomef}", "cinza_escuro", (px, y, pz), (0.24, 0.14, 0.24))

    # Cilindros hidráulicos de basculamento (2 por forno)
    for nomef, M, py in (("A", MA, PIVO_A[1]), ("B", MB, PIVO_B[1])):
        for s in (-1, 1):
            F = (-1.30, py + s * 0.45, cfg["z_pino"])
            caixa(g, f"Base_Cilindro_{nomef}", "cinza_escuro", (F[0], F[1], F[2] - 0.06), (0.22, 0.16, 0.12))
            alvo = aplicar(M, (PONTO_CILINDRO[0], s * PONTO_CILINDRO[1], PONTO_CILINDRO[2]))
            d = norma(sub(alvo, F))
            meio = soma(F, mul(d, 0.70))
            tronco(g, f"Camisa_Cilindro_{nomef}", "vermelho", F, meio, 0.075, seg=20)
            tronco(g, f"Haste_Cilindro_{nomef}", "aco", meio, alvo, 0.035, seg=16)

    # Plataforma de operação (com aberturas para os fornos)
    zp0 = Z_DECK - 0.05
    regioes = [(-3.0, XD, -3.2, 3.2), (XD, 0.35, -0.6, 0.6),
               (XD, 0.35, -3.2, -2.2), (XD, 0.35, 2.2, 3.2)]
    for x0, x1, y0, y1 in regioes:
        caixa_lim(g, "Piso_Grade", "grade", x0, x1, y0, y1, zp0, Z_DECK)
        for (a, b) in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
            viga(g, "Viga_Plataforma", "azul", (a[0], a[1], zp0 - 0.075), (b[0], b[1], zp0 - 0.075),
                 0.15, 0.08, (0, 0, 1))
    for x in (-3.0, XD, 0.35):
        for y in (-3.2, -2.2, -0.6, 0.6, 2.2, 3.2):
            caixa_lim(g, "Coluna_Plataforma", "azul", x - 0.06, x + 0.06, y - 0.06, y + 0.06, 0.0, zp0 - 0.15)

    corrimao(g, "Guarda_Corpo_Fundo", (-3.0, -3.2), (-3.0, 3.2), Z_DECK)
    corrimao(g, "Guarda_Corpo_Lateral_B", (-3.0, 3.2), (0.35, 3.2), Z_DECK)
    corrimao(g, "Guarda_Corpo_Lateral_A", (-2.0, -3.2), (0.35, -3.2), Z_DECK)
    corrimao(g, "Guarda_Corpo_Frente_A", (0.35, -3.2), (0.35, -2.2), Z_DECK)
    corrimao(g, "Guarda_Corpo_Frente_Centro", (0.35, -0.6), (0.35, 0.6), Z_DECK)
    corrimao(g, "Guarda_Corpo_Frente_B", (0.35, 2.2), (0.35, 3.2), Z_DECK)

    # Escada de acesso (espelhos de ~0,19 m)
    degraus, piso_d = cfg["degraus"], 0.235
    y_fim = -3.2 - degraus * piso_d
    for k in range(1, degraus):
        z = Z_DECK - k * Z_DECK / degraus
        yc = -3.2 - (k - 0.5) * piso_d
        caixa(g, "Degrau", "grade", (-2.4, yc, z - 0.02), (0.80, 0.26, 0.04))
    for x in (-2.82, -1.98):
        viga(g, "Banzo_Escada", "amarelo", (x, -3.2, Z_DECK - 0.10), (x, y_fim, 0.0), 0.22, 0.04, (0, 0, 1))
        tronco(g, "Corrimao_Escada", "amarelo", (x, -3.2, Z_DECK + 1.0), (x, y_fim, 1.0), 0.024, seg=10)
        for t in (0.0, 0.5, 1.0):
            y = -3.2 + (y_fim + 3.2) * t
            z = Z_DECK * (1 - t)
            tronco(g, "Poste_Escada", "amarelo", (x, y, z), (x, y, z + 1.0), 0.024, seg=10)

    # Painéis de potência (frente em x = -3.8)
    paineis = [("Capacitores_A", -1.8), ("Inversor", -0.9), ("Retificador", 0.0),
               ("Controle_Comutacao", 0.9), ("Capacitores_B", 1.8)]
    xf = -3.8
    for nomep, yc in paineis:
        caixa_lim(g, f"Rodape_{nomep}", "preto", -4.58, xf - 0.02, yc - 0.43, yc + 0.43, 0.0, 0.10)
        caixa_lim(g, f"Painel_{nomep}", "painel", -4.60, xf, yc - 0.44, yc + 0.44, 0.10, 2.20)
        caixa_lim(g, f"Teto_{nomep}", "cinza_escuro", -4.62, xf + 0.02, yc - 0.45, yc + 0.45, 2.20, 2.24)
        caixa_lim(g, f"Macaneta_{nomep}", "preto", xf, xf + 0.03, yc + 0.30, yc + 0.34, 1.00, 1.20)
        for z0 in (0.25, 1.65):
            caixa_lim(g, f"Veneziana_{nomep}", "cinza_escuro", xf, xf + 0.01, yc - 0.30, yc + 0.20, z0, z0 + 0.25)
        for dy, mat in ((-0.15, "verde_luz"), (0.0, "amarelo_luz"), (0.15, "vermelho")):
            tronco(g, f"Sinaleiro_{nomep}", mat, (xf, yc + dy, 2.00), (xf + 0.04, yc + dy, 2.00), 0.025, seg=16)
    caixa_lim(g, "IHM_Tela", "tela", xf, xf + 0.02, 0.62, 1.08, 1.30, 1.62)
    tronco(g, "Botao_Emergencia_Painel", "vermelho", (xf, 0.9, 1.10), (xf + 0.06, 0.9, 1.10), 0.04, seg=20)

    # Cabos refrigerados a água: terminais da bobina -> bancos de capacitores
    for nomef, M, yp in (("A", MA, -1.8), ("B", MB, 1.8)):
        for (t, dy, ze) in zip(TERMINAIS, (-0.15, 0.15), (0.75, 0.45)):
            T = aplicar(M, (t[0] - 0.05, t[1], t[2]))
            E = (xf, yp + dy, ze)
            caixa(g, f"Prensa_Cabo_{nomef}", "cinza_escuro", (xf + 0.04, E[1], ze), (0.08, 0.12, 0.12))
            desce = (-0.05, 0, -1.3) if not cfg["fosso"] else (-0.05, 0, 0.20 - T[2])
            pts = bezier(T, soma(T, desce), (-2.6, E[1], 0.25), (xf + 0.08, E[1], ze), 40)
            varredura(g, f"Cabo_Refrigerado_{nomef}", "preto", pts, 0.035, seg=12)

    # Sistema de resfriamento (dry cooler + bombas + tubulação)
    for x in (-4.85, -3.55):
        for y in (3.65, 5.55):
            caixa_lim(g, "Pe_Resfriador", "cinza_escuro", x - 0.04, x + 0.04, y - 0.04, y + 0.04, 0.0, 0.60)
    caixa_lim(g, "Resfriador_Agua", "painel", -4.90, -3.50, 3.60, 5.60, 0.60, 1.50)
    for y in (4.10, 5.10):
        tubo(g, "Aro_Ventilador", "cinza_escuro", (-4.2, y, 1.50), (-4.2, y, 1.60), 0.40, 0.45)
        tronco(g, "Grade_Ventilador", "preto", (-4.2, y, 1.50), (-4.2, y, 1.53), 0.40, seg=40)
        tronco(g, "Cubo_Ventilador", "cinza_escuro", (-4.2, y, 1.53), (-4.2, y, 1.62), 0.08, seg=20)
    caixa_lim(g, "Skid_Bombas", "cinza_escuro", -3.30, -2.60, 4.10, 5.10, 0.0, 0.12)
    for y in (4.35, 4.85):
        tronco(g, "Motor_Bomba", "azul", (-3.25, y, 0.32), (-2.95, y, 0.32), 0.12, seg=20)
        tronco(g, "Bomba", "cinza_escuro", (-2.95, y, 0.32), (-2.70, y, 0.32), 0.09, seg=20)
    zc = cfg["z_coletor"]
    caixa(g, "Coletor_Agua", "azul", (-2.2, 0.0, zc), (0.20, 0.90, 0.20))
    for x, yb in ((-2.20, 4.35), (-2.40, 4.85)):
        rota = [(-2.70, yb, 0.32), (x, yb, 0.32), (x, 3.40, 0.32), (x, 0.30, 0.32), (x, 0.30, zc - 0.10)]
        varredura(g, "Tubulacao_Agua", "azul", polilinha_suave(rota, raio=0.08 if cfg["fosso"] else 0.15), 0.045, seg=12)
    rota = [(-2.30, 0.0, zc), (-3.40, 0.0, zc), (-3.40, 0.0, 2.45), (-4.20, 0.0, 2.45), (-4.20, 0.0, 2.24)]
    varredura(g, "Tubulacao_Paineis", "azul", polilinha_suave(rota), 0.035, seg=12)

    # Unidade hidráulica + mangueiras até os cilindros
    caixa_lim(g, "Unidade_Hidraulica_Tanque", "vermelho", -4.70, -3.70, -4.60, -3.80, 0.0, 0.70)
    tronco(g, "Unidade_Hidraulica_Motor", "azul", (-4.40, -4.20, 0.70), (-4.40, -4.20, 1.10), 0.13, seg=20)
    tronco(g, "Acumulador", "preto", (-3.95, -4.40, 0.70), (-3.95, -4.40, 1.25), 0.09, seg=20)
    tronco(g, "Manometro", "aco", (-3.69, -4.00, 0.55), (-3.66, -4.00, 0.55), 0.05, seg=20)
    for y_cil, xr, ys in ((-1.85, -1.60, -4.00), (0.95, -1.75, -3.90)):
        rota = [(-3.70, ys, 0.08), (xr, ys, 0.08), (xr, y_cil, 0.08), (-1.42, y_cil, 0.08)]
        if cfg["fosso"]:   # desce pela parede do fosso até a base do cilindro
            rota[-1:] = [(-1.40, y_cil, 0.08), (-1.40, y_cil, cfg["z_pino"] - 0.06)]
        varredura(g, "Mangueira_Hidraulica", "preto", polilinha_suave(rota), 0.02, seg=8)

    # Mesa de comando na plataforma
    caixa_lim(g, "Mesa_Comando", "painel", -0.60, -0.15, -0.45, 0.45, Z_DECK, Z_DECK + 0.80)
    p0, p1 = (-0.15, 0.0, Z_DECK + 0.80), (-0.60, 0.0, Z_DECK + 0.97)
    viga(g, "Painel_Inclinado", "cinza_escuro", p0, p1, 0.90, 0.04, (0, 1, 0))
    u, w, d = base_ortonormal(sub(p1, p0), (0, 1, 0))
    L = math.dist(p0, p1)

    def no_painel(s, t, h):
        return soma(soma(p0, mul(d, s * L)), soma(mul(u, t), mul(w, h)))

    viga(g, "Tela_Mesa", "tela", no_painel(0.45, -0.18, 0.025), no_painel(0.92, -0.18, 0.025), 0.38, 0.01, (0, 1, 0))
    for t, mat in ((0.12, "verde_luz"), (0.22, "preto"), (0.32, "amarelo_luz")):
        tronco(g, "Botao_Mesa", mat, no_painel(0.75, t, 0.02), no_painel(0.75, t, 0.05), 0.022, seg=16)
    tronco(g, "Botao_Emergencia_Mesa", "vermelho", no_painel(0.35, 0.30, 0.02), no_painel(0.35, 0.30, 0.07), 0.045, seg=20)
    for t, nomel in ((0.10, "Alavanca_Basculamento_A"), (0.22, "Alavanca_Basculamento_B")):
        a = no_painel(0.25, t, 0.02)
        b = no_painel(0.25, t, 0.14)
        tronco(g, nomel, "preto", a, b, 0.012, seg=10)
        tronco(g, nomel + "_Pomo", "vermelho", b, soma(b, mul(w, 0.04)), 0.025, seg=12)

    # Panela de vazamento sobre carro (na frente do Forno B)
    for y in (1.0, 1.8):
        caixa_lim(g, "Trilho_Carro", "aco", 0.85, 3.60, y - 0.03, y + 0.03, 0.0, 0.06)
    caixa_lim(g, "Carro_Panela", "cinza_escuro", 0.65, 1.75, 0.85, 1.95, 0.22, 0.47)
    for x in (0.80, 1.60):
        for y in (1.0, 1.8):
            tronco(g, "Roda_Carro", "preto", (x, y - 0.05, 0.16), (x, y + 0.05, 0.16), 0.10, seg=20)
    PC, ZT = (1.20, 1.40), cfg["z_panela"]       # ZT = borda superior da panela
    z_metal = ZT - 0.17
    tubo(g, "Panela_Carcaca", "cinza_escuro", (PC[0], PC[1], 0.47), (PC[0], PC[1], ZT), 0.42, 0.44, fundo=False)
    tubo(g, "Panela_Refratario", "refratario", (PC[0], PC[1], 0.47), (PC[0], PC[1], ZT), 0.34, 0.42)
    tronco(g, "Panela_Fundo", "refratario", (PC[0], PC[1], 0.47), (PC[0], PC[1], 0.60), 0.34, seg=40)
    tronco(g, "Panela_Metal", "metal_fundido", (PC[0], PC[1], z_metal - 0.02), (PC[0], PC[1], z_metal), 0.338, seg=40)
    for s in (-1, 1):
        tronco(g, "Munhao_Panela", "aco", (PC[0], PC[1] + s * 0.44, ZT - 0.32), (PC[0], PC[1] + s * 0.58, ZT - 0.32),
               0.07, seg=20)
        caixa_lim(g, "Suporte_Panela", "azul", PC[0] - 0.06, PC[0] + 0.06,
                  min(PC[1] + s * 0.48, PC[1] + s * 0.56), max(PC[1] + s * 0.48, PC[1] + s * 0.56), 0.47, ZT - 0.35)

    # Jato de metal: da boca da bica do Forno B até a panela (trajetória parabólica)
    W = aplicar(MB, BOCA_BICA)
    queda = W[2] - z_metal
    T = math.sqrt(2 * queda / 9.81)
    v = (1.02 - W[0]) / T
    jato = [(W[0] + v * T * i / 20, W[1], W[2] - 4.905 * (T * i / 20) ** 2) for i in range(21)]
    varredura(g, "Jato_Metal_Fundido", "metal_fundido", jato, 0.032, seg=12)
    return raiz


# ------------------------------------------------------------------ COLLADA
def fmt(nums):
    def um(n):
        s = f"{n:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("", "-0") else s
    return " ".join(um(n) for n in nums)


def gerar(raiz):
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
           '  <asset>',
           '    <contributor><authoring_tool>gerar_forno_inducao.py</authoring_tool></contributor>',
           '    <created>2026-12-10T00:00:00</created>',
           '    <modified>2026-12-10T00:00:00</modified>',
           '    <unit name="meter" meter="1"/>',
           '    <up_axis>Z_UP</up_axis>',
           '  </asset>',
           '  <library_effects>']
    for m, (dif, emi, spec) in MATERIAIS.items():
        e = emi or (0, 0, 0)
        out += [f'    <effect id="{m}-fx"><profile_COMMON><technique sid="common"><phong>',
                f'      <emission><color>{fmt(e)} 1</color></emission>',
                f'      <diffuse><color>{fmt(dif)} 1</color></diffuse>',
                f'      <specular><color>{spec} {spec} {spec} 1</color></specular>',
                f'      <shininess><float>{10 + 80 * spec:.0f}</float></shininess>',
                '    </phong></technique></profile_COMMON></effect>']
    out += ['  </library_effects>', '  <library_materials>']
    for m in MATERIAIS:
        out.append(f'    <material id="{m}-mat" name="{m}"><instance_effect url="#{m}-fx"/></material>')
    out += ['  </library_materials>', '  <library_geometries>']

    def geometrias(g):
        for nome, mat, m in g.pecas:
            gid = f"{nome}-geom"
            pos = [c for p in m.v for c in p]
            nor = [c for n in m.n for c in n]
            acc = '<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/>'
            out.extend([
                f'    <geometry id="{gid}" name="{nome}"><mesh>',
                f'      <source id="{gid}-pos"><float_array id="{gid}-pos-arr" count="{len(pos)}">{fmt(pos)}</float_array>',
                f'        <technique_common><accessor source="#{gid}-pos-arr" count="{len(m.v)}" stride="3">{acc}</accessor></technique_common></source>',
                f'      <source id="{gid}-nor"><float_array id="{gid}-nor-arr" count="{len(nor)}">{fmt(nor)}</float_array>',
                f'        <technique_common><accessor source="#{gid}-nor-arr" count="{len(m.n)}" stride="3">{acc}</accessor></technique_common></source>',
                f'      <vertices id="{gid}-vtx"><input semantic="POSITION" source="#{gid}-pos"/></vertices>',
                f'      <polylist material="{mat}" count="{len(m.f)}">',
                f'        <input semantic="VERTEX" source="#{gid}-vtx" offset="0"/>',
                f'        <input semantic="NORMAL" source="#{gid}-nor" offset="1"/>',
                f'        <vcount>{" ".join(str(len(f)) for f in m.f)}</vcount>',
                f'        <p>{" ".join(f"{vi} {ni}" for f in m.f for vi, ni in f)}</p>',
                '      </polylist>',
                '    </mesh></geometry>'])
        for f in g.filhos:
            geometrias(f)

    geometrias(raiz)
    out += ['  </library_geometries>', '  <library_visual_scenes>',
            '    <visual_scene id="Cena" name="Cena">']

    def nos(g, ind):
        out.append(f'{ind}<node id="{g.nome}" name="{g.nome}" type="NODE">')
        if g.matriz:
            out.append(f'{ind}  <matrix sid="transform">{fmt([c for linha in g.matriz for c in linha])}</matrix>')
        for nome, mat, _ in g.pecas:
            out.extend([f'{ind}  <node id="{nome}" name="{nome}" type="NODE">',
                    f'{ind}    <instance_geometry url="#{nome}-geom"><bind_material><technique_common>',
                    f'{ind}      <instance_material symbol="{mat}" target="#{mat}-mat"/>',
                    f'{ind}    </technique_common></bind_material></instance_geometry>',
                    f'{ind}  </node>'])
        for f in g.filhos:
            nos(f, ind + '  ')
        out.append(f'{ind}</node>')

    nos(raiz, '      ')
    out += ['    </visual_scene>', '  </library_visual_scenes>',
            '  <scene><instance_visual_scene url="#Cena"/></scene>', '</COLLADA>']
    return "\n".join(out) + "\n"


def contar(g):
    return len(g.pecas) + sum(contar(f) for f in g.filhos)


if __name__ == "__main__":
    pasta = os.path.dirname(os.path.abspath(__file__))
    for nome, cfg in VARIANTES.items():
        raiz = montar(nome)
        destino = os.path.join(pasta, cfg["arquivo"])
        with open(destino, "w", encoding="utf-8") as f:
            f.write(gerar(raiz))
        print(f"[{nome}] {contar(raiz)} peças gravadas em {destino}")
