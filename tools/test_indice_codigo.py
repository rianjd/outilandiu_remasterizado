"""Teste de tools/indice_codigo.py: python tools/test_indice_codigo.py (sai com 1 se falhar)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import indice_codigo as ic

EXEMPLO = '''## Mãe de exemplo: faz coisas.
extends Node
class_name Exemplo

signal acabou(quem: String)
signal simples

const X := 1

# Calcula o dano total de um golpe
# em partes do ataque
static func dano_total(e: Dictionary) -> float:
\treturn 1.0

func _ready() -> void:
\tpass

func longa(a: int,
\t\tb := "x # nao",   # comentário ao lado
\t\tc: Array = []) -> bool:   # fecha aqui
\tvar f := func(x): return x
\tif a:
\t\treturn true
\t# comentário solto dentro
\treturn false

func uma_linha(): return 1

class Interna extends RefCounted:
\tvar v := 0
\t# Soma de dentro
\tfunc soma(n: int) -> int:
\t\tv += n
\t\tv += 1
\t\treturn v
\tfunc outra() -> void:
\t\tpass

func depois() -> void:
\tpass
'''


class T(unittest.TestCase):
    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.f = d / "Exemplo.gd"
        self.f.write_bytes(EXEMPLO.replace("\n", "\r\n").encode("utf-8"))   # fim de linha do Windows
        self.a = ic.analisa(self.f, "scripts/x/Exemplo.gd")
        self.por = {f[2]: f for f in self.a["funcs"]}

    def test_arquivo(self):
        self.assertEqual(self.a["classe"], "Exemplo")
        self.assertTrue(self.a["desc"].startswith("Mãe de exemplo"))
        self.assertEqual(self.a["sinais"], ["acabou(quem: String)", "simples"])

    def test_estatica_e_comentario_em_cima(self):
        ini, fim, _, assin, com = self.por["dano_total"]
        self.assertEqual((ini, fim), (12, 13))
        self.assertTrue(assin.startswith("static dano_total"))
        self.assertEqual(com, "Calcula o dano total de um golpe em partes do ataque")

    def test_assinatura_em_varias_linhas_e_comentario_ao_lado(self):
        ini, fim, _, assin, com = self.por["longa"]
        self.assertEqual((ini, fim), (18, 25))
        self.assertIn("c: Array = []) -> bool", assin)
        self.assertEqual(com, "comentário ao lado fecha aqui")

    def test_lambda_nao_e_funcao_e_uma_linha(self):
        self.assertNotIn("", self.por)
        i, f, *_ = self.por["uma_linha"]
        self.assertEqual(i, f)

    def test_classe_interna(self):
        self.assertIn("Interna.soma", self.por)
        self.assertEqual(self.por["Interna.soma"][4], "Soma de dentro")
        self.assertEqual(self.por["Interna.soma"][:2], (32, 35))
        self.assertIn("depois", self.por)           # volta ao nível de cima

    def test_triviais_juntas(self):
        linhas = ic.linhas_arquivo(self.a)
        triv = [l for l in linhas if l.startswith("- curtas")][0]
        self.assertIn("_ready:", triv)
        self.assertIn("Interna.outra:", triv)
        self.assertFalse(any("_ready(" in l for l in linhas))

    def test_busca_acentos_camel_e_sinonimo(self):
        r = ic.busca([self.a], ["Dano", "Total"])
        self.assertTrue(r[0].startswith("scripts/x/Exemplo.gd:12 dano_total"))
        r = ic.busca([self.a], ["onde", "soma", "Interna"])
        self.assertTrue(r[0].startswith("scripts/x/Exemplo.gd:32"))
        self.assertEqual(ic.busca([self.a], ["zzzxyz"]), [])

    def test_ordem_e_arquivos_dentro_do_limite(self):
        an = ic.tudo()
        a = ic.monta(an)
        self.assertEqual(a, ic.monta(an))
        for nm, t in a.items():
            if nm.startswith("scripts_") or nm.startswith("scenes_"):
                self.assertLessEqual(len(t.encode()), ic.LIMITE_ARQ + 400, nm)
        self.assertLess(len(a["README.md"].encode()), 4000)
        self.assertNotIn("\r", "".join(a.values()))

    def test_indice_do_repositorio_em_dia(self):
        self.assertEqual(ic.sincroniza(ic.monta(ic.tudo()), False), [])


if __name__ == "__main__":
    unittest.main()
