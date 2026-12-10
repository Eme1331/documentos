"""Gera o modelo 3D da centrífuga vertical em fosso (COLLADA .dae).

Uso:  python3 gerar_centrifuga_vertical.py  -> cria nesta pasta:
        centrifuga_vertical.dae               (uma máquina, aberta, tampa no suporte móvel)
        forno_e_centrifugas_layout.dae        (fornos 2 x 700 kg com tablado + 2 centrífugas,
                                               A vazando pela ponte rolante, B aberta)

Unidades em metros, eixo Z para cima, piso em Z = 0. Reaproveita as primitivas de
gerar_forno_inducao.py.

Arranjo: a máquina ocupa um fosso de 2,0 x 2,0 m. No nível do piso ficam só o topo do
molde (matriz), a tampa e o funil de vazamento; motor, mancais, carenagem, chuveiro e
dreno ficam abaixo do piso. O fosso é coberto por chapa xadrez com furo para a
carenagem e tem alçapão com escada marinheiro. Botoeira e painel do inversor ficam no
piso, ao lado do fosso; o suporte móvel da tampa fica do outro lado.

Peça (bucha bruta): Ø ext. 658 x Ø int. 450 x 210 mm  ~ 0,038 m3
  -> ~300 kg em aço, ~270 kg em ferro fundido, ~335 kg em bronze.
Molde (coquilha): Ø int. 670 (contração ~1,8 %) x altura útil 260 mm, parede 105 mm.
Tampa removível com furo central Ø380 (< Ø450 interno da peça).
Rotação de trabalho ~550 rpm (~75 G no diâmetro interno), motor vertical flangeado
acoplado direto ao eixo-árvore, com inversor de frequência.
"""
import math
import os

import gerar_forno_inducao as F
from gerar_forno_inducao import (Grupo, Malha, _add, caixa, caixa_lim, tronco, tubo, viga, varredura, gerar,
                                 contar, soma, mul, norma, _ids)

F.MATERIAIS.setdefault("peca_bruta", ((0.30, 0.30, 0.32), None, 0.35))

# Fosso (medidas externas 2 x 2 m)
MEIO_FOSSO, PAREDE = 1.00, 0.15
INT = MEIO_FOSSO - PAREDE                 # meio vão interno (0,85 m)
Z_FUNDO_FOSSO = -1.50                     # face superior do piso do fosso
E_CHAPA = 0.03                            # espessura da chapa de cobertura

# Alturas da máquina (m, piso = 0)
Z_MESA = -0.60          # topo da mesa do mancal
Z_FLANGE = -0.34        # topo do flange de acionamento = fundo do molde
Z_MOLDE_FUNDO = -0.26   # face interna do fundo do molde
Z_MOLDE_TOPO = 0.0      # topo do molde no nível do piso
R_MOLDE_INT, R_MOLDE_EXT = 0.335, 0.44
R_PECA_EXT, R_PECA_INT, H_PECA = 0.329, 0.225, 0.21
R_FURO_CHAPA = 0.62


def translacao(x, y, z=0.0):
    return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


def piso_com_furos(g, nome, mat, x0, x1, y0, y1, furos, z0=-0.10, z1=0.0):
    """Laje retangular com furos retangulares (x0, x1, y0, y1), montada por células."""
    xs = sorted({x0, x1, *[c for f in furos for c in f[:2] if x0 < c < x1]})
    ys = sorted({y0, y1, *[c for f in furos for c in f[2:] if y0 < c < y1]})
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            if any(f[0] < cx < f[1] and f[2] < cy < f[3] for f in furos):
                continue
            caixa_lim(g, nome, mat, xs[i], xs[i + 1], ys[j], ys[j + 1], z0, z1)


def chapa_furo_circular(g, nome, mat, meio, r, z0, z1, seg=48):
    """Chapa quadrada (lado 2*meio) com furo circular central de raio r."""
    m = Malha()
    ext, inn = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        c, s = math.cos(a), math.sin(a)
        k = meio / max(abs(c), abs(s))
        ext.append((k * c, k * s))
        inn.append((r * c, r * s))
    idx = {}
    for nome_z, z in (("b", z0), ("t", z1)):
        for i in range(seg):
            idx["e" + nome_z, i] = m.vert((ext[i][0], ext[i][1], z))
            idx["i" + nome_z, i] = m.vert((inn[i][0], inn[i][1], z))
    for i in range(seg):
        j = (i + 1) % seg
        m.face_plana([idx["et", i], idx["et", j], idx["it", j], idx["it", i]])      # topo
        m.face_plana([idx["ib", i], idx["ib", j], idx["eb", j], idx["eb", i]])      # fundo
        m.face_plana([idx["eb", i], idx["eb", j], idx["et", j], idx["et", i]])      # borda externa
        m.face_plana([idx["it", i], idx["it", j], idx["ib", j], idx["ib", i]])      # furo
    _add(g, nome, mat, m)


def tampa(g, c, z0):
    """Tampa do molde (removível) com olhais de içamento."""
    tubo(g, "Tampa_Molde", "cinza_escuro", (c[0], c[1], z0), (c[0], c[1], z0 + 0.06), 0.19, R_MOLDE_EXT)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        x, y = c[0] + 0.33 * math.cos(a), c[1] + 0.33 * math.sin(a)
        t = (-math.sin(a), math.cos(a), 0)
        viga(g, "Olhal_Tampa", "aco", (x, y, z0 + 0.06), (x, y, z0 + 0.13), 0.08, 0.025, t)
        tubo(g, "Argola_Tampa", "aco", soma((x, y, z0 + 0.13), mul(t, -0.015)), soma((x, y, z0 + 0.13), mul(t, 0.015)),
             0.025, 0.04, seg=16)


def fosso(g, corte=False):
    """Fosso de concreto 2 x 2 m com cobertura no nível do piso, alçapão e escada.
    corte=True omite a cobertura e as paredes da frente (só para imagens em corte)."""
    caixa_lim(g, "Fosso_Fundo", "concreto", -MEIO_FOSSO, MEIO_FOSSO, -MEIO_FOSSO, MEIO_FOSSO,
              Z_FUNDO_FOSSO - 0.15, Z_FUNDO_FOSSO)
    paredes = {"tras": (-MEIO_FOSSO, -INT, -MEIO_FOSSO, MEIO_FOSSO), "frente": (INT, MEIO_FOSSO, -MEIO_FOSSO, MEIO_FOSSO),
               "esq": (-INT, INT, -MEIO_FOSSO, -INT), "dir": (-INT, INT, INT, MEIO_FOSSO)}
    for k, (x0, x1, y0, y1) in paredes.items():
        if corte and k in ("frente", "esq"):
            continue
        caixa_lim(g, "Fosso_Parede", "concreto", x0, x1, y0, y1, Z_FUNDO_FOSSO, -E_CHAPA)
    if not corte:
        chapa_furo_circular(g, "Cobertura_Fosso", "grade", MEIO_FOSSO, R_FURO_CHAPA, -E_CHAPA, 0.0)
        # Alçapão de acesso (contorno, dobradiças e puxador)
        caixa_lim(g, "Alcapao", "cinza_escuro", 0.48, 0.86, -0.86, -0.46, 0.0, 0.006)
        for y in (-0.80, -0.52):
            tronco(g, "Dobradica_Alcapao", "aco", (0.47, y - 0.04, 0.012), (0.47, y + 0.04, 0.012), 0.012, seg=10)
        viga(g, "Puxador_Alcapao", "preto", (0.80, -0.70, 0.02), (0.80, -0.62, 0.02), 0.02, 0.02)
    # Faixa de segurança em volta do fosso
    b = MEIO_FOSSO + 0.08
    for x0, x1, y0, y1 in ((-b, b, -b, -MEIO_FOSSO), (-b, b, MEIO_FOSSO, b),
                           (-b, -MEIO_FOSSO, -MEIO_FOSSO, MEIO_FOSSO), (MEIO_FOSSO, b, -MEIO_FOSSO, MEIO_FOSSO)):
        caixa_lim(g, "Faixa_Fosso", "amarelo", x0, x1, y0, y1, 0.0, 0.004)
    # Escada marinheiro sob o alçapão
    for x in (0.55, 0.79):
        tronco(g, "Escada_Banzo", "amarelo", (x, -0.78, Z_FUNDO_FOSSO), (x, -0.78, -E_CHAPA), 0.018, seg=10)
    z = Z_FUNDO_FOSSO + 0.25
    while z < -0.1:
        tronco(g, "Escada_Degrau", "amarelo", (0.55, -0.78, z), (0.79, -0.78, z), 0.014, seg=8)
        z += 0.28
    # Poço de dreno no piso do fosso
    caixa_lim(g, "Poco_Dreno", "preto", 0.50, 0.80, -0.62, -0.32, Z_FUNDO_FOSSO, Z_FUNDO_FOSSO + 0.008)


def centrifuga(raiz, nome, x, y, estado="aberta", lado_suporte=-1, corte=False):
    """estado: 'vazando' (tampa no molde, funil posicionado, metal líquido)
               'aberta'  (tampa no suporte móvel, funil girado para fora, peça solidificada)."""
    g = raiz.grupo(nome, translacao(x, y))
    s = lado_suporte
    fosso(g, corte)

    # --- Abaixo do piso: estrutura, motor, mancais, molde, carenagem, chuveiro e dreno
    for cx in (-0.40, 0.40):
        for cy in (-0.40, 0.40):
            caixa_lim(g, "Coluna_Base", "azul", cx - 0.05, cx + 0.05, cy - 0.05, cy + 0.05, Z_FUNDO_FOSSO, Z_MESA - 0.06)
            caixa_lim(g, "Chumbador_Base", "cinza_escuro", cx - 0.09, cx + 0.09, cy - 0.09, cy + 0.09,
                      Z_FUNDO_FOSSO, Z_FUNDO_FOSSO + 0.02)
    caixa_lim(g, "Mesa_Mancal", "azul", -0.45, 0.45, -0.45, 0.45, Z_MESA - 0.06, Z_MESA)

    zm = Z_MESA - 0.06                       # face inferior da mesa (flange do motor)
    tronco(g, "Motor_Flange", "azul", (0, 0, zm - 0.05), (0, 0, zm), 0.28, seg=32)
    tronco(g, "Motor_Carcaca", "azul", (0, 0, zm - 0.60), (0, 0, zm - 0.05), 0.22, seg=32)
    tronco(g, "Motor_Ventilacao", "cinza_escuro", (0, 0, zm - 0.72), (0, 0, zm - 0.60), 0.20, seg=32)
    caixa_lim(g, "Motor_Caixa_Ligacao", "azul", 0.20, 0.32, -0.09, 0.09, zm - 0.30, zm - 0.14)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tronco(g, "Aleta_Motor", "azul", (0.22 * math.cos(a), 0.22 * math.sin(a), zm - 0.57),
               (0.22 * math.cos(a), 0.22 * math.sin(a), zm - 0.08), 0.018, seg=8)

    tronco(g, "Caixa_Mancais", "cinza_escuro", (0, 0, Z_MESA), (0, 0, Z_FLANGE - 0.06), 0.20, seg=32)
    tronco(g, "Flange_Acionamento", "aco", (0, 0, Z_FLANGE - 0.06), (0, 0, Z_FLANGE), 0.30, seg=40)

    tronco(g, "Molde_Fundo", "aco", (0, 0, Z_FLANGE), (0, 0, Z_MOLDE_FUNDO), R_MOLDE_EXT, seg=48)
    tubo(g, "Molde_Parede", "aco", (0, 0, Z_MOLDE_FUNDO), (0, 0, Z_MOLDE_TOPO), R_MOLDE_INT, R_MOLDE_EXT, seg=48)
    for k in range(12):
        a = 2 * math.pi * k / 12
        p = (0.38 * math.cos(a), 0.38 * math.sin(a))
        tronco(g, "Parafuso_Molde", "cinza_escuro", (p[0], p[1], Z_MOLDE_TOPO), (p[0], p[1], Z_MOLDE_TOPO + 0.015),
               0.018, seg=10)

    zp0, zp1 = Z_MOLDE_FUNDO, Z_MOLDE_FUNDO + H_PECA
    if estado == "vazando":
        tubo(g, "Metal_Centrifugado", "metal_fundido", (0, 0, zp0), (0, 0, zp1), R_PECA_INT, R_PECA_EXT, seg=48)
    else:
        tubo(g, "Bucha_Bruta", "peca_bruta", (0, 0, zp0), (0, 0, zp1), R_PECA_INT, R_PECA_EXT, seg=48)

    tubo(g, "Bandeja_Dreno", "cinza_escuro", (0, 0, Z_MESA), (0, 0, Z_MESA + 0.02), 0.25, 0.60, seg=48)
    tubo(g, "Carenagem_Protecao", "amarelo", (0, 0, Z_MESA), (0, 0, -E_CHAPA - 0.01), 0.58, 0.60, seg=48)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        viga(g, "Mao_Francesa", "azul", (0.42 * math.cos(a), 0.42 * math.sin(a), Z_MESA - 0.06),
             (0.58 * math.cos(a), 0.58 * math.sin(a), Z_MESA), 0.06, 0.04)
    dreno = [(0.45, -0.30, Z_MESA), (0.45, -0.30, Z_FUNDO_FOSSO + 0.12), (0.65, -0.47, Z_FUNDO_FOSSO + 0.12),
             (0.65, -0.47, Z_FUNDO_FOSSO + 0.01)]
    varredura(g, "Tubo_Dreno", "cinza_escuro", F.polilinha_suave(dreno, raio=0.06), 0.04)

    z_ch = -0.10
    anel = [(0.52 * math.cos(2 * math.pi * i / 48), 0.52 * math.sin(2 * math.pi * i / 48), z_ch) for i in range(49)]
    varredura(g, "Anel_Chuveiro", "azul", anel, 0.022, seg=10)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tronco(g, "Bico_Chuveiro", "aco", (0.50 * math.cos(a), 0.50 * math.sin(a), z_ch),
               (0.465 * math.cos(a), 0.465 * math.sin(a), z_ch - 0.02), 0.010, seg=8)
    alim = [(0.52, 0.0, z_ch), (0.70, 0.0, z_ch), (0.70, 0.0, -0.95), (INT, 0.0, -0.95)]
    varredura(g, "Alimentacao_Agua", "azul", F.polilinha_suave(alim, raio=0.08), 0.03, seg=10)
    tronco(g, "Valvula_Agua", "vermelho", (0.70, -0.05, -0.70), (0.70, 0.05, -0.70), 0.055, seg=16)
    tronco(g, "Volante_Valvula", "preto", (0.70, -0.13, -0.70), (0.70, -0.11, -0.70), 0.05, seg=16)

    # --- No nível do piso: funil em braço giratório, tampa, suporte móvel, comandos
    P = (0.80, 0.80)
    caixa_lim(g, "Base_Coluna_Funil", "cinza_escuro", P[0] - 0.12, P[0] + 0.12, P[1] - 0.12, P[1] + 0.12, 0.0, 0.03)
    tronco(g, "Coluna_Funil", "azul", (P[0], P[1], 0.0), (P[0], P[1], 0.62), 0.06, seg=20)
    L = math.hypot(*P)
    dir_ = norma((-P[0], -P[1], 0))
    if estado != "vazando":   # braço girado 90° para a frente (+x), longe do suporte da tampa
        ang = math.radians(90)
        dir_ = (dir_[0] * math.cos(ang) - dir_[1] * math.sin(ang), dir_[0] * math.sin(ang) + dir_[1] * math.cos(ang), 0)
    fc = (P[0] + L * dir_[0], P[1] + L * dir_[1])
    viga(g, "Braco_Funil", "azul", (P[0], P[1], 0.54), (fc[0], fc[1], 0.54), 0.08, 0.10, (0, 0, 1))
    tubo(g, "Aro_Funil", "azul", (fc[0], fc[1], 0.38), (fc[0], fc[1], 0.46), 0.27, 0.30)
    ap = (fc[0] - 0.28 * dir_[0], fc[1] - 0.28 * dir_[1])     # ponto do aro voltado para a coluna
    viga(g, "Suporte_Aro", "azul", (ap[0], ap[1], 0.45), (ap[0], ap[1], 0.54), 0.06, 0.06)
    tronco(g, "Funil_Vazamento", "refratario", (fc[0], fc[1], 0.14), (fc[0], fc[1], 0.46), 0.07, 0.26, seg=32)
    tronco(g, "Bico_Funil", "refratario", (fc[0], fc[1], 0.08), (fc[0], fc[1], 0.14), 0.06, seg=20)

    SUP = (0.0, s * 1.65)
    if estado == "vazando":
        tampa(g, (0, 0), Z_MOLDE_TOPO)
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        viga(g, "Suporte_Tampa_Base", "amarelo", (SUP[0] + a[0] * 0.40, SUP[1] + a[1] * 0.40, 0.14),
             (SUP[0] + b[0] * 0.40, SUP[1] + b[1] * 0.40, 0.14), 0.06, 0.06, (0, 0, 1))
    for cx in (-0.40, 0.40):
        for cy in (-0.40, 0.40):
            px, py = SUP[0] + cx, SUP[1] + cy
            caixa_lim(g, "Garfo_Rodizio", "cinza_escuro", px - 0.03, px + 0.03, py - 0.03, py + 0.03, 0.08, 0.11)
            tronco(g, "Rodizio", "preto", (px - 0.02, py, 0.06), (px + 0.02, py, 0.06), 0.06, seg=16)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        px, py = SUP[0] + 0.38 * math.cos(a), SUP[1] + 0.38 * math.sin(a)
        tronco(g, "Coluna_Suporte_Tampa", "amarelo", (px, py, 0.17), (px, py, 0.70), 0.025, seg=12)
    tubo(g, "Berco_Tampa", "amarelo", (SUP[0], SUP[1], 0.70), (SUP[0], SUP[1], 0.73), 0.34, 0.40)
    for cx in (-0.30, 0.30):
        tronco(g, "Puxador", "amarelo", (SUP[0] + cx, SUP[1] + s * 0.40, 0.17), (SUP[0] + cx, SUP[1] + s * 0.40, 0.95),
               0.018, seg=10)
    tronco(g, "Puxador_Barra", "preto", (SUP[0] - 0.33, SUP[1] + s * 0.40, 0.95), (SUP[0] + 0.33, SUP[1] + s * 0.40, 0.95),
           0.022, seg=12)
    if estado != "vazando":
        tampa(g, SUP, 0.73)

    # Botoeira (tacômetro) e painel do inversor, no piso ao lado do fosso (operador em -x)
    tronco(g, "Pedestal_Botoeira", "azul", (-1.35, -0.60, 0.0), (-1.35, -0.60, 0.85), 0.04, seg=12)
    caixa_lim(g, "Botoeira", "painel", -1.45, -1.25, -0.78, -0.42, 0.85, 1.25)
    caixa_lim(g, "Tacometro", "tela", -1.455, -1.445, -0.70, -0.50, 1.11, 1.21)
    for yb, mat in ((-0.70, "verde_luz"), (-0.60, "preto"), (-0.50, "vermelho")):
        tronco(g, "Botao_Botoeira", mat, (-1.45, yb, 0.97), (-1.48, yb, 0.97), 0.022, seg=12)
    caixa_lim(g, "Painel_Inversor", "painel", -1.60, -1.25, 0.45, 0.95, 0.0, 1.60)
    caixa_lim(g, "IHM_Inversor", "tela", -1.61, -1.60, 0.58, 0.82, 1.20, 1.40)
    tronco(g, "Sinaleiro_Inversor", "verde_luz", (-1.60, 0.70, 1.50), (-1.63, 0.70, 1.50), 0.02, seg=12)
    return g


def panela_na_ponte(g, cx, cy, z_funil=0.46):
    """Panela suspensa na ponte rolante, basculada sobre o funil (gancho e cabos acima)."""
    dz = z_funil + 0.26
    base, topo = (cx + 0.62, cy, dz), (cx + 0.32, cy, dz + 0.52)
    tronco(g, "Panela_Ponte", "cinza_escuro", base, topo, 0.26, 0.29, seg=32)
    tronco(g, "Panela_Ponte_Borda", "refratario", topo, soma(topo, (-0.01, 0, 0.02)), 0.27, seg=32)
    bico = (cx + 0.08, cy, dz + 0.40)
    jato = [bico, (cx + 0.04, cy, dz + 0.15), (cx + 0.01, cy, z_funil + 0.16), (cx, cy, z_funil - 0.02)]
    varredura(g, "Jato_Metal_Ponte", "metal_fundido", jato, 0.025)
    tronco(g, "Metal_Funil", "metal_fundido", (cx, cy, z_funil - 0.06), (cx, cy, z_funil - 0.04), 0.24, seg=32)
    piv = (cx + 0.47, cy, dz + 0.32)
    z_alca = dz + 1.15
    for sy in (-1, 1):
        tronco(g, "Munhao_Panela_Ponte", "aco", (piv[0], cy + sy * 0.28, piv[2]), (piv[0], cy + sy * 0.36, piv[2]), 0.04)
        viga(g, "Alca_Panela_Ponte", "cinza_escuro", (piv[0], cy + sy * 0.36, piv[2]), (piv[0], cy + sy * 0.36, z_alca),
             0.05, 0.05)
    viga(g, "Alca_Panela_Ponte", "cinza_escuro", (piv[0], cy - 0.36, z_alca), (piv[0], cy + 0.36, z_alca), 0.05, 0.05)
    caixa(g, "Moitao", "amarelo", (piv[0], cy, z_alca + 0.30), (0.25, 0.30, 0.35))
    tronco(g, "Gancho", "aco", (piv[0], cy, z_alca + 0.02), (piv[0], cy, z_alca + 0.13), 0.04, seg=12)
    for dy in (-0.08, 0.08):
        tronco(g, "Cabo_Aco", "preto", (piv[0], cy + dy, z_alca + 0.47), (piv[0], cy + dy, 6.0), 0.012, seg=8)


def maquina_isolada(corte=False):
    _ids.clear()
    raiz = Grupo("Centrifuga_Vertical")
    gp = raiz.grupo("Piso")
    if corte:   # imagem em corte: sem o piso na frente do fosso
        piso_com_furos(gp, "Piso_Concreto", "concreto", -2.2, 2.1, -2.6, 1.6,
                       [(-MEIO_FOSSO, 2.1, -2.6, MEIO_FOSSO)])
    else:
        piso_com_furos(gp, "Piso_Concreto", "concreto", -2.2, 2.1, -2.6, 1.6,
                       [(-MEIO_FOSSO, MEIO_FOSSO, -MEIO_FOSSO, MEIO_FOSSO)])
    centrifuga(raiz, "Centrifuga", 0, 0, estado="aberta", lado_suporte=-1, corte=corte)
    return raiz


def layout():
    raiz = F.montar("tablado")              # limpa os ids e monta os fornos com tablado
    g = raiz.grupo("Centrifugas")
    CX, CYS = 5.3, (-1.40, 1.40)
    furos = [(CX - MEIO_FOSSO, CX + MEIO_FOSSO, cy - MEIO_FOSSO, cy + MEIO_FOSSO) for cy in CYS]
    piso_com_furos(g, "Piso_Concreto_Centrifugas", "concreto", 4.0, 7.4, -6.5, 6.5, furos)
    centrifuga(g, "Centrifuga_A", CX, CYS[0], estado="vazando", lado_suporte=-1)
    centrifuga(g, "Centrifuga_B", CX, CYS[1], estado="aberta", lado_suporte=1)
    panela_na_ponte(g, CX, CYS[0])
    return raiz


if __name__ == "__main__":
    pasta = os.path.dirname(os.path.abspath(__file__))
    for arquivo, fn in (("centrifuga_vertical.dae", maquina_isolada),
                        ("forno_e_centrifugas_layout.dae", layout)):
        raiz = fn()
        destino = os.path.join(pasta, arquivo)
        with open(destino, "w", encoding="utf-8") as f:
            f.write(gerar(raiz))
        print(f"{contar(raiz)} peças gravadas em {destino}")
