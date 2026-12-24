"""Manda arquivos para a Lixeira do Windows (dá para recuperar, ao contrário de os.remove)."""
import ctypes
import os
from ctypes import wintypes

FO_DELETE = 3
FOF_ALLOWUNDO, FOF_NOCONFIRMATION, FOF_SILENT, FOF_NOERRORUI = 0x40, 0x10, 0x4, 0x400


class _Operacao(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]


def enviar(caminho):
    """Manda o arquivo para a Lixeira. Retorna True se deu certo."""
    caminho = os.path.abspath(caminho)
    if not os.path.exists(caminho):
        return False
    if os.name != "nt":  # fora do Windows não há essa Lixeira: não apaga nada
        return False
    operacao = _Operacao(None, FO_DELETE, caminho + "\0", None,
                         FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI, False, None, None)
    ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operacao))
    return not os.path.exists(caminho)
