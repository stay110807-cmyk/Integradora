import flet as ft

ROSA_MEXICANO = "#D6246E"
CEMPASUCHIL = "#F29F05"
TURQUESA = "#0F8F9C"
MORADO = "#7B3F98"
VERDE_NOPAL = "#3F8F4A"
PAPEL_PICADO = [ROSA_MEXICANO, CEMPASUCHIL, TURQUESA, MORADO, VERDE_NOPAL]

FONDO = "#FBF4E8"
TARJETA = "#FFFDF9"
BORDE = "#EADBC5"
TINTA = "#241626"
TINTA_SUAVE = "#6B5563"
BLANCO = "#FFFFFF"
FILA_ALTERNA = "#FBF5EC"

CAMPO_BORDE = "#9C8590"
CAMPO_SOLO_LECTURA = "#F4EADC"

HERO_PILDORA = "#3A2540"
HERO_TEXTO = "#F3E6D8"
VERDE_PUNTO = CEMPASUCHIL

OK_FONDO, OK_TEXTO = "#E3F3DF", "#2F6B36"
INFO_FONDO, INFO_TEXTO = "#DCEFF3", "#165F6B"
AVISO_FONDO, AVISO_BORDE, AVISO_TEXTO = "#FDEFC8", "#D98A04", "#8A4B00"
ERROR_FONDO, ERROR_BORDE, ERROR_TEXTO = "#FBE0E6", "#B3123F", "#8F0F33"
ROJO = "#B3123F"


disposicion = {"compacto": False, "al_enfocar": None}


def avisar_foco(enfocado):
    if disposicion["al_enfocar"]:
        disposicion["al_enfocar"](enfocado)


def compacto():
    return disposicion["compacto"]


def dinero(valor):
    return f"${valor:,.2f}"


def acento(indice):
    return PAPEL_PICADO[indice % len(PAPEL_PICADO)]


def borde_campo():
    return {
        ft.ControlState.DEFAULT: ft.OutlineInputBorder(
            border_radius=6, side=ft.BorderSide(width=1, color=CAMPO_BORDE)),
        ft.ControlState.FOCUSED: ft.OutlineInputBorder(
            border_radius=6, side=ft.BorderSide(width=2, color=ROSA_MEXICANO)),
    }
