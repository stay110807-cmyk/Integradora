from datetime import date, timedelta

import flet as ft

from models.venta import COMO_PAGO, EFECTIVO, TARJETA, TRANSFERENCIA

from . import tabla, tema
from .componentes import boton, dato, fila_datos, pildora_pago, selector, texto
from .tabla import Columna
from .vista_base import VistaBase
from .vista_movimientos import fecha_corta

_PERIODOS = [("hoy", "Hoy"), ("semana", "Últimos 7 días"), ("mes", "Este mes"), ("todo", "Todo")]

_COLUMNAS = [
    Columna("Venta", 1),
    Columna("Fecha", 3),
    Columna("Empleado", 2, en_vertical=False),
    Columna("Pago", 2),
    Columna("Piezas", 1, "centro"),
    Columna("Total", 2, "der"),
    Columna("Al proveedor", 2, "der", en_vertical=False),
    Columna("Detalle", 2, "centro"),
]

_COLUMNAS_DETALLE = [
    Columna("Producto", 4),
    Columna("Cant.", 1, "centro"),
    Columna("Precio", 2, "der"),
    Columna("Subtotal", 2, "der"),
    Columna("Al proveedor", 2, "der", en_vertical=False),
]


def desde_periodo(periodo):
    hoy = date.today()
    if periodo == "hoy":
        return hoy.isoformat()
    if periodo == "semana":
        return (hoy - timedelta(days=6)).isoformat()
    if periodo == "mes":
        return hoy.replace(day=1).isoformat()
    return None


class VistaHistorial(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_listar, al_ver):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar
        self._al_ver = al_ver

        self._limite = tabla.PAGINA
        self._periodo = selector(_PERIODOS, "hoy", lambda e: self._nueva_busqueda(), ancho=220)
        self._datos = ft.Container()
        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)

        superior = ft.Column(
            [
                ft.Row([texto("Periodo", 16, True), self._periodo], spacing=16,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
                self._datos,
            ],
            spacing=16,
        )
        self.cuerpo.controls = [
            ft.Container(content=superior,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            tabla.seccion(_COLUMNAS, self._filas),
            ft.Container(content=self._resumen,
                         padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self.refrescar()

    def _nueva_busqueda(self):
        self._limite = tabla.PAGINA
        self.refrescar()

    def _ver_mas(self):
        self._limite += tabla.PAGINA
        self.refrescar()

    def refrescar(self):
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        ventas = self._al_listar(desde_periodo(self._periodo.value))
        total = sum(v.total for v in ventas)
        por_forma = {forma: sum(v.total for v in ventas if v.forma_pago == forma)
                     for forma in (EFECTIVO, TRANSFERENCIA, TARJETA)}
        proveedores = sum(v.monto_proveedor for v in ventas)
        self._datos.content = fila_datos([
            dato("Total vendido", tema.dinero(total)),
            dato("Ventas", str(len(ventas))),
            dato("En efectivo", tema.dinero(por_forma[EFECTIVO])),
            dato("Por transferencia", tema.dinero(por_forma[TRANSFERENCIA])),
            dato("Con tarjeta", tema.dinero(por_forma[TARJETA])),
            dato("A pagar a proveedores", tema.dinero(proveedores)),
        ])
        self._filas.controls = tabla.paginar(ventas, self._fila, self._limite, self._ver_mas)
        self._resumen.value = "" if ventas else "Aún no hay ventas en estas fechas."

    def _fila(self, indice, v):
        pago = pildora_pago(v.forma_pago)
        return tabla.fila(_COLUMNAS, [
            texto(f"#{v.id}", negrita=True),
            texto(fecha_corta(v.fecha_hora), 14, color=tema.TINTA_SUAVE),
            texto(v.empleado, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            pago,
            texto(str(v.piezas)),
            texto(tema.dinero(v.total), negrita=True),
            texto(tema.dinero(v.monto_proveedor), color=tema.TINTA_SUAVE),
            boton("Ver", lambda e: self._al_ver(v), estilo="secundario", ancho=80, alto=32,
                  tam=14),
        ], indice, alto=56)


def dialogo_detalle(ventana, venta, lineas):
    filas = [tabla.fila(_COLUMNAS_DETALLE, [
        texto(l.producto, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
        texto(str(l.cantidad)),
        texto(tema.dinero(l.precio_unitario)),
        texto(tema.dinero(l.subtotal), negrita=True),
        texto(tema.dinero(l.monto_proveedor), color=tema.TINTA_SUAVE),
    ], i, alto=48) for i, l in enumerate(lineas)]
    pago = COMO_PAGO.get(venta.forma_pago, venta.forma_pago)
    contenido = ft.Column(
        [
            texto(f"{fecha_corta(venta.fecha_hora)} · {venta.empleado} · pagó {pago}", 15,
                  color=tema.TINTA_SUAVE),
            tabla.encabezado(_COLUMNAS_DETALLE),
            ft.Column(filas, spacing=0, scroll=ft.ScrollMode.AUTO, height=min(48 * len(filas), 300)),
            texto(f"Total: {tema.dinero(venta.total)}", 22, True),
        ],
        spacing=10,
        tight=True,
        width=640,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    dialogo = ft.AlertDialog(
        title=texto(f"Venta #{venta.id}", 24, True),
        content=contenido,
        actions=[boton("Cerrar", lambda e: ventana.cerrar_dialogo(), ancho=120, alto=44)],
        actions_alignment=ft.MainAxisAlignment.END,
        bgcolor=tema.TARJETA,
    )
    ventana.mostrar_dialogo(dialogo)
