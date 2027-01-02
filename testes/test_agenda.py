import unittest
from datetime import date, datetime

from downloader_pro import agenda


class HorariosDoDia(unittest.TestCase):
    def test_um_por_dia_fica_ao_meio_dia(self):
        self.assertEqual(agenda.horarios_do_dia(1), ["12:00"])

    def test_tres_por_dia(self):
        self.assertEqual(agenda.horarios_do_dia(3), ["08:00", "14:30", "21:00"])

    def test_seis_por_dia(self):
        self.assertEqual(agenda.horarios_do_dia(6), ["08:00", "10:30", "13:15", "15:45", "18:30", "21:00"])

    def test_sempre_dentro_da_janela_e_em_ordem(self):
        for n in range(2, 11):
            horas = agenda.horarios_do_dia(n)
            self.assertEqual(len(horas), n)
            self.assertEqual(horas, sorted(horas))
            self.assertEqual((horas[0], horas[-1]), ("08:00", "21:00"))


class LerHorarios(unittest.TestCase):
    def test_formatos_aceitos(self):
        self.assertEqual(agenda.ler_horarios("09:00, 13:30 19h"), ["09:00", "13:30", "19:00"])

    def test_ordena_e_tira_repetidos(self):
        self.assertEqual(agenda.ler_horarios("21:00; 08:00, 8:00"), ["08:00", "21:00"])

    def test_invalidos(self):
        for texto in ("25:00", "10:75", "abc"):
            with self.assertRaises(ValueError, msg=texto):
                agenda.ler_horarios(texto)


class LerData(unittest.TestCase):
    def test_ano_com_quatro_e_dois_digitos(self):
        self.assertEqual(agenda.ler_data("24/12/2026"), date(2026, 12, 24))
        self.assertEqual(agenda.ler_data(" 5/1/27 "), date(2027, 1, 5))

    def test_invalida(self):
        for texto in ("2026-12-24", "", "31/02/2026"):
            with self.assertRaises(ValueError, msg=texto):
                agenda.ler_data(texto)


class Planejar(unittest.TestCase):
    def test_dias_futuros_usam_os_horarios_combinados(self):
        agora = datetime(2026, 12, 20, 10, 0)
        datas = agenda.planejar(5, date(2026, 12, 24), ["08:00", "14:30", "21:00"], agora)
        self.assertEqual(datas, [datetime(2026, 12, 24, 8, 0), datetime(2026, 12, 24, 14, 30),
                                 datetime(2026, 12, 24, 21, 0), datetime(2026, 12, 25, 8, 0),
                                 datetime(2026, 12, 25, 14, 30)])

    def test_hoje_cedo_mantem_os_horarios(self):
        agora = datetime(2026, 12, 24, 6, 0)
        datas = agenda.planejar(3, date(2026, 12, 24), ["08:00", "14:30", "21:00"], agora)
        self.assertEqual([d.strftime("%H:%M") for d in datas], ["08:00", "14:30", "21:00"])

    def test_hoje_tarde_redistribui_no_tempo_que_sobra(self):
        agora = datetime(2026, 12, 24, 11, 18)
        datas = agenda.planejar(6, date(2026, 12, 24), agenda.horarios_do_dia(6), agora)
        self.assertEqual([d.strftime("%d %H:%M") for d in datas],
                         ["24 11:45", "24 13:30", "24 15:30", "24 17:15", "24 19:15", "24 21:00"])

    def test_nunca_agenda_no_passado_nem_antes_da_margem(self):
        agora = datetime(2026, 12, 24, 11, 18)
        for d in agenda.planejar(12, date(2026, 12, 24), agenda.horarios_do_dia(6), agora):
            self.assertGreater(d, agora.replace(minute=agora.minute + agenda.MARGEM_MINUTOS))

    def test_hoje_depois_do_ultimo_horario_comeca_amanha(self):
        agora = datetime(2026, 12, 24, 22, 0)
        datas = agenda.planejar(3, date(2026, 12, 24), ["08:00", "14:30", "21:00"], agora)
        self.assertEqual(datas[0], datetime(2026, 12, 25, 8, 0))

    def test_data_inicial_no_passado_comeca_hoje(self):
        agora = datetime(2026, 12, 24, 6, 0)
        datas = agenda.planejar(1, date(2026, 12, 1), ["08:00"], agora)
        self.assertEqual(datas, [datetime(2026, 12, 24, 8, 0)])

    def test_quantidade_exata(self):
        for n in (0, 1, 7, 40):
            self.assertEqual(len(agenda.planejar(n, date(2027, 1, 1), ["09:00", "18:00"], datetime(2026, 12, 1))), n)


if __name__ == "__main__":
    unittest.main()
