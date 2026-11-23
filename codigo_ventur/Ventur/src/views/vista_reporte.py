"""Vista: módulo Reporte de existencias (todo el inventario y cuánto vale)."""
import flet as ft

from models.productos import AGOTADO, STOCK_BAJO

from . import tabla, tema
from .componentes import dato, pildora, selector, texto
from .tabla import Columna
from .vista_base import VistaBase

TODOS = "todos"

_COLUMNAS = [
    Columna("Código", 2),
    Columna("Producto", 4),
    Columna("Marca · proveedor", 3),
    Columna("Precio", 2, "der"),
    Columna("Existencia", 2, "centro"),
    Columna("Valor", 2, "der"),
    Columna("Estado", 2),
]

_ESTADOS = {
    AGOTADO: ("Agotado", tema.ERROR_FONDO, tema.ERROR_TEXTO, tema.ROJO),
    STOCK_BAJO: ("Stock bajo", tema.AVISO_FONDO, tema.AVISO_TEXTO, tema.AVISO_BORDE),
}


class VistaReporte(VistaBase):
    """al_listar(id_proveedor) -> [Producto]; al_proveedores() -> [(id, nombre)]."""

    def __init__(self, modulo, al_volver, al_listar, al_proveedores):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar

        opciones = [(TODOS, "Todos los proveedores")] + [
            (str(i), nombre) for i, nombre in al_proveedores()]
        self._proveedor = selector(opciones, TODOS, lambda e: self.refrescar(), ancho=300)
        self._datos = ft.Row(spacing=16)
        self._filas = tabla.cuerpo_con_scroll()

        superior = ft.Column(
            [
                ft.Row([texto("Proveedor", 16, True), self._proveedor], spacing=16,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                self._datos,
            ],
            spacing=16,
        )
        self.cuerpo.controls = [
            ft.Container(content=superior,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            tabla.seccion(_COLUMNAS, self._filas),
            ft.Container(height=24),
        ]
        self.refrescar()

    def refrescar(self):
        valor = self._proveedor.value
        productos = self._al_listar(None if valor in (None, TODOS) else int(valor))
        piezas = sum(p.existencia for p in productos)
        total = sum(p.existencia * p.precio for p in productos)
        agotados = sum(1 for p in productos if p.estado == AGOTADO)
        bajos = sum(1 for p in productos if p.estado == STOCK_BAJO)
        self._datos.controls = [
            dato("Productos", str(len(productos))),
            dato("Piezas en tienda", f"{piezas:,}"),
            dato("Valor a precio de venta", tema.dinero(total)),
            dato("Agotados", str(agotados), tema.ROJO if agotados else tema.TINTA),
            dato("Stock bajo", str(bajos), tema.AVISO_TEXTO if bajos else tema.TINTA),
        ]
        self._filas.controls = [self._fila(i, p) for i, p in enumerate(productos)]

    def _fila(self, indice, p):
        if p.estado in _ESTADOS:
            etiqueta, fondo, color, acento = _ESTADOS[p.estado]
        else:
            etiqueta, fondo, color, acento = "Disponible", tema.OK_FONDO, tema.OK_TEXTO, None
        return tabla.fila(_COLUMNAS, [
            texto(p.codigo or "—", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(p.nombre, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(f"{p.marca} · {p.proveedor}", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(tema.dinero(p.precio)),
            texto(str(p.existencia), negrita=True),
            texto(tema.dinero(p.precio * p.existencia), negrita=True),
            pildora(etiqueta, fondo, color),
        ], indice, alto=52, acento=acento)
