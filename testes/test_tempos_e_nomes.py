import os
import tempfile
import unittest

from downloader_pro import arquivos, divisao, juncao, tempos


class Tempos(unittest.TestCase):
    def test_para_segundos(self):
        self.assertEqual(tempos.para_segundos("31:31"), 1891)
        self.assertEqual(tempos.para_segundos("31,31"), 1891)
        self.assertEqual(tempos.para_segundos("1:02:05"), 3725)
        self.assertEqual(tempos.para_segundos("90"), 90)
        self.assertEqual(tempos.para_segundos(" 00:00 "), 0)

    def test_para_segundos_invalido(self):
        with self.assertRaises(ValueError):
            tempos.para_segundos("abc")

    def test_formatos(self):
        self.assertEqual(tempos.formatar_tempo(1891), "31m31s")
        self.assertEqual(tempos.formatar_tempo(3725), "1h02m05s")
        self.assertEqual(tempos.tempo_curto(349), "05:49")
        self.assertEqual(tempos.tempo_curto(3725), "1:02:05")
        self.assertEqual(tempos.formatar_duracao(563), "9 min 23 s")
        self.assertEqual(tempos.formatar_duracao(45), "45 s")
        self.assertEqual(tempos.formatar_duracao(3720), "1 h 02 min")

    def test_ida_e_volta(self):
        for s in (0, 59, 60, 3599, 3600, 7325):
            self.assertEqual(tempos.para_segundos(tempos.tempo_curto(s)), s)


class NomesDeArquivo(unittest.TestCase):
    def test_tira_o_que_o_windows_nao_aceita(self):
        self.assertEqual(arquivos.nome_de_arquivo('a/b\\c|d'), "a-b-c-d")
        self.assertEqual(arquivos.nome_de_arquivo('Que?: "bom"*'), "Que bom")
        self.assertEqual(arquivos.nome_de_arquivo("  nome. "), "nome")

    def test_limite_de_tamanho(self):
        self.assertLessEqual(len(arquivos.nome_de_arquivo("x" * 500)), 100)

    def test_nome_livre_nao_sobrescreve(self):
        with tempfile.TemporaryDirectory() as pasta:
            primeiro = arquivos.nome_livre(pasta, "Resumo")
            self.assertEqual(os.path.basename(primeiro), "Resumo.mp4")
            open(primeiro, "w").close()
            segundo = arquivos.nome_livre(pasta, "Resumo")
            self.assertEqual(os.path.basename(segundo), "Resumo (2).mp4")
            open(segundo, "w").close()
            self.assertEqual(os.path.basename(arquivos.nome_livre(pasta, "Resumo")), "Resumo (3).mp4")


class Divisao(unittest.TestCase):
    def test_partes_necessarias(self):
        limite = 100 * 1024 * 1024
        self.assertEqual(divisao.partes_necessarias(50 * 1024 * 1024, limite), 1)
        self.assertGreaterEqual(divisao.partes_necessarias(limite, limite), 2)  # margem de 10%
        self.assertEqual(divisao.partes_necessarias(0, limite), 1)

    def test_cada_parte_fica_abaixo_do_limite(self):
        limite = 100
        for tamanho in (1, 99, 100, 250, 1000, 12345):
            partes = divisao.partes_necessarias(tamanho, limite)
            self.assertLess(tamanho / partes, limite, tamanho)

    def test_tempos_de_corte(self):
        self.assertEqual(divisao.tempos_de_corte(100, 4), [25.0, 50.0, 75.0])
        self.assertEqual(divisao.tempos_de_corte(100, 1), [])

    def test_nomes_das_partes_nao_repetem_os_existentes(self):
        with tempfile.TemporaryDirectory() as pasta:
            nome, caminhos = divisao.nomes_das_partes(pasta, 2)
            self.assertEqual(nome, "Parte")
            self.assertEqual([os.path.basename(c) for c in caminhos], ["Parte 1 de 2.mp4", "Parte 2 de 2.mp4"])
            open(caminhos[0], "w").close()
            nome, caminhos = divisao.nomes_das_partes(pasta, 2)
            self.assertEqual(nome, "Divisão 2 - Parte")


class DuracaoDaMontagem(unittest.TestCase):
    def test_um_trecho_nao_tem_transicao(self):
        self.assertEqual(juncao.duracao_da_montagem([10], 1.0), 10)

    def test_transicoes_encurtam_a_montagem(self):
        self.assertEqual(juncao.duracao_da_montagem([10, 10, 10], 1.0), 28.0)

    def test_transicao_limitada_pela_metade_do_menor_trecho(self):
        self.assertEqual(juncao.duracao_da_montagem([10, 1], 5.0), 10.5)


if __name__ == "__main__":
    unittest.main()
