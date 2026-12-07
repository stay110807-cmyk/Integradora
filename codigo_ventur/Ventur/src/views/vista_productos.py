import flet as ft

from models.productos import AGOTADO, DISPONIBLE, STOCK_BAJO

from . import tabla, tema
from .componentes import boton, campo, opciones_selector, pildora, selector, texto
from .tabla import Columna
from .vista_base import VistaBase

TODAS = "todas"
ACTIVOS = "activos"
BAJAS = "bajas"

_ESTADOS = {
    DISPONIBLE: ("Disponible", tema.OK_FONDO, tema.OK_TEXTO, None),
    STOCK_BAJO: ("Stock bajo", tema.AVISO_FONDO, tema.AVISO_TEXTO, tema.AVISO_BORDE),
    AGOTADO: ("Agotado", tema.ERROR_FONDO, tema.ERROR_TEXTO, tema.ROJO),
}

_COLUMNAS = [
    Columna("Código", 2, en_vertical=False),
    Columna("Producto", 4),
    Columna("Marca", 2, en_vertical=False),
    Columna("Precio venta", 2, "der"),
    Columna("Existencia", 2, "centro"),
    Columna("Estado", 2, en_vertical=False),
    Columna("Acciones", 4, "centro"),
]


class VistaProductos(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_buscar, al_marcas, al_nuevo, al_editar,
                 al_cambiar_activo):
        super().__init__(modulo, al_volver)
        self._al_buscar = al_buscar
        self._al_marcas = al_marcas
        self._al_editar = al_editar
        self._al_cambiar_activo = al_cambiar_activo
        self._limite = tabla.PAGINA
        self._estado = selector([(ACTIVOS, "Activos"), (BAJAS, "Dados de baja")], ACTIVOS,
                                lambda e: self._nueva_busqueda(), ancho=190)

        self._busqueda = campo("Ej. 7500000000011, Camisa, Hilos Ana", buscador=True,
                               expand=True, al_cambiar=lambda e: self._nueva_busqueda())
        self._marca = selector(self._opciones_marca(), TODAS, lambda e: self._nueva_busqueda(),
                               ancho=260)
        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)

        superior = ft.Column(
            [
                texto("Buscar por código, nombre, marca o proveedor", 16, True),
                *self._filas_busqueda(boton("Nuevo producto", lambda e: al_nuevo(),
                                            ancho=200, alto=48)),
            ],
            spacing=8,
        )
        self.cuerpo.controls = [
            ft.Container(content=superior, padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            ft.Container(
                content=ft.Column([tabla.encabezado(_COLUMNAS), self._filas], spacing=0,
                                  expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                padding=ft.Padding.symmetric(horizontal=24, vertical=0),
                expand=True,
            ),
            ft.Container(content=self._resumen,
                         padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self._llenar()

    def _filas_busqueda(self, nuevo):
        fila = dict(spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        if tema.compacto():
            return [ft.Row([self._busqueda, nuevo], **fila),
                    ft.Row([self._marca, self._estado], **fila)]
        return [ft.Row([self._busqueda, self._marca, self._estado, nuevo], **fila)]

    def refrescar(self):
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        opciones = self._opciones_marca()
        self._marca.options = opciones_selector(opciones)
        if self._marca.value not in [clave for clave, _ in opciones]:
            self._marca.value = TODAS
        self._llenar()

    def _opciones_marca(self):
        return [(TODAS, "Todas las marcas")] + [(str(m.id), m.nombre) for m in self._al_marcas()]

    def _fila(self, indice, p):
        etiqueta, fondo, color, acento = _ESTADOS[p.estado]
        return tabla.fila(_COLUMNAS, [
            texto(p.codigo or "—", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(p.nombre, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(p.marca, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(tema.dinero(p.precio)),
            texto(str(p.existencia), negrita=True),
            pildora(etiqueta, fondo, color) if p.activo
            else pildora("De baja", tema.CAMPO_SOLO_LECTURA, tema.TINTA_SUAVE),
            self._acciones(p),
        ], indice, alto=56, acento=acento if p.activo else None)

    def _acciones(self, p):
        if not p.activo:
            return boton("Reactivar", lambda e: self._al_cambiar_activo(p),
                         estilo="secundario", ancho=110, alto=32, tam=14)
        return ft.Row([
            boton("Editar", lambda e: self._al_editar(p), estilo="secundario",
                  ancho=76, alto=32, tam=14),
            boton("Baja", lambda e: self._al_cambiar_activo(p), estilo="peligro",
                  ancho=64, alto=32, tam=14),
        ], spacing=8, tight=True)

    def _nueva_busqueda(self):
        self._limite = tabla.PAGINA
        self._llenar()

    def _ver_mas(self):
        self._limite += tabla.PAGINA
        self._llenar()

    def _llenar(self):
        marca = self._marca.value
        activos = self._estado.value != BAJAS
        productos = self._al_buscar(self._busqueda.value or "",
                                    None if marca in (None, TODAS) else int(marca), activos)
        self._filas.controls = tabla.paginar(productos, self._fila, self._limite, self._ver_mas)

        total = len(productos)
        alertas = sum(1 for p in productos if p.con_alerta)
        if total == 0:
            if not activos:
                self._resumen.value = "No hay productos dados de baja."
            elif self._busqueda.value or marca not in (None, TODAS):
                self._resumen.value = "No encontramos productos con esa búsqueda."
            else:
                self._resumen.value = "Todavía no hay productos. Toca «Nuevo producto» para agregar el primero."
        elif not activos:
            self._resumen.value = (f"{total} producto{'' if total == 1 else 's'} dado"
                                   f"{'' if total == 1 else 's'} de baja · no aparecen en Caja "
                                   "ni en los reportes")
        else:
            self._resumen.value = (f"{total} producto{'' if total == 1 else 's'} · "
                                   f"{alertas} por acabarse")
