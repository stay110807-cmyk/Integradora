"""Vista: módulo Alertas de stock (productos agotados o con pocas piezas)."""
import flet as ft

from models.productos import AGOTADO, UMBRAL_STOCK_BAJO

from . import tabla, tema
from .componentes import boton, pildora, texto
from .tabla import Columna
from .vista_base import VistaBase

_COLUMNAS = [
    Columna("Código", 2),
    Columna("Producto", 4),
    Columna("Marca · proveedor", 3),
    Columna("Existencia", 2, "centro"),
    Columna("Estado", 2),
    Columna("Acciones", 2, "centro"),
]


class VistaAlertas(VistaBase):
    """al_listar() devuelve los productos en alerta; al_editar(producto) abre el formulario
    (sirve para registrar que llegó mercancía)."""

    def __init__(self, modulo, al_volver, al_listar, al_editar):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar
        self._al_editar = al_editar

        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)
        self._tabla = ft.Container(
            content=ft.Column([tabla.encabezado(_COLUMNAS), self._filas], spacing=0,
                              expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            padding=ft.Padding.symmetric(horizontal=24, vertical=0),
            expand=True,
        )
        self._vacio = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.Column(
                [texto("Todo en orden", 22, True),
                 texto(f"Ningún producto tiene {UMBRAL_STOCK_BAJO} piezas o menos.", 16,
                       color=tema.TINTA_SUAVE)],
                spacing=6, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
        )
        explicacion = texto(f"Se muestran los productos agotados o con {UMBRAL_STOCK_BAJO} "
                            "piezas o menos. Usa «Editar» para actualizar la existencia "
                            "cuando llegue mercancía.", 16)
        self.cuerpo.controls = [
            ft.Container(content=explicacion,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            self._tabla,
            self._vacio,
            ft.Container(content=self._resumen,
                         padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self.refrescar()

    def refrescar(self):
        productos = self._al_listar()
        self._filas.controls = [self._fila(i, p) for i, p in enumerate(productos)]
        hay = bool(productos)
        self._tabla.visible = hay
        self._vacio.visible = not hay

        agotados = sum(1 for p in productos if p.estado == AGOTADO)
        bajos = len(productos) - agotados
        self._resumen.value = (f"{agotados} agotado{'' if agotados == 1 else 's'} · "
                               f"{bajos} con stock bajo") if hay else ""

    def _fila(self, indice, p):
        if p.estado == AGOTADO:
            etiqueta, fondo, color, acento = "Agotado", tema.ERROR_FONDO, tema.ERROR_TEXTO, tema.ROJO
        else:
            etiqueta, fondo, color, acento = ("Stock bajo", tema.AVISO_FONDO, tema.AVISO_TEXTO,
                                              tema.AVISO_BORDE)
        return tabla.fila(_COLUMNAS, [
            texto(p.codigo or "—", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(p.nombre, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(f"{p.marca} · {p.proveedor}", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(str(p.existencia), negrita=True),
            pildora(etiqueta, fondo, color),
            boton("Editar", lambda e: self._al_editar(p), estilo="secundario",
                  ancho=96, alto=32, tam=14),
        ], indice, alto=56, acento=acento)
