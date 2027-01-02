import unittest

from downloader_pro.pagina_postar import ordem_natural


class OrdemNatural(unittest.TestCase):
    def test_parte_2_vem_antes_da_parte_10(self):
        nomes = ["Parte 10.mp4", "Parte 2.mp4", "Parte 1.mp4", "Parte 100.mp4", "Parte 21.mp4"]
        self.assertEqual(sorted(nomes, key=ordem_natural),
                         ["Parte 1.mp4", "Parte 2.mp4", "Parte 10.mp4", "Parte 21.mp4", "Parte 100.mp4"])

    def test_ignora_maiusculas(self):
        self.assertEqual(sorted(["b 1", "A 2"], key=ordem_natural), ["A 2", "b 1"])


if __name__ == "__main__":
    unittest.main()
