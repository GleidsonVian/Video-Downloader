"""Calendário de postagens: em que dia e horário cada vídeo é agendado (sem interface)."""
import re
from datetime import datetime, timedelta

MARGEM_MINUTOS = 20  # o YouTube só agenda para daqui a alguns minutos; horários mais próximos que isso são pulados
PRIMEIRA_HORA, ULTIMA_HORA = 8, 21  # janela em que os horários automáticos são espalhados


def horarios_do_dia(por_dia):
    """Horários 'HH:MM' espalhados entre 08:00 e 21:00 para postar 'por_dia' vídeos (1 → 12:00)"""
    if por_dia <= 1:
        return ["12:00"]
    passo = (ULTIMA_HORA - PRIMEIRA_HORA) * 60 / (por_dia - 1)
    minutos = [round((PRIMEIRA_HORA * 60 + i * passo) / 15) * 15 for i in range(por_dia)]  # de 15 em 15 min
    return [f"{m // 60:02d}:{m % 60:02d}" for m in minutos]


def ler_horarios(texto):
    """'09:00, 13:30 19h' → ['09:00', '13:30', '19:00'], em ordem. Levanta ValueError se algum for inválido."""
    horarios = []
    for parte in re.split(r"[,;\s]+", texto.strip()):
        if not parte:
            continue
        m = re.fullmatch(r"(\d{1,2})(?:[:h](\d{2})?)", parte.lower())
        if not m or int(m.group(1)) > 23 or int(m.group(2) or 0) > 59:
            raise ValueError(f"Horário inválido: {parte}")
        horarios.append(f"{int(m.group(1)):02d}:{int(m.group(2) or 0):02d}")
    return sorted(set(horarios))


def ler_data(texto):
    """'24/12/2026' (ou '24/12/26') → datetime.date. Levanta ValueError se não for uma data."""
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})\s*", texto)
    if not m:
        raise ValueError("Use a data no formato 24/12/2026")
    ano = int(m.group(3))
    return datetime(ano + 2000 if ano < 100 else ano, int(m.group(2)), int(m.group(1))).date()


def planejar(quantidade, data_inicial, horarios, agora=None):
    """Datas e horários dos 'quantidade' vídeos: cada dia usa os 'horarios', começando em 'data_inicial'.

    Horários que já passaram (ou estão a menos de MARGEM_MINUTOS de agora) são pulados, então o primeiro
    dia pode ter menos vídeos. Retorna uma lista de datetime, na ordem dos vídeos.
    """
    agora = agora or datetime.now()
    limite = agora + timedelta(minutes=MARGEM_MINUTOS)
    horas = [tuple(int(x) for x in h.split(":")) for h in sorted(horarios)]
    datas, dia = [], data_inicial
    while len(datas) < quantidade:
        for h, m in horas:
            quando = datetime(dia.year, dia.month, dia.day, h, m)
            if quando > limite and len(datas) < quantidade:
                datas.append(quando)
        dia += timedelta(days=1)
    return datas
