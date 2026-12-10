"""Gera um torno mecânico pesado para usinar as buchas centrifugadas (COLLADA .dae).

Uso:  python3 gerar_torno_buchas.py  -> cria torno_mecanico_buchas.dae nesta pasta.

Unidades em metros, eixo Z para cima, piso em Z = 0. Eixo da árvore ao longo de X
(cabeçote fixo em -X), operador do lado -Y. Reaproveita as primitivas de
gerar_forno_inducao.py.

Capacidade (dimensionada para a bucha bruta Ø658 x Ø450 x 210 mm):
  altura de centro ........ 1,245 m do piso
  diâmetro admissível ..... ~1.170 mm sobre o barramento, ~850 mm sobre o carro transversal
  distância entre pontas .. ~2.000 mm
  placa ................... 4 castanhas independentes, Ø1.000 mm
  rotação ................. faixa baixa obrigatória: Ø658 a ~120 m/min -> ~58 rpm

Grupos no arquivo (podem ser movidos ou ocultados no programa 3D):
  Torno_Estrutura, Placa_4_Castanhas, Carro (desliza em X), Cabecote_Movel (desliza em X),
  Peca_Bucha (bucha presa por dentro, com o primeiro passe de torneamento externo feito).
"""
import math
import os

import gerar_forno_inducao as F
from gerar_forno_inducao import (Grupo, Malha, _add, caixa, caixa_lim, tronco, tubo, viga, varredura, gerar,
                                 contar, _ids)

F.MATERIAIS.setdefault("verde_torno", ((0.22, 0.42, 0.36), None, 0.30))
F.MATERIAIS.setdefault("ferro", ((0.36, 0.38, 0.40), None, 0.35))
F.MATERIAIS.setdefault("peca_bruta", ((0.30, 0.30, 0.32), None, 0.35))
F.MATERIAIS.setdefault("laranja", ((0.95, 0.45, 0.05), None, 0.30))

H = 1.245            # altura de centro (eixo da árvore)
Z_BARRAMENTO = 0.66  # topo das guias
X_PLACA = -0.50      # face da placa


def rad(a):
    """Direção radial no plano YZ (em torno do eixo da árvore)."""
    return (0.0, math.cos(a), math.sin(a))


def em_raio(x, r, a):
    d = rad(a)
    return (x, r * d[1], H + r * d[2])


def casca_arco(g, nome, mat, x0, x1, r, a0, a1, centro, giro=None, seg=24, esp=0.006):
    """Casca cilíndrica (parte de um tubo) ao longo de X; giro=(y, z, ângulo) gira em torno de uma linha em X."""
    def tf(p):
        if not giro:
            return p
        hy, hz, ang = giro
        c, s = math.cos(ang), math.sin(ang)
        y, z = p[1] - hy, p[2] - hz
        return (p[0], hy + c * y - s * z, hz + s * y + c * z)
    m = Malha()
    for rr in (r, r - esp):
        for x in (x0, x1):
            for i in range(seg + 1):
                a = a0 + (a1 - a0) * i / seg
                m.vert(tf((x, centro[0] + rr * math.cos(a), centro[1] + rr * math.sin(a))))
    n = seg + 1
    O0, O1, I0, I1 = 0, n, 2 * n, 3 * n
    for i in range(seg):
        m.face_plana([O0 + i, O0 + i + 1, O1 + i + 1, O1 + i])
        m.face_plana([I1 + i, I1 + i + 1, I0 + i + 1, I0 + i])
        m.face_plana([O0 + i + 1, O0 + i, I0 + i, I0 + i + 1])
        m.face_plana([O1 + i, O1 + i + 1, I1 + i + 1, I1 + i])
    _add(g, nome, mat, m)


def volante(g, nome, centro, eixo, r, mat="aco", manopla=True):
    """Volante de manivela: aro + cubo + 3 raios + manopla, com eixo de rotação 'eixo' (vetor unitário)."""
    ex = eixo
    c0 = tuple(centro[i] - ex[i] * 0.012 for i in range(3))
    c1 = tuple(centro[i] + ex[i] * 0.012 for i in range(3))
    tubo(g, nome + "_Aro", mat, c0, c1, r * 0.82, r, seg=32)
    tronco(g, nome + "_Cubo", mat, c0, tuple(centro[i] + ex[i] * 0.04 for i in range(3)), r * 0.22, seg=20)
    u, w, _ = F.base_ortonormal(ex)
    for k in range(3):
        a = 2 * math.pi * k / 3
        d = tuple(u[i] * math.cos(a) + w[i] * math.sin(a) for i in range(3))
        tronco(g, nome + "_Raio", mat, centro, tuple(centro[i] + d[i] * r * 0.85 for i in range(3)), 0.008, seg=8)
    if manopla:
        p = tuple(centro[i] + u[i] * r * 0.91 for i in range(3))
        tronco(g, nome + "_Manopla", "preto", p, tuple(p[i] + ex[i] * 0.09 for i in range(3)), 0.014, seg=12)


def alavanca(g, nome, base, direcao, comp=0.16, cor_pomo="preto"):
    d = F.norma(direcao)
    ponta = tuple(base[i] + d[i] * comp for i in range(3))
    tronco(g, nome, "aco", base, ponta, 0.009, seg=10)
    tronco(g, nome + "_Pomo", cor_pomo, ponta, tuple(ponta[i] + d[i] * 0.04 for i in range(3)), 0.020, seg=14)


def estrutura(raiz):
    g = raiz.grupo("Torno_Estrutura")
    caixa_lim(g, "Piso_Concreto", "concreto", -2.4, 3.9, -1.7, 1.5, -0.10, 0.0)

    # Pedestais, barramento e guias
    for nome, x0, x1 in (("Pedestal_Cabecote", -1.65, -0.75), ("Pedestal_Central", 0.80, 1.10),
                         ("Pedestal_Traseiro", 2.05, 2.70)):
        caixa_lim(g, nome, "verde_torno", x0, x1, -0.45, 0.45, 0.08, 0.40)
        for x in (x0 + 0.08, x1 - 0.08):
            for y in (-0.37, 0.37):
                tronco(g, "Pe_Nivelador", "cinza_escuro", (x, y, 0.0), (x, y, 0.08), 0.05, seg=12)
    caixa_lim(g, "Barramento", "ferro", -1.60, 2.70, -0.36, 0.36, 0.40, Z_BARRAMENTO - 0.04)
    for y, nome in ((-0.30, "Guia_Prismatica_Frente"), (-0.13, "Guia_Plana_Frente"),
                    (0.13, "Guia_Plana_Tras"), (0.30, "Guia_Prismatica_Tras")):
        caixa_lim(g, nome, "aco", -0.75, 2.70, y - 0.04, y + 0.04, Z_BARRAMENTO - 0.04, Z_BARRAMENTO)
    for x in (-0.3, 0.3, 0.9, 1.5, 2.1):
        caixa_lim(g, "Nervura_Barramento", "ferro", x - 0.03, x + 0.03, -0.36, 0.36, 0.38, 0.40)
    caixa_lim(g, "Bandeja_Cavacos", "cinza_escuro", -0.75, 2.05, -0.58, 0.58, 0.30, 0.33)
    for y in (-0.58, 0.58):
        caixa_lim(g, "Borda_Bandeja", "cinza_escuro", -0.75, 2.05, y - 0.01, y + 0.01, 0.33, 0.40)

    # Cabeçote fixo
    caixa_lim(g, "Cabecote_Fixo", "verde_torno", -1.60, -0.75, -0.45, 0.45, Z_BARRAMENTO, 1.78)
    caixa_lim(g, "Tampa_Cabecote", "verde_torno", -1.58, -0.77, -0.43, 0.43, 1.78, 1.82)
    caixa_lim(g, "Placa_Velocidades", "painel", -1.45, -1.10, -0.452, -0.450, 1.45, 1.70)
    for x, z in ((-1.42, 1.25), (-1.25, 1.25), (-1.08, 1.25), (-1.33, 1.05), (-1.13, 1.05)):
        tronco(g, "Seletor_Velocidade", "cinza_escuro", (x, -0.45, z), (x, -0.48, z), 0.035, seg=16)
        alavanca(g, "Alavanca_Velocidade", (x, -0.48, z), (0, -1, 0.5), 0.10, "laranja")
    tronco(g, "Nariz_Arvore", "aco", (-0.75, 0, H), (X_PLACA - 0.18, 0, H), 0.20, seg=40)
    for z, mat in ((0.95, "verde_luz"), (0.88, "preto")):
        tronco(g, "Botao_Cabecote", mat, (-0.95, -0.45, z), (-0.95, -0.47, z), 0.022, seg=14)
    tronco(g, "Emergencia_Cabecote", "vermelho", (-0.85, -0.45, 0.92), (-0.85, -0.49, 0.92), 0.035, seg=16)

    # Caixa de avanços (Norton) e vara/fuso
    caixa_lim(g, "Caixa_Avancos", "verde_torno", -1.55, -0.85, -0.50, -0.45, 0.42, Z_BARRAMENTO)
    for x in (-1.40, -1.20, -1.00):
        alavanca(g, "Alavanca_Avanco", (x, -0.50, 0.55), (0, -1, 0.3), 0.09)
    for nome, z, r in (("Fuso", 0.58, 0.022), ("Vara", 0.52, 0.018), ("Vara_Comando", 0.47, 0.014)):
        tronco(g, nome, "aco", (-0.85, -0.42, z), (2.62, -0.42, z), r, seg=14)
    caixa_lim(g, "Mancal_Fuso", "verde_torno", 2.60, 2.70, -0.47, -0.37, 0.42, Z_BARRAMENTO)

    # Motor principal, proteção da correia e quadro elétrico
    tronco(g, "Motor_Principal", "verde_torno", (-1.50, 0.66, 0.38), (-0.95, 0.66, 0.38), 0.21, seg=32)
    caixa_lim(g, "Base_Motor", "cinza_escuro", -1.50, -0.95, 0.50, 0.82, 0.0, 0.18)
    caixa_lim(g, "Protecao_Correia", "verde_torno", -1.70, -1.60, -0.35, 0.85, 0.20, 1.62)
    caixa_lim(g, "Quadro_Eletrico", "painel", 2.90, 3.50, -0.15, 0.30, 0.0, 1.90)
    tronco(g, "Chave_Geral", "vermelho", (3.20, -0.15, 1.40), (3.20, -0.19, 1.40), 0.06, seg=20)
    caixa_lim(g, "Chave_Geral_Base", "amarelo_luz", 3.12, 3.28, -0.152, -0.150, 1.32, 1.48)
    varredura(g, "Eletroduto", "preto", F.polilinha_suave([(3.20, 0.30, 0.20), (3.20, 0.62, 0.03),
                                                          (-1.20, 0.62, 0.03), (-1.20, 0.45, 0.30)], 0.15), 0.025)

    # Proteção traseira contra cavacos e luminária
    caixa_lim(g, "Protecao_Traseira", "painel", -0.75, 2.60, 0.50, 0.515, Z_BARRAMENTO, 1.75)
    varredura(g, "Haste_Luminaria", "cinza_escuro", [(-0.95, 0.40, 1.82), (-0.85, 0.20, 2.08), (-0.55, -0.05, 2.10),
                                                      (-0.40, -0.15, 2.00)], 0.015)
    tronco(g, "Luminaria", "amarelo_luz", (-0.40, -0.15, 2.00), (-0.38, -0.17, 1.90), 0.04, 0.09, seg=20)

    # Visor digital (DRO) em braço no cabeçote
    viga(g, "Braco_DRO", "cinza_escuro", (-1.20, -0.45, 1.70), (-1.20, -0.58, 1.70), 0.04, 0.04)
    caixa_lim(g, "DRO", "cinza_escuro", -1.38, -1.02, -0.64, -0.58, 1.55, 1.80)
    caixa_lim(g, "DRO_Tela", "tela", -1.34, -1.06, -0.642, -0.640, 1.64, 1.76)

    # Proteção da placa (aberta para trás) e mangueira de refrigeração
    casca_arco(g, "Protecao_Placa", "amarelo", -0.74, -0.30, 0.62, 0.0, math.pi, (0.0, H),
               giro=(0.62, H, math.radians(-95)))
    viga(g, "Dobradica_Protecao", "cinza_escuro", (-0.74, 0.62, H), (-0.30, 0.62, H), 0.03, 0.03)
    return g


def placa(raiz):
    g = raiz.grupo("Placa_4_Castanhas")
    tronco(g, "Corpo_Placa", "aco", (X_PLACA - 0.18, 0, H), (X_PLACA, 0, H), 0.50, seg=64)
    tronco(g, "Centro_Placa", "cinza_escuro", (X_PLACA, 0, H), (X_PLACA + 0.005, 0, H), 0.10, seg=32)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        t = rad(a + math.pi / 2)                    # direção tangencial
        # Rasgo da castanha e chave de aperto na periferia
        viga(g, "Rasgo_Castanha", "cinza_escuro", em_raio(X_PLACA + 0.002, 0.11, a), em_raio(X_PLACA + 0.002, 0.48, a),
             0.11, 0.004, t)
        viga(g, "Encaixe_Chave", "cinza_escuro", em_raio(X_PLACA - 0.09, 0.49, a), em_raio(X_PLACA - 0.09, 0.505, a),
             0.04, 0.04, t)
        # Castanha escalonada, montada para prender por DENTRO (abre contra o furo)
        viga(g, "Castanha_Base", "aco", em_raio(X_PLACA + 0.04, 0.13, a), em_raio(X_PLACA + 0.04, 0.30, a),
             0.09, 0.08, t)
        viga(g, "Castanha_Degrau", "aco", em_raio(X_PLACA + 0.11, 0.155, a), em_raio(X_PLACA + 0.11, 0.225, a),
             0.09, 0.06, t)
    return g


def peca(raiz):
    """Bucha bruta presa por dentro; primeiro passe externo feito na ponta livre."""
    g = raiz.grupo("Peca_Bucha")
    x0, x1, x_passe = X_PLACA + 0.08, X_PLACA + 0.29, X_PLACA + 0.17
    tubo(g, "Bucha_Bruta_Lado_Placa", "peca_bruta", (x0, 0, H), (x_passe, 0, H), 0.225, 0.329, seg=96)
    tubo(g, "Bucha_Torneada_Ponta", "aco", (x_passe, 0, H), (x1, 0, H), 0.225, 0.319, seg=96)
    return g


def carro(raiz):
    """Carro longitudinal, avental, carro transversal, carro superior e porta-ferramenta."""
    g = raiz.grupo("Carro")
    xs0, xs1 = -0.30, 0.40
    caixa_lim(g, "Carro_Longitudinal", "ferro", xs0, xs1, -0.42, 0.42, Z_BARRAMENTO, 0.74)
    for y in (-0.42, 0.42):
        caixa_lim(g, "Asa_Carro", "ferro", xs0 - 0.10, xs1 + 0.10, y - 0.05 if y < 0 else y, y if y < 0 else y + 0.05,
                  Z_BARRAMENTO - 0.03, 0.72)
    caixa_lim(g, "Avental", "verde_torno", xs0 + 0.05, xs1 - 0.05, -0.56, -0.38, 0.36, 0.72)
    volante(g, "Volante_Carro", (0.25, -0.58, 0.52), (0, -1, 0), 0.13)
    alavanca(g, "Alavanca_Avanco_Automatico", (0.00, -0.56, 0.62), (0, -1, 0.4), 0.10, "laranja")
    alavanca(g, "Alavanca_Porca_Bipartida", (-0.15, -0.56, 0.45), (0, -1, -0.3), 0.10)
    alavanca(g, "Alavanca_Partida", (-0.20, -0.56, 0.66), (0, -1, 0.8), 0.14, "vermelho")
    tronco(g, "Emergencia_Avental", "vermelho", (0.30, -0.56, 0.68), (0.30, -0.60, 0.68), 0.03, seg=16)

    caixa_lim(g, "Carro_Transversal", "ferro", -0.20, 0.20, -0.48, 0.36, 0.74, 0.82)
    volante(g, "Volante_Transversal", (0.10, -0.52, 0.78), (0, -1, 0), 0.09)
    tronco(g, "Anel_Graduado_Transversal", "aco", (0.10, -0.48, 0.78), (0.10, -0.51, 0.78), 0.045, seg=24)
    tronco(g, "Base_Giratoria", "ferro", (-0.20, -0.46, 0.82), (-0.20, -0.46, 0.84), 0.17, seg=32)
    caixa_lim(g, "Carro_Superior", "ferro", -0.40, 0.00, -0.62, -0.30, 0.84, 0.91)
    volante(g, "Volante_Superior", (0.05, -0.46, 0.875), (1, 0, 0), 0.06)

    # Porta-ferramenta quadrado (castelo) e ferramenta tocando o diâmetro externo
    x_ferr = X_PLACA + 0.17
    caixa_lim(g, "Porta_Ferramenta", "aco", x_ferr - 0.08, x_ferr + 0.08, -0.64, -0.46, 0.91, H + 0.04)
    for dx in (-0.045, 0.0, 0.045):
        tronco(g, "Parafuso_Porta_Ferramenta", "cinza_escuro", (x_ferr + dx, -0.55, H + 0.04),
               (x_ferr + dx, -0.55, H + 0.09), 0.012, seg=10)
    alavanca(g, "Alavanca_Porta_Ferramenta", (x_ferr, -0.55, H + 0.09), (0.3, -1, 0.2), 0.12)
    caixa_lim(g, "Calco_Ferramenta", "cinza_escuro", x_ferr - 0.02, x_ferr + 0.03, -0.50, -0.34, H - 0.065, H - 0.04)
    caixa_lim(g, "Ferramenta_Cabo", "cinza_escuro", x_ferr - 0.02, x_ferr + 0.03, -0.50, -0.335, H - 0.04, H)
    caixa_lim(g, "Ferramenta_Inserto", "amarelo_luz", x_ferr - 0.02, x_ferr + 0.005, -0.335, -0.320, H - 0.012, H)
    return g


def cabecote_movel(raiz):
    g = raiz.grupo("Cabecote_Movel")
    xt = 2.10
    caixa_lim(g, "Base_Cabecote_Movel", "ferro", xt - 0.28, xt + 0.28, -0.40, 0.40, Z_BARRAMENTO, 0.80)
    caixa_lim(g, "Corpo_Cabecote_Movel", "verde_torno", xt - 0.24, xt + 0.22, -0.27, 0.27, 0.80, H + 0.15)
    tronco(g, "Corpo_Mangote", "verde_torno", (xt - 0.24, 0, H), (xt + 0.22, 0, H), 0.16, seg=32)
    tronco(g, "Mangote", "aco", (xt - 0.50, 0, H), (xt - 0.24, 0, H), 0.075, seg=24)
    tronco(g, "Ponta_Rotativa_Corpo", "cinza_escuro", (xt - 0.58, 0, H), (xt - 0.50, 0, H), 0.07, seg=24)
    tronco(g, "Ponta_Rotativa", "aco", (xt - 0.66, 0, H), (xt - 0.58, 0, H), 0.005, 0.05, seg=24)
    volante(g, "Volante_Cabecote_Movel", (xt + 0.26, 0, H), (1, 0, 0), 0.16)
    alavanca(g, "Trava_Mangote", (xt - 0.15, -0.16, H + 0.10), (0, -1, 0.6), 0.10)
    alavanca(g, "Trava_Cabecote_Movel", (xt + 0.15, -0.40, 0.75), (0, -1, 0.2), 0.12)
    return g


def montar():
    _ids.clear()
    raiz = Grupo("Torno_Mecanico_Buchas")
    estrutura(raiz)
    placa(raiz)
    peca(raiz)
    carro(raiz)
    cabecote_movel(raiz)
    # Mangueira de refrigeração (fixa na proteção traseira, bico na ferramenta)
    g = raiz.filhos[0]
    xf = X_PLACA + 0.17
    varredura(g, "Mangueira_Refrigeracao", "laranja",
              F.bezier((xf + 0.25, 0.50, 1.70), (xf + 0.20, 0.10, 1.95), (xf + 0.05, -0.45, 1.60),
                       (xf + 0.01, -0.36, H + 0.05), 24), 0.012, seg=10)
    return raiz


if __name__ == "__main__":
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "torno_mecanico_buchas.dae")
    raiz = montar()
    with open(destino, "w", encoding="utf-8") as f:
        f.write(gerar(raiz))
    print(f"{contar(raiz)} peças gravadas em {destino}")
