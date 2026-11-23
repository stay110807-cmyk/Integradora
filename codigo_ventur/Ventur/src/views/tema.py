"""Colores y utilidades compartidas por todas las vistas.

Paleta "Bazar Catrina": fondo de papel crema, negro ciruela elegante de la catrina
y los colores del papel picado (rosa mexicano, cempasúchil, turquesa y morado).
"""
import flet as ft

# --- Colores del papel picado (acentos) ---
ROSA_MEXICANO = "#D6246E"
CEMPASUCHIL = "#F29F05"
TURQUESA = "#0F8F9C"
MORADO = "#7B3F98"
VERDE_NOPAL = "#3F8F4A"
PAPEL_PICADO = [ROSA_MEXICANO, CEMPASUCHIL, TURQUESA, MORADO, VERDE_NOPAL]

# --- Base ---
FONDO = "#FBF4E8"          # papel crema
TARJETA = "#FFFDF9"
BORDE = "#EADBC5"
TINTA = "#241626"          # negro ciruela (vestido de la catrina)
TINTA_SUAVE = "#6B5563"
BLANCO = "#FFFFFF"
FILA_ALTERNA = "#FBF5EC"

# --- Campos ---
CAMPO_BORDE = "#9C8590"
CAMPO_SOLO_LECTURA = "#F4EADC"

# --- Encabezado del panel ---
HERO_PILDORA = "#3A2540"
HERO_TEXTO = "#F3E6D8"
VERDE_PUNTO = CEMPASUCHIL   # (nombre viejo) el punto/flor del encabezado

# --- Estados ---
OK_FONDO, OK_TEXTO = "#E3F3DF", "#2F6B36"
AVISO_FONDO, AVISO_BORDE, AVISO_TEXTO = "#FDEFC8", "#D98A04", "#8A4B00"
ERROR_FONDO, ERROR_BORDE, ERROR_TEXTO = "#FBE0E6", "#B3123F", "#8F0F33"
ROJO = "#B3123F"


def dinero(valor):
    """1200 -> '$1,200.00'"""
    return f"${valor:,.2f}"


def acento(indice):
    """Color de papel picado número `indice` (se repiten en ciclo)."""
    return PAPEL_PICADO[indice % len(PAPEL_PICADO)]


def borde_campo():
    """Borde de los campos de texto: gris normal, rosa mexicano y más grueso al enfocarlo."""
    return {
        ft.ControlState.DEFAULT: ft.OutlineInputBorder(
            border_radius=6, side=ft.BorderSide(width=1, color=CAMPO_BORDE)),
        ft.ControlState.FOCUSED: ft.OutlineInputBorder(
            border_radius=6, side=ft.BorderSide(width=2, color=ROSA_MEXICANO)),
    }
