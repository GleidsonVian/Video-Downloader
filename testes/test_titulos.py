import re
import unittest

from downloader_pro import titulos


class GerarTitulos(unittest.TestCase):
    def test_quantidade_exata_mesmo_acima_da_capacidade(self):
        for estilo in (titulos.CAPOEIRA, titulos.SAMBA):
            for n in (1, 7, 66, 300):
                self.assertEqual(len(titulos.gerar(n, "27/12/2026", estilo=estilo)), n)

    def test_sem_repeticao_ate_a_capacidade(self):
        casos = [dict(), dict(nome="Neto"), dict(nome="Neto", parceiro="Beto"), dict(parceiro="Ana e Bia")]
        for estilo in (titulos.CAPOEIRA, titulos.SAMBA):
            for caso in casos:
                limite = titulos.capacidade("27/12/2026", estilo=estilo, **caso)
                for _ in range(20):  # é sorteio: repete o teste para pegar falhas raras
                    lista = titulos.gerar(limite, "27/12/2026", estilo=estilo, **caso)
                    self.assertEqual(len(set(lista)), limite, f"{estilo} {caso}")

    def test_capacidade_cobre_os_lotes_usuais(self):
        self.assertGreaterEqual(titulos.capacidade("27/12/2026", estilo=titulos.SAMBA), 66)
        self.assertGreaterEqual(titulos.capacidade("27/12/2026", estilo=titulos.CAPOEIRA), 66)

    def test_cabe_no_limite_do_youtube(self):
        for estilo in (titulos.CAPOEIRA, titulos.SAMBA):
            for t in titulos.gerar(300, "27/12/2026", nome="Fulano de Tal", parceiro="Ciclano da Silva", estilo=estilo):
                self.assertLessEqual(len(t), titulos.LIMITE_YOUTUBE, t)

    def test_nao_deixa_campos_sem_preencher(self):
        for t in titulos.gerar(100, "27/12/2026", nome="Neto", parceiro="Beto"):
            self.assertNotRegex(t, r"\{|\}", t)

    def test_nome_e_data_aparecem(self):
        lista = titulos.gerar(20, "27/12/2026", nome="Neto")
        self.assertTrue(all("27/12/2026" in t for t in lista))
        self.assertTrue(all("Neto" in t for t in lista))

    def test_sem_nome_e_video_de_outras_pessoas(self):
        self.assertFalse(any("Neto" in t for t in titulos.gerar(20, "27/12/2026")))

    def test_nao_numera_por_padrao(self):
        self.assertFalse(any("Parte" in t for t in titulos.gerar(66, "27/12/2026", estilo=titulos.SAMBA)))

    def test_numerar_comeca_no_inicio_pedido(self):
        lista = titulos.gerar(3, "27/12/2026", numerar=True, inicio=5)
        self.assertEqual([re.search(r"Parte (\d+)$", t).group(1) for t in lista], ["5", "6", "7"])

    def test_sorteia_de_novo_a_cada_chamada(self):
        self.assertNotEqual(titulos.gerar(30, "27/12/2026"), titulos.gerar(30, "27/12/2026"))


if __name__ == "__main__":
    unittest.main()
