import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import etiqueta_saipos as E


def _tinta_do_corpo(img):
    """Pixels brancos (letra) no corpo da etiqueta de mesa, a direita do QR."""
    w, h = img.size
    px = img.convert("L").load()
    return sum(1 for x in range(120, w) for y in range(int(h * 0.3), h) if px[x, y] > 128)


def _unica(itens):
    (di, qr), = E.etiquetas_mesa_unidades(E.mesa_display_do_mana(itens))
    return di, qr


class PoteDipMesa(unittest.TestCase):
    def test_pote_dip_sai_em_letra_grande(self):
        # mesa 49 real (16/12 21:49): pote de chocolate ao leite 2/4.
        # Numa linha so (v263) a letra do corpo dava ~2.300 pixels; em duas linhas (v264) ~9.500.
        di, qr = _unica([{"qty": 1, "nome": "Pote Dip Chocolate ao Leite", "tipo": "dip",
                          "etiqueta_n": [2], "etiqueta_de": 4, "etiqueta_tokens": ["EQADA2166C21"]}])
        img = E.gerar_etiqueta_mesa("49", di, 2, 4, nome_conta="MARLISE", hora="21:49", qr=qr)
        self.assertGreater(_tinta_do_corpo(img), 6000)

    def test_pizza_continua_igual(self):
        di, qr = _unica([{"qty": 1, "nome": "Pizza Grande", "tipo": "caixa_salgada",
                          "sabores": ["1/2 Calabresa", "1/2 Frango"], "etiqueta_n": [1], "etiqueta_de": 2,
                          "etiqueta_qr": "EQD18940619A"}])
        self.assertEqual(E._mesa_nome_produto(di[0]), "PIZZA GRANDE")
        self.assertTrue(E.gerar_etiqueta_mesa("1", di, 1, 2, nome_conta="LUCAS", hora="13:59", qr=qr).size[0])


if __name__ == "__main__":
    unittest.main()
