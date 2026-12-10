"""Gera o modelo 3D da centrífuga vertical (COLLADA .dae).

Uso:  python3 gerar_centrifuga_vertical.py  -> cria nesta pasta:
        centrifuga_vertical.dae               (uma máquina, aberta, tampa no suporte móvel)
        forno_e_centrifugas_layout.dae        (fornos 2 x 700 kg com tablado + 2 centrífugas,
                                               A vazando pela ponte rolante, B aberta)

Unidades em metros, eixo Z para cima. Reaproveita as primitivas de gerar_forno_inducao.py.

Peça (bucha bruta): Ø ext. 658 x Ø int. 450 x 210 mm  ~ 0,038 m3
  -> ~300 kg em aço, ~270 kg em ferro fundido, ~335 kg em bronze.
Molde (coquilha): Ø int. 670 (contração ~1,8 %) x altura útil 260 mm, parede 105 mm.
Tampa removível com furo central Ø380 (< Ø450 interno da peça).
Rotação de trabalho ~550 rpm (~75 G no diâmetro interno), motor vertical flangeado
acoplado direto ao eixo-árvore, com inversor de frequência.
Área da máquina: 2,0 x 2,0 m (+ suporte móvel da tampa ao lado).
"""
import math
import os

import gerar_forno_inducao as F
from gerar_forno_inducao import (Grupo, caixa, caixa_lim, tronco, tubo, viga, varredura, gerar, contar,
                                 soma, mul, norma, aplicar, _ids)

F.MATERIAIS.setdefault("peca_bruta", ((0.30, 0.30, 0.32), None, 0.35))

# Alturas principais (m, a partir do piso)
Z_GRADE = 0.15
Z_MESA = 0.98          # topo da mesa do mancal
Z_FLANGE = 1.24        # topo do flange de acionamento = fundo do molde
Z_MOLDE_FUNDO = 1.32   # face interna do fundo do molde
Z_MOLDE_TOPO = 1.58
Z_TAMPA = 1.64
R_MOLDE_INT, R_MOLDE_EXT = 0.335, 0.44
R_PECA_EXT, R_PECA_INT, H_PECA = 0.329, 0.225, 0.21


def translacao(x, y, z=0.0):
    return [[1, 0, 0, x], [0, 1, 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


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


def centrifuga(raiz, nome, x, y, estado="aberta", lado_suporte=-1):
    """estado: 'vazando' (tampa no molde, funil posicionado, metal líquido)
               'aberta'  (tampa no suporte móvel, funil girado para fora, peça solidificada)."""
    g = raiz.grupo(nome, translacao(x, y))
    s = lado_suporte

    # Base (skid 2 x 2 m) com piso em grade
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1)),
                 ((-1, 0), (1, 0)), ((0, -1), (0, 1))):
        viga(g, "Viga_Base", "azul", (a[0] * 0.95, a[1] * 0.95, 0.06), (b[0] * 0.95, b[1] * 0.95, 0.06),
             0.12, 0.10, (0, 0, 1))
    caixa_lim(g, "Piso_Grade", "grade", -1.0, 1.0, -1.0, 1.0, Z_GRADE - 0.03, Z_GRADE)

    # Gaiola do motor e mesa do mancal
    for cx in (-0.40, 0.40):
        for cy in (-0.40, 0.40):
            caixa_lim(g, "Coluna_Gaiola", "azul", cx - 0.05, cx + 0.05, cy - 0.05, cy + 0.05, Z_GRADE, Z_MESA - 0.06)
    caixa_lim(g, "Mesa_Mancal", "azul", -0.45, 0.45, -0.45, 0.45, Z_MESA - 0.06, Z_MESA)

    # Motor vertical flangeado (acionamento direto) pendurado sob a mesa
    tronco(g, "Motor_Flange", "azul", (0, 0, 0.87), (0, 0, Z_MESA - 0.06), 0.28, seg=32)
    tronco(g, "Motor_Carcaca", "azul", (0, 0, 0.32), (0, 0, 0.87), 0.22, seg=32)
    tronco(g, "Motor_Ventilacao", "cinza_escuro", (0, 0, 0.20), (0, 0, 0.32), 0.20, seg=32)
    caixa_lim(g, "Motor_Caixa_Ligacao", "azul", 0.20, 0.32, -0.09, 0.09, 0.62, 0.78)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tronco(g, "Aleta_Motor", "azul", (0.22 * math.cos(a), 0.22 * math.sin(a), 0.35),
               (0.22 * math.cos(a), 0.22 * math.sin(a), 0.84), 0.018, seg=8)

    # Caixa de mancais e flange de acionamento (giram com o molde)
    tronco(g, "Caixa_Mancais", "cinza_escuro", (0, 0, Z_MESA), (0, 0, Z_FLANGE - 0.06), 0.20, seg=32)
    tronco(g, "Flange_Acionamento", "aco", (0, 0, Z_FLANGE - 0.06), (0, 0, Z_FLANGE), 0.30, seg=40)

    # Molde (coquilha) aparafusado ao flange
    tronco(g, "Molde_Fundo", "aco", (0, 0, Z_FLANGE), (0, 0, Z_MOLDE_FUNDO), R_MOLDE_EXT, seg=48)
    tubo(g, "Molde_Parede", "aco", (0, 0, Z_MOLDE_FUNDO), (0, 0, Z_MOLDE_TOPO), R_MOLDE_INT, R_MOLDE_EXT, seg=48)
    for k in range(12):
        a = 2 * math.pi * k / 12
        p = (0.38 * math.cos(a), 0.38 * math.sin(a))
        tronco(g, "Parafuso_Molde", "cinza_escuro", (p[0], p[1], Z_MOLDE_TOPO), (p[0], p[1], Z_MOLDE_TOPO + 0.02),
               0.018, seg=10)

    # Peça dentro do molde
    zp0, zp1 = Z_MOLDE_FUNDO, Z_MOLDE_FUNDO + H_PECA
    if estado == "vazando":
        tubo(g, "Metal_Centrifugado", "metal_fundido", (0, 0, zp0), (0, 0, zp1), R_PECA_INT, R_PECA_EXT, seg=48)
    else:
        tubo(g, "Bucha_Bruta", "peca_bruta", (0, 0, zp0), (0, 0, zp1), R_PECA_INT, R_PECA_EXT, seg=48)

    # Carenagem de proteção (fixa) com bandeja de dreno
    tubo(g, "Bandeja_Dreno", "cinza_escuro", (0, 0, Z_MESA), (0, 0, Z_MESA + 0.02), 0.25, 0.60, seg=48)
    tubo(g, "Carenagem_Protecao", "amarelo", (0, 0, Z_MESA), (0, 0, 1.62), 0.58, 0.60, seg=48)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        viga(g, "Mao_Francesa", "azul", (0.42 * math.cos(a), 0.42 * math.sin(a), Z_MESA - 0.06),
             (0.58 * math.cos(a), 0.58 * math.sin(a), Z_MESA), 0.06, 0.04)
    varredura(g, "Tubo_Dreno", "cinza_escuro",
              F.polilinha_suave([(0.45, -0.30, Z_MESA), (0.45, -0.30, 0.40), (0.85, -0.30, 0.40), (0.85, -0.30, Z_GRADE)],
                                raio=0.08), 0.04)
    caixa_lim(g, "Ralo_Piso", "preto", 0.75, 0.95, -0.40, -0.20, Z_GRADE, Z_GRADE + 0.01)

    # Chuveiro: anel com bicos voltados para a parede externa do molde
    anel = [(0.52 * math.cos(2 * math.pi * i / 48), 0.52 * math.sin(2 * math.pi * i / 48), 1.48) for i in range(49)]
    varredura(g, "Anel_Chuveiro", "azul", anel, 0.022, seg=10)
    for k in range(12):
        a = 2 * math.pi * k / 12
        tronco(g, "Bico_Chuveiro", "aco", (0.50 * math.cos(a), 0.50 * math.sin(a), 1.48),
               (0.465 * math.cos(a), 0.465 * math.sin(a), 1.46), 0.010, seg=8)
    alim = [(0.52, 0.0, 1.48), (0.72, 0.0, 1.48), (0.72, 0.0, 1.10), (0.95, 0.0, 1.10), (0.95, 0.0, Z_GRADE)]
    varredura(g, "Alimentacao_Agua", "azul", F.polilinha_suave(alim, raio=0.08), 0.03, seg=10)
    tronco(g, "Valvula_Agua", "vermelho", (0.82, -0.05, 1.10), (0.82, 0.05, 1.10), 0.055, seg=16)
    tronco(g, "Volante_Valvula", "preto", (0.82, 0.0, 1.17), (0.82, 0.0, 1.19), 0.05, seg=16)

    # Funil de vazamento em braço giratório (coluna no canto)
    P = (0.80, 0.80)
    tronco(g, "Coluna_Funil", "azul", (P[0], P[1], Z_GRADE), (P[0], P[1], 2.20), 0.06, seg=20)
    caixa_lim(g, "Base_Coluna_Funil", "cinza_escuro", P[0] - 0.14, P[0] + 0.14, P[1] - 0.14, P[1] + 0.14,
              Z_GRADE, Z_GRADE + 0.03)
    L = math.hypot(*P)
    dir_ = norma((-P[0], -P[1], 0))
    if estado != "vazando":   # braço girado 90° para a frente (+x), longe do suporte da tampa
        ang = math.radians(90)
        dir_ = (dir_[0] * math.cos(ang) - dir_[1] * math.sin(ang), dir_[0] * math.sin(ang) + dir_[1] * math.cos(ang), 0)
    fc = (P[0] + L * dir_[0], P[1] + L * dir_[1])
    viga(g, "Braco_Funil", "azul", (P[0], P[1], 2.12), (fc[0], fc[1], 2.12), 0.08, 0.10, (0, 0, 1))
    tubo(g, "Aro_Funil", "azul", (fc[0], fc[1], 1.96), (fc[0], fc[1], 2.04), 0.27, 0.30)
    ap = (fc[0] - 0.28 * dir_[0], fc[1] - 0.28 * dir_[1])     # ponto do aro voltado para a coluna
    viga(g, "Suporte_Aro", "azul", (ap[0], ap[1], 2.03), (ap[0], ap[1], 2.12), 0.06, 0.06)
    tronco(g, "Funil_Vazamento", "refratario", (fc[0], fc[1], 1.72), (fc[0], fc[1], 2.04), 0.07, 0.26, seg=32)
    tronco(g, "Bico_Funil", "refratario", (fc[0], fc[1], 1.66), (fc[0], fc[1], 1.72), 0.06, seg=20)

    # Tampa: no molde (vazando) ou no suporte móvel (aberta)
    SUP = (0.0, s * 1.65)
    if estado == "vazando":
        tampa(g, (0, 0), Z_MOLDE_TOPO)
    # Suporte móvel da tampa (carrinho com rodízios)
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

    # Botoeira com tacômetro e painel do inversor
    tronco(g, "Pedestal_Botoeira", "azul", (-0.85, -0.70, Z_GRADE), (-0.85, -0.70, 1.00), 0.04, seg=12)
    caixa_lim(g, "Botoeira", "painel", -0.95, -0.75, -0.88, -0.52, 1.00, 1.40)
    caixa_lim(g, "Tacometro", "tela", -0.755, -0.745, -0.80, -0.60, 1.26, 1.36)
    for yb, mat in ((-0.80, "verde_luz"), (-0.70, "preto"), (-0.60, "vermelho")):
        tronco(g, "Botao_Botoeira", mat, (-0.75, yb, 1.12), (-0.72, yb, 1.12), 0.022, seg=12)
    caixa_lim(g, "Painel_Inversor", "painel", -0.98, -0.62, 0.45, 0.95, Z_GRADE, 1.75)
    caixa_lim(g, "IHM_Inversor", "tela", -0.62, -0.61, 0.58, 0.82, 1.35, 1.55)
    tronco(g, "Sinaleiro_Inversor", "verde_luz", (-0.62, 0.70, 1.65), (-0.59, 0.70, 1.65), 0.02, seg=12)
    return g


def panela_na_ponte(g, cx, cy):
    """Panela suspensa na ponte rolante, basculada sobre o funil (gancho e cabos acima)."""
    base, topo = (cx + 0.62, cy, 2.30), (cx + 0.32, cy, 2.82)
    tronco(g, "Panela_Ponte", "cinza_escuro", base, topo, 0.26, 0.29, seg=32)
    tronco(g, "Panela_Ponte_Borda", "refratario", topo, soma(topo, (-0.01, 0, 0.02)), 0.27, seg=32)
    bico = (cx + 0.08, cy, 2.70)
    jato = [bico, (cx + 0.04, cy, 2.45), (cx + 0.01, cy, 2.20), (cx, cy, 2.02)]
    varredura(g, "Jato_Metal_Ponte", "metal_fundido", jato, 0.025)
    tronco(g, "Metal_Funil", "metal_fundido", (cx, cy, 1.98), (cx, cy, 2.0), 0.24, seg=32)
    piv = (cx + 0.47, cy, 2.62)
    for sy in (-1, 1):
        tronco(g, "Munhao_Panela_Ponte", "aco", (piv[0], cy + sy * 0.28, piv[2]), (piv[0], cy + sy * 0.36, piv[2]), 0.04)
        viga(g, "Alca_Panela_Ponte", "cinza_escuro", (piv[0], cy + sy * 0.36, piv[2]), (piv[0], cy + sy * 0.36, 3.45),
             0.05, 0.05)
    viga(g, "Alca_Panela_Ponte", "cinza_escuro", (piv[0], cy - 0.36, 3.45), (piv[0], cy + 0.36, 3.45), 0.05, 0.05)
    caixa(g, "Moitao", "amarelo", (piv[0], cy, 3.75), (0.25, 0.30, 0.35))
    tronco(g, "Gancho", "aco", (piv[0], cy, 3.47), (piv[0], cy, 3.58), 0.04, seg=12)
    for dy in (-0.08, 0.08):
        tronco(g, "Cabo_Aco", "preto", (piv[0], cy + dy, 3.92), (piv[0], cy + dy, 6.0), 0.012, seg=8)


def maquina_isolada():
    _ids.clear()
    raiz = Grupo("Centrifuga_Vertical")
    caixa_lim(raiz.grupo("Piso"), "Piso_Concreto", "concreto", -1.8, 1.8, -2.6, 1.6, -0.10, 0.0)
    centrifuga(raiz, "Centrifuga", 0, 0, estado="aberta", lado_suporte=-1)
    return raiz


def layout():
    raiz = F.montar("tablado")              # limpa os ids e monta os fornos com tablado
    g = raiz.grupo("Centrifugas")
    caixa_lim(g, "Piso_Concreto_Centrifugas", "concreto", 4.0, 7.2, -6.5, 6.5, -0.10, 0.0)
    CX = 5.0
    centrifuga(g, "Centrifuga_A", CX, -1.40, estado="vazando", lado_suporte=-1)
    centrifuga(g, "Centrifuga_B", CX, 1.40, estado="aberta", lado_suporte=1)
    panela_na_ponte(g, CX, -1.40)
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
