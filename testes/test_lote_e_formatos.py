import os
import tempfile
import threading
import unittest

from downloader_pro import formatos, lote


class Formatos(unittest.TestCase):
    def test_vertical_1080_por_1920(self):
        for modo in ("desfoque", "corte"):
            self.assertIn(f"{formatos.LARGURA}:{formatos.ALTURA}", formatos.grafo(modo))
        self.assertEqual((formatos.LARGURA, formatos.ALTURA), (1080, 1920))

    def test_rotulos_de_entrada_e_saida(self):
        g = formatos.grafo("desfoque", "[0:v]", "[saida]", u=3)
        self.assertTrue(g.startswith("[0:v]split"))
        self.assertTrue(g.endswith("[saida]"))
        self.assertIn("[d3f]", g)  # rótulos internos únicos por 'u'
        self.assertTrue(formatos.grafo("corte", "[x]", "[y]").endswith("[y]"))

    def test_menu_tem_original_e_os_dois_verticais(self):
        self.assertEqual(sorted(str(v) for v in formatos.FORMATOS.values()), ["None", "corte", "desfoque"])


class Assinatura(unittest.TestCase):
    def test_igual_para_as_mesmas_opcoes(self):
        a = lote.assinatura("nao existe.mp4", 0, 10, {"loudnorm": True})
        self.assertEqual(a, lote.assinatura("nao existe.mp4", 0, 10, {"loudnorm": True}))

    def test_muda_com_trecho_ou_opcoes(self):
        base = lote.assinatura("v.mp4", 0, 10, {"formato": None})
        self.assertNotEqual(base, lote.assinatura("v.mp4", 0, 11, {"formato": None}))
        self.assertNotEqual(base, lote.assinatura("v.mp4", 0, 10, {"formato": "corte"}))

    def test_placa_de_video_nao_conta(self):
        self.assertEqual(lote.assinatura("v.mp4", 0, 10, {"usar_gpu": True}),
                         lote.assinatura("v.mp4", 0, 10, {"usar_gpu": False}))


class ManifestoDeCortes(unittest.TestCase):
    def test_retomada(self):
        with tempfile.TemporaryDirectory() as pasta:
            corte = os.path.join(pasta, "um.mp4")
            m = lote.Manifesto(pasta)
            self.assertFalse(m.pronto(corte, "a"))
            open(corte, "w").close()
            self.assertFalse(m.pronto(corte, "a"), "arquivo sem registro (ex.: computador desligou) deve ser refeito")
            m.concluir(corte, "a")
            self.assertTrue(lote.Manifesto(pasta).pronto(corte, "a"), "o registro tem de sobreviver a reabrir o app")
            self.assertFalse(m.pronto(corte, "outra"))
            m.iniciar(corte)
            self.assertFalse(m.pronto(corte, "a"))

    def test_registro_sem_arquivo_nao_vale(self):
        with tempfile.TemporaryDirectory() as pasta:
            m = lote.Manifesto(pasta)
            m.concluir(os.path.join(pasta, "sumiu.mp4"), "a")
            self.assertFalse(m.pronto(os.path.join(pasta, "sumiu.mp4"), "a"))

    def test_registro_corrompido_e_ignorado(self):
        with tempfile.TemporaryDirectory() as pasta:
            with open(os.path.join(pasta, lote.ARQUIVO), "w") as f:
                f.write("{lixo")
            self.assertEqual(lote.Manifesto(pasta).dados, {})


class Executar(unittest.TestCase):
    def rodar(self, n, trabalhar, paralelos=3, cancelar=None):
        return lote.executar(list(range(n)), trabalhar, paralelos, lambda *a: None, cancelar)

    def test_conta_gerados_e_pulados(self):
        gerados, pulados, erros = self.rodar(10, lambda i, t, f: i % 2 == 0)
        self.assertEqual((gerados, pulados, erros), (5, 5, []))

    def test_respeita_o_limite_de_paralelos(self):
        trava, ativos, maximo = threading.Lock(), [0], [0]

        def trabalhar(i, t, f):
            with trava:
                ativos[0] += 1
                maximo[0] = max(maximo[0], ativos[0])
            threading.Event().wait(0.02)
            with trava:
                ativos[0] -= 1
            return True
        self.rodar(12, trabalhar, paralelos=2)
        self.assertLessEqual(maximo[0], 2)

    def test_primeiro_erro_impede_as_proximas(self):
        feitas = []

        def trabalhar(i, t, f):
            feitas.append(i)
            if i == 1:
                raise RuntimeError("falhou")
            return True
        gerados, pulados, erros = self.rodar(8, trabalhar, paralelos=1)
        self.assertEqual([i for i, _ in erros], [1])
        self.assertEqual(feitas, [0, 1])
        self.assertEqual(gerados, 1)

    def test_cancelado_nao_conta_como_erro(self):
        cancelar = threading.Event()

        def trabalhar(i, t, f):
            cancelar.set()
            raise RuntimeError("ffmpeg encerrado de propósito")
        gerados, pulados, erros = self.rodar(5, trabalhar, paralelos=1, cancelar=cancelar)
        self.assertEqual((gerados, erros), (0, []))

    def test_andamento_chega_a_100_por_cento(self):
        ultimo = []
        lote.executar([0, 1, 2], lambda i, t, f: (f(0.5), True)[1], 2, lambda p, total, geral, r: ultimo.append((p, total, geral)))
        self.assertEqual(ultimo[-1], (3, 3, 1.0))


if __name__ == "__main__":
    unittest.main()
