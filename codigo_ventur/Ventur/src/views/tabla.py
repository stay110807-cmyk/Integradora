from dataclasses import dataclass

import flet as ft

from . import tema
from .componentes import boton, texto

ANCHO_ACENTO = 5
PAGINA = 40

_ALINEACION = {
    "izq": ft.Alignment.CENTER_LEFT,
    "centro": ft.Alignment.CENTER,
    "der": ft.Alignment.CENTER_RIGHT,
}


@dataclass(frozen=True)
class Columna:
    titulo: str
    flex: int = 1
    ancla: str = "izq"
    en_vertical: bool = True


def _visibles(columnas, celdas=None):
    pares = list(zip(columnas, celdas if celdas is not None else columnas))
    if tema.compacto():
        pares = [(c, x) for c, x in pares if c.en_vertical]
    return pares


def _celda(contenido, columna):
    return ft.Container(
        content=contenido,
        expand=columna.flex,
        alignment=_ALINEACION[columna.ancla],
        padding=ft.Padding.symmetric(horizontal=6 if tema.compacto() else 12, vertical=0),
    )


def encabezado(columnas):
    celdas = [ft.Container(width=ANCHO_ACENTO)]
    celdas += [_celda(texto(c.titulo, 14 if tema.compacto() else 15, True, tema.BLANCO), c)
               for c, _ in _visibles(columnas)]
    return ft.Container(
        content=ft.Row(celdas, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        height=44,
        bgcolor=tema.TINTA,
        border=ft.Border.only(bottom=ft.BorderSide(3, tema.CEMPASUCHIL)),
    )


def fila(columnas, celdas, indice, alto=56, acento=None):
    contenido = [ft.Container(width=ANCHO_ACENTO, bgcolor=acento)]
    contenido += [_celda(c, col) for col, c in _visibles(columnas, celdas)]
    return ft.Container(
        content=ft.Row(contenido, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        height=alto,
        bgcolor=tema.TARJETA if indice % 2 == 0 else tema.FILA_ALTERNA,
    )


def paginar(elementos, fabrica, limite, al_ver_mas):
    controles = [fabrica(i, e) for i, e in enumerate(elementos[:limite])]
    faltan = len(elementos) - limite
    if faltan > 0:
        controles.append(ft.Container(
            content=boton(f"Ver {min(PAGINA, faltan)} más (faltan {faltan})",
                          lambda e: al_ver_mas(), estilo="secundario", ancho=260, alto=44),
            alignment=ft.Alignment.CENTER,
            padding=ft.Padding.symmetric(vertical=14),
        ))
    return controles


def cuerpo_con_scroll():
    return ft.Column(spacing=0, scroll=ft.ScrollMode.AUTO, expand=True)


def seccion(columnas, filas):
    return ft.Container(
        content=ft.Column([encabezado(columnas), filas], spacing=0, expand=True,
                          horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
        padding=ft.Padding.symmetric(horizontal=24, vertical=0),
        expand=True,
    )
