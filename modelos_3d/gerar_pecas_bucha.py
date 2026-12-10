"""Gera as peças da bucha centrifugada em COLLADA (.dae), um arquivo por peça.

Uso:  python3 gerar_pecas_bucha.py  -> cria na pasta pecas/:
        bucha_bruta_658x450x210.dae           bucha como sai da centrífuga
        bucha_limpa_638x500x200_cortes.dae    bucha usinada, linhas vermelhas = cortes
        peca_633x500x101.dae                  peça final (1 por bucha)
        peca_638x500x41.dae                   peça final (2 por bucha)
        pecas_finais_conjunto.dae             as 3 peças finais empilhadas (vista explodida)

Unidades em metros (o arquivo declara meter), eixo Z para cima, cada peça centrada na
origem com a face inferior em Z = 0. Medidas: Ø externo x Ø interno x altura, em mm.

Premissas (ajuste abaixo se necessário):
  * Altura da bucha limpa = 200 mm (5 mm faceados de cada lado da bruta).
  * Corte de serra (kerf) = 5 mm. 101 + 5 + 41 + 5 + 41 = 193 mm,
    sobrando 7 mm (3,5 mm em cima e embaixo) para o acabamento das faces.
"""
import os

import gerar_forno_inducao as F
from gerar_forno_inducao import Grupo, tubo, gerar, contar, _ids

F.MATERIAIS.setdefault("peca_bruta", ((0.30, 0.30, 0.32), None, 0.35))
F.MATERIAIS.setdefault("peca_azul", ((0.15, 0.45, 0.80), None, 0.55))
F.MATERIAIS.setdefault("peca_verde", ((0.42, 0.62, 0.12), None, 0.55))
F.MATERIAIS.setdefault("linha_corte", ((0.90, 0.10, 0.10), (0.45, 0.02, 0.02), 0.20))

# Mais precisão que os modelos de máquinas (6 casas em metros = 0,001 mm)
def _fmt6(nums):
    def um(n):
        t = f"{n:.6f}".rstrip("0").rstrip(".")
        return "0" if t in ("", "-0") else t
    return " ".join(um(n) for n in nums)


F.fmt = _fmt6

MM = 0.001
SEG = 128

BRUTA = (658, 450, 210)
LIMPA = (638, 500, 200)
KERF = 5
PECAS = [("peca_633x500x101", (633, 500, 101), "peca_azul", 1),
         ("peca_638x500x41", (638, 500, 41), "peca_verde", 2)]


def anel(g, nome, mat, de, di, h, z0=0.0):
    tubo(g, nome, mat, (0, 0, z0 * MM), (0, 0, (z0 + h) * MM), di / 2 * MM, de / 2 * MM, seg=SEG)


def posicoes_corte():
    """Planos de corte (centro do kerf, mm a partir da base da bucha limpa)."""
    alturas = [101, 41, 41]                      # de baixo para cima, como na imagem
    sobra = LIMPA[2] - sum(alturas) - KERF * (len(alturas) - 1)
    z = sobra / 2
    cortes = []
    for h in alturas[:-1]:
        z += h
        cortes.append(z + KERF / 2)
        z += KERF
    return cortes, sobra


def bucha_bruta():
    _ids.clear()
    g = Grupo("Bucha_Bruta_658x450x210")
    anel(g, "Bucha_Bruta", "peca_bruta", *BRUTA)
    return g


def bucha_limpa():
    _ids.clear()
    g = Grupo("Bucha_Limpa_638x500x200")
    de, di, h = LIMPA
    anel(g, "Bucha_Limpa", "aco", de, di, h)
    cortes, _ = posicoes_corte()
    faixa = 1.5        # mm de altura da linha desenhada
    for i, z in enumerate(cortes, 1):
        anel(g, f"Linha_Corte_{i}_Externa", "linha_corte", de + 1.0, de - 0.2, faixa, z - faixa / 2)
        anel(g, f"Linha_Corte_{i}_Interna", "linha_corte", di + 0.2, di - 1.0, faixa, z - faixa / 2)
    return g


def peca(nome, dims, mat):
    _ids.clear()
    g = Grupo(nome.capitalize())
    anel(g, nome.capitalize() + "_Corpo", mat, *dims)
    return g


def conjunto(folga=40):
    """Peças finais empilhadas com folga entre elas (mm), na ordem da imagem."""
    _ids.clear()
    g = Grupo("Pecas_Finais_Conjunto")
    z = 0
    ordem = [PECAS[0], PECAS[1], PECAS[1]]
    for i, (nome, dims, mat, _) in enumerate(ordem, 1):
        anel(g, f"{nome.capitalize()}_{i}", mat, *dims, z0=z)
        z += dims[2] + folga
    return g


if __name__ == "__main__":
    pasta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pecas")
    os.makedirs(pasta, exist_ok=True)
    arquivos = [("bucha_bruta_658x450x210.dae", bucha_bruta()),
                ("bucha_limpa_638x500x200_cortes.dae", bucha_limpa())]
    arquivos += [(f"{n}.dae", peca(n, d, m)) for n, d, m, _ in PECAS]
    arquivos.append(("pecas_finais_conjunto.dae", conjunto()))
    for nome, raiz in arquivos:
        with open(os.path.join(pasta, nome), "w", encoding="utf-8") as f:
            f.write(gerar(raiz))
        print(f"{contar(raiz):2d} peça(s) -> pecas/{nome}")
    cortes, sobra = posicoes_corte()
    print("planos de corte (mm da base):", [round(c, 1) for c in cortes], "| sobremetal total:", sobra, "mm")
