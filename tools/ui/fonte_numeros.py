#!/usr/bin/env python3
"""Redesenha o 2 e o 5 da fonte do jogo (PixelifySans): nos tamanhos pequenos o 2
parecia um 8 e o 5 parecia um 9.

Cada ponto novo pega o x e o y de pontos que já existem na fonte, e com eles a
variação do negrito. Licença OFL sem nome reservado: pode alterar e manter o nome.
Precisa de fontTools (pip install fonttools).
Uso: python3 tools/ui/fonte_numeros.py original.ttf saida.ttf
"""
import sys
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.iup import iup_delta

# número -> (de qual desenho vêm os pontos, pontos na ordem). (x, y) = ponto de
# lá; ((x, y), (x, y)) = o x do primeiro com o y do segundo.
NOVOS = {
    # sem o gancho de baixo: a base é uma barra reta
    "two": ("two", [((60, 78), (151, -12)), (60, 270), (151, 270), (151, 359), (423, 359), (423, 530), (161, 530),
        (161, 440), (60, 440), (60, 540), (151, 540), (151, 631), (433, 631), (433, 540), (525, 540), (525, 350),
        (433, 350), (433, 260), (161, 260), (161, 88), ((525, 179), (423, 88)), ((525, 179), (151, -12))]),
    # barriga do 3, topo e base retos, coluna à esquerda
    "five": ("three", [((60, 78), (151, -12)), ((60, 78), (423, 88)), (423, 88), (423, 260),
        ((60, 179), (423, 260)), ((60, 179), (433, 631)), ((525, 540), (433, 631)), ((525, 540), (423, 530)),
        (161, 530), ((161, 530), (423, 359)), ((433, 350), (423, 359)), (433, 270), (525, 270), (525, 78),
        (433, 78), (433, -12)]),
}

f = TTFont(sys.argv[1])
glyf, gvar = f["glyf"], f["gvar"].variations
feitos = {}
for nome, (molde, pontos) in NOVOS.items():
    co, fim, _ = glyf[molde].getCoordinates(glyf)
    co = list(co)
    onde = {p: k for k, p in enumerate(co)}
    pares = [(onde[p[0]], onde[p[1]]) if isinstance(p[0], tuple) else (onde[p], onde[p]) for p in pontos]
    margens = list(glyf._getPhantomPoints(molde, f["hmtx"].metrics))
    pen = TTGlyphPen(None)
    for n, (x, y) in enumerate(pares):
        (pen.lineTo if n else pen.moveTo)((co[x][0], co[y][1]))
    pen.closePath()
    var = []
    for de, para in zip(gvar[molde], gvar[nome], strict=True):
        cheio = iup_delta(de.coordinates, co + margens, list(fim))
        var.append([(round(cheio[x][0]), round(cheio[y][1])) for x, y in pares] + para.coordinates[-4:])
    feitos[nome] = (pen.glyph(), var)
for nome, (desenho, var) in feitos.items():
    glyf[nome] = desenho
    desenho.recalcBounds(glyf)
    for v, c in zip(gvar[nome], var):
        v.coordinates = c
f.save(sys.argv[2])
