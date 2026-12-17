"""v263: duas pizzas do salao no mesmo envio = duas comandas seguidas na .24.
Caso real 17/12/2026 mesa 1: saiu so a 2/2; a 1/2 saiu em branco. A porta 9100 era aberta
(teste de vida) logo depois do envio anterior. Aqui a Elgin falsa estraga o trabalho em curso
se alguem abrir a 9100 antes de ela terminar."""
import importlib.util, pathlib, sys, time, unittest
from unittest.mock import patch, MagicMock

ARQ = pathlib.Path(__file__).resolve().parents[1] / "etiqueta_saipos.py"
SPEC = importlib.util.spec_from_file_location("etiqueta_saipos_duas", ARQ)
MOD = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MOD)

COMANDAS = [
    {"comanda_id": "b15c2fb4-fe7f-4d8b-a8b0-651c0d5a03bc", "cliente_nome": "Mesa 1 · Lucas Menezes", "pizza_seq": 1, "pizza_total": 2,
     "received_at": "2026-12-17T16:59:07+00:00",
     "items": [{"qty": 1, "nome": "Pizza Grande", "tipo": "caixa_salgada", "sabores": ["1/2 Carne Seca", "1/2 Frango com Cheddar"],
                "etiqueta_n": [1], "etiqueta_de": 2, "etiqueta_qr": "EQF6B056EF0E"}]},
    {"comanda_id": "79060219-394a-4df3-be75-4e5c63e69a67", "cliente_nome": "Mesa 1 · Lucas Menezes", "pizza_seq": 2, "pizza_total": 2,
     "received_at": "2026-12-17T16:59:07+00:00",
     "items": [{"qty": 1, "nome": "Pizza Grande", "tipo": "caixa_salgada", "sabores": ["1/2 Camarão", "1/2 Catuperu"],
                "etiqueta_n": [2], "etiqueta_de": 2, "etiqueta_qr": "EQB81BFA609B"}]},
]


class ElginFalsa:
    """Recebe trabalhos; se a 9100 for aberta enquanto um trabalho ainda esta sendo impresso, ele sai em branco."""
    TEMPO_IMPRESSAO = 1.0
    def __init__(self, relogio): self.relogio, self.papel, self.em_curso = relogio, [], None
    def receber(self, nome):
        self._fecha(); self.em_curso = (nome, self.relogio[0])
    def abrir_9100(self):
        if self.em_curso and self.relogio[0] - self.em_curso[1] < self.TEMPO_IMPRESSAO:
            self.papel.append("EM BRANCO"); self.em_curso = None
    def _fecha(self):
        if self.em_curso: self.papel.append(self.em_curso[0]); self.em_curso = None
    def fim(self): self._fecha(); return self.papel


class DuasSeguidas(unittest.TestCase):
    def setUp(self):
        self.rel = [1000.0]
        self.elgin = ElginFalsa(self.rel)
        getattr(MOD, "_ultimo_envio_ip", {}).clear(); MOD._vida_ip.clear()
        self.desenhos = []

    def _rodar(self):
        rel, elgin = self.rel, self.elgin
        def dormir(s): rel[0] += s
        class Sock:
            def __enter__(s): return s
            def __exit__(s, *a): return False
        def conectar(addr, timeout=None):
            elgin.abrir_9100(); return Sock()
        ui = MagicMock(); dc = ui.CreateDC.return_value
        dc.GetDeviceCaps.side_effect = lambda *_: 0
        atual = {}
        dc.EndDoc.side_effect = lambda: elgin.receber(atual["n"])
        orig_gerar = MOD.gerar_etiqueta_mesa
        def gerar(mesa, display_i, idx, tot, **kw):
            atual["n"] = f"{idx}/{tot}"; return orig_gerar(mesa, display_i, idx, tot, **kw)
        def rpc(nome, body=None, timeout=8):
            rel[0] += 0.3
            return {"token": "t", "enviadas": 0} if nome == "etiqueta_mesa_reservar_v2" else True
        wp = MagicMock(); wp.EnumJobs.return_value = []
        import socket
        with patch.dict(sys.modules, {'win32ui': ui, 'win32gui': MagicMock(), 'win32con': MagicMock(), 'win32print': wp}), \
             patch.object(MOD.time, 'sleep', dormir), patch.object(MOD.time, 'time', lambda: rel[0]), \
             patch.object(socket, 'create_connection', conectar), patch.object(MOD, '_mana_rpc', rpc), \
             patch.object(MOD, '_devmode_papel', return_value=None), patch.object(MOD, '_nome_por_ip', return_value='IP 192.168.1.24'), \
             patch.object(MOD, 'gerar_etiqueta_mesa', gerar), patch.object(MOD, 'sofia_evento'):
            from PIL import ImageWin
            with patch.object(ImageWin, 'Dib'):
                self.assertTrue(MOD.mesa_processar_pendentes(COMANDAS, 'PC-TESTE'))
        return elgin.fim()

    def test_as_duas_saem_impressas(self):
        self.assertEqual(self._rodar(), ["1/2", "2/2"])

    def test_teste_de_vida_volta_a_abrir_9100_depois_da_janela(self):
        MOD._ultimo_envio_ip["192.168.1.24"] = 0
        with patch('socket.create_connection', side_effect=OSError) as c:
            self.assertFalse(MOD._ip_responde("192.168.1.24", cache_s=0))
            c.assert_called_once()


if __name__ == "__main__":
    unittest.main()
