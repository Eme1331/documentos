"""Gera um modelo 3D de um torno mecânico no formato COLLADA (.dae).

Uso:  python3 gerar_torno.py  -> cria torno_mecanico.dae nesta pasta.
Unidades em metros, eixo Z para cima. Sem dependências externas.
"""
import math
import os

# ---------------------------------------------------------------- materiais
MATERIAIS = {
    "verde":    (0.18, 0.42, 0.30),   # pintura da máquina
    "cinza":    (0.35, 0.36, 0.38),   # ferro fundido / base
    "aco":      (0.75, 0.76, 0.78),   # partes usinadas
    "preto":    (0.08, 0.08, 0.08),   # manípulos, motor
    "laranja":  (0.95, 0.45, 0.05),   # botões / avisos
    "latao":    (0.80, 0.62, 0.25),   # peça sendo torneada
}

pecas = []  # (nome, material, vertices, faces)


def caixa(nome, mat, cx, cy, cz, sx, sy, sz):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    v = [(cx + dx * hx, cy + dy * hy, cz + dz * hz)
         for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    # índices: (x,y,z) -> 4*x + 2*y + z, com 0 = negativo, 1 = positivo
    f = [(0, 1, 3, 2), (4, 6, 7, 5),   # -x, +x
         (0, 4, 5, 1), (2, 3, 7, 6),   # -y, +y
         (0, 2, 6, 4), (1, 5, 7, 3)]   # -z, +z
    pecas.append((nome, mat, v, f))


def cilindro(nome, mat, cx, cy, cz, raio, comp, eixo="x", seg=32):
    v = []
    for lado in (-1, 1):
        for i in range(seg):
            a = 2 * math.pi * i / seg
            u, w, h = raio * math.cos(a), raio * math.sin(a), lado * comp / 2
            if eixo == "x":
                p = (cx + h, cy + u, cz + w)
            elif eixo == "y":
                p = (cx + w, cy + h, cz + u)
            else:
                p = (cx + u, cy + w, cz + h)
            v.append(p)
    f = []
    for i in range(seg):
        j = (i + 1) % seg
        f.append((i, j, seg + j, seg + i))
    f.append(tuple(range(seg - 1, -1, -1)))          # tampa inicial
    f.append(tuple(range(seg, 2 * seg)))             # tampa final
    pecas.append((nome, mat, v, f))


# ---------------------------------------------------------------- modelo
# Pés / gabinetes
caixa("Gabinete_Esquerdo", "verde", -0.55, 0, 0.40, 0.45, 0.45, 0.80)
caixa("Gabinete_Direito",  "verde",  0.75, 0, 0.40, 0.35, 0.45, 0.80)
caixa("Bandeja_Cavacos",   "cinza",  0.10, 0, 0.82, 1.80, 0.60, 0.04)

# Barramento e guias
caixa("Barramento", "cinza", 0.10, 0, 0.94, 1.70, 0.32, 0.20)
caixa("Guia_Frontal",  "aco", 0.10, -0.12, 1.055, 1.70, 0.04, 0.03)
caixa("Guia_Traseira", "aco", 0.10,  0.12, 1.055, 1.70, 0.04, 0.03)

# Cabeçote fixo
caixa("Cabecote_Fixo", "verde", -0.55, 0, 1.25, 0.45, 0.40, 0.40)
caixa("Painel_Cambio", "cinza", -0.55, -0.205, 1.25, 0.35, 0.01, 0.28)
for i, (x, z) in enumerate([(-0.65, 1.32), (-0.45, 1.32), (-0.55, 1.18)]):
    cilindro(f"Alavanca_Cambio_{i+1}", "preto", x, -0.25, z, 0.012, 0.08, "y", 16)
    cilindro(f"Pomo_Cambio_{i+1}", "laranja", x, -0.30, z, 0.022, 0.03, "y", 16)

# Placa (castanhas) e eixo-árvore
cilindro("Eixo_Arvore", "aco", -0.30, 0, 1.25, 0.05, 0.08, "x")
cilindro("Placa", "aco", -0.22, 0, 1.25, 0.12, 0.08, "x", 48)
for i in range(3):
    a = 2 * math.pi * i / 3 + math.pi / 2
    caixa(f"Castanha_{i+1}", "cinza", -0.165,
          0.07 * math.cos(a), 1.25 + 0.07 * math.sin(a), 0.04, 0.035, 0.035)

# Peça sendo usinada
cilindro("Peca_Trabalho", "latao", 0.10, 0, 1.25, 0.03, 0.55, "x")

# Cabeçote móvel
caixa("Base_Cabecote_Movel", "cinza", 0.65, 0, 1.10, 0.25, 0.30, 0.06)
caixa("Cabecote_Movel", "verde", 0.65, 0, 1.20, 0.22, 0.22, 0.18)
cilindro("Mangote", "aco", 0.48, 0, 1.25, 0.035, 0.14, "x")
cilindro("Contraponta", "aco", 0.395, 0, 1.25, 0.015, 0.03, "x", 16)
cilindro("Volante_Cabecote_Movel", "aco", 0.79, 0, 1.25, 0.07, 0.02, "x")
cilindro("Manipulo_Cabecote_Movel", "preto", 0.83, 0, 1.30, 0.01, 0.06, "x", 12)

# Carro principal (avental, transversal, porta-ferramenta)
caixa("Carro_Longitudinal", "cinza", 0.15, 0, 1.09, 0.28, 0.42, 0.04)
caixa("Avental", "verde", 0.15, -0.24, 0.98, 0.30, 0.08, 0.22)
cilindro("Volante_Avental", "aco", 0.08, -0.30, 0.98, 0.07, 0.02, "y")
cilindro("Manipulo_Avental", "preto", 0.08, -0.33, 1.03, 0.01, 0.05, "y", 12)
caixa("Carro_Transversal", "cinza", 0.15, -0.02, 1.13, 0.18, 0.30, 0.04)
caixa("Carro_Superior", "cinza", 0.15, -0.06, 1.17, 0.12, 0.16, 0.04)
caixa("Porta_Ferramenta", "aco", 0.15, -0.07, 1.22, 0.08, 0.08, 0.07)
caixa("Ferramenta_Corte", "preto", 0.15, -0.0, 1.235, 0.015, 0.12, 0.015)
cilindro("Volante_Transversal", "aco", 0.15, -0.20, 1.13, 0.045, 0.015, "y")

# Fuso e vara
cilindro("Fuso", "aco", 0.10, -0.15, 0.90, 0.012, 1.60, "x", 16)
cilindro("Vara", "aco", 0.10, -0.15, 0.86, 0.010, 1.60, "x", 16)

# Motor e proteção da correia
cilindro("Motor", "preto", -0.55, 0.10, 0.45, 0.12, 0.30, "x")
caixa("Protecao_Correia", "verde", -0.79, 0, 1.00, 0.04, 0.40, 0.70)

# Painel elétrico
caixa("Caixa_Eletrica", "cinza", -0.55, -0.23, 0.60, 0.25, 0.02, 0.30)
cilindro("Botao_Emergencia", "laranja", -0.55, -0.255, 0.68, 0.03, 0.03, "y")
cilindro("Botao_Liga", "verde", -0.60, -0.250, 0.56, 0.015, 0.02, "y", 16)
cilindro("Botao_Desliga", "preto", -0.50, -0.250, 0.56, 0.015, 0.02, "y", 16)


# ---------------------------------------------------------------- normais
def normal(v, face):
    # Newell: robusto para polígonos planos
    nx = ny = nz = 0.0
    for i in range(len(face)):
        a, b = v[face[i]], v[face[(i + 1) % len(face)]]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    m = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    return nx / m, ny / m, nz / m


# ---------------------------------------------------------------- COLLADA
def fmt(nums):
    return " ".join(f"{n:.5f}".rstrip("0").rstrip(".") or "0" for n in nums)


def gerar():
    out = ['<?xml version="1.0" encoding="utf-8"?>',
           '<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">',
           '  <asset>',
           '    <contributor><authoring_tool>gerar_torno.py</authoring_tool></contributor>',
           '    <created>2026-12-10T00:00:00</created>',
           '    <modified>2026-12-10T00:00:00</modified>',
           '    <unit name="meter" meter="1"/>',
           '    <up_axis>Z_UP</up_axis>',
           '  </asset>']

    out.append('  <library_effects>')
    for m, (r, g, b) in MATERIAIS.items():
        brilho = 60 if m in ("aco", "latao") else 15
        spec = 0.6 if m in ("aco", "latao") else 0.15
        out += [f'    <effect id="{m}-fx"><profile_COMMON><technique sid="common"><phong>',
                f'      <diffuse><color>{r} {g} {b} 1</color></diffuse>',
                f'      <specular><color>{spec} {spec} {spec} 1</color></specular>',
                f'      <shininess><float>{brilho}</float></shininess>',
                '    </phong></technique></profile_COMMON></effect>']
    out.append('  </library_effects>')

    out.append('  <library_materials>')
    for m in MATERIAIS:
        out.append(f'    <material id="{m}-mat" name="{m}"><instance_effect url="#{m}-fx"/></material>')
    out.append('  </library_materials>')

    out.append('  <library_geometries>')
    for nome, mat, v, faces in pecas:
        gid = f"{nome}-geom"
        normais = [normal(v, f) for f in faces]
        pos = [c for p in v for c in p]
        nor = [c for n in normais for c in n]
        vcount = " ".join(str(len(f)) for f in faces)
        p = " ".join(f"{vi} {fi}" for fi, f in enumerate(faces) for vi in f)
        out += [f'    <geometry id="{gid}" name="{nome}"><mesh>',
                f'      <source id="{gid}-pos"><float_array id="{gid}-pos-arr" count="{len(pos)}">{fmt(pos)}</float_array>',
                f'        <technique_common><accessor source="#{gid}-pos-arr" count="{len(v)}" stride="3">'
                '<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/>'
                '</accessor></technique_common></source>',
                f'      <source id="{gid}-nor"><float_array id="{gid}-nor-arr" count="{len(nor)}">{fmt(nor)}</float_array>',
                f'        <technique_common><accessor source="#{gid}-nor-arr" count="{len(normais)}" stride="3">'
                '<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/>'
                '</accessor></technique_common></source>',
                f'      <vertices id="{gid}-vtx"><input semantic="POSITION" source="#{gid}-pos"/></vertices>',
                f'      <polylist material="{mat}" count="{len(faces)}">',
                f'        <input semantic="VERTEX" source="#{gid}-vtx" offset="0"/>',
                f'        <input semantic="NORMAL" source="#{gid}-nor" offset="1"/>',
                f'        <vcount>{vcount}</vcount>',
                f'        <p>{p}</p>',
                '      </polylist>',
                '    </mesh></geometry>']
    out.append('  </library_geometries>')

    out += ['  <library_visual_scenes>',
            '    <visual_scene id="Cena" name="Torno_Mecanico">',
            '      <node id="Torno_Mecanico" name="Torno_Mecanico">']
    for nome, mat, _, _ in pecas:
        out += [f'        <node id="{nome}" name="{nome}">',
                f'          <instance_geometry url="#{nome}-geom"><bind_material><technique_common>',
                f'            <instance_material symbol="{mat}" target="#{mat}-mat"/>',
                '          </technique_common></bind_material></instance_geometry>',
                '        </node>']
    out += ['      </node>', '    </visual_scene>', '  </library_visual_scenes>',
            '  <scene><instance_visual_scene url="#Cena"/></scene>',
            '</COLLADA>']
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "torno_mecanico.dae")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(gerar())
    print(f"{len(pecas)} peças gravadas em {destino}")
