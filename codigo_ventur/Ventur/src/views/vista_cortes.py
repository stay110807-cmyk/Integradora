"""Vista: módulo Corte a proveedores (lo que se le paga a cada emprendedor)."""
import flet as ft

from models.venta import TARJETA

from . import tabla, tema
from .componentes import boton, dato, pildora, texto
from .tabla import Columna
from .vista_base import VistaBase
from .vista_movimientos import fecha_corta

_COL_PENDIENTES = [
    Columna("Proveedor", 3),
    Columna("Ventas desde", 2),
    Columna("Piezas", 2, "centro"),
    Columna("Vendido", 2, "der"),
    Columna("Comisión", 2, "der"),
    Columna("A pagar", 2, "der"),
    Columna("Acciones", 4, "centro"),
]

_COL_CORTES = [
    Columna("Fecha del corte", 3),
    Columna("Proveedor", 3),
    Columna("Periodo de ventas", 4),
    Columna("Piezas", 1, "centro"),
    Columna("Pagado", 2, "der"),
    Columna("Registró", 2),
]

_COL_DETALLE = [
    Columna("Fecha", 3),
    Columna("Venta", 1),
    Columna("Producto", 4),
    Columna("Cant.", 1, "centro"),
    Columna("Pago", 2),
    Columna("Le toca", 2, "der"),
]


def _solo_fecha(fecha_hora):
    return fecha_corta(fecha_hora)[:10]


def _titulo_seccion(titulo, detalle):
    return ft.Container(
        content=ft.Column([texto(titulo, 18, True), texto(detalle, 14, color=tema.TINTA_SUAVE)],
                          spacing=2),
        padding=ft.Padding.only(left=24, right=24, top=20, bottom=12),
    )


class VistaCortes(VistaBase):
    """al_pendientes() -> [Pendiente]; al_historial() -> [Corte];
    al_ver(pendiente) muestra el detalle; al_registrar(pendiente) registra el corte."""

    def __init__(self, modulo, al_volver, al_pendientes, al_historial, al_ver, al_registrar):
        super().__init__(modulo, al_volver)
        self._al_pendientes = al_pendientes
        self._al_historial = al_historial
        self._al_ver = al_ver
        self._al_registrar = al_registrar

        self._datos = ft.Row(spacing=16)
        self._pendientes = tabla.cuerpo_con_scroll()
        self._cortes = tabla.cuerpo_con_scroll()
        self._vacio = texto("", 15, color=tema.TINTA_SUAVE)

        self.cuerpo.controls = [
            ft.Container(content=self._datos,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=0)),
            _titulo_seccion("Pendiente de pagar",
                            "Lo vendido de cada emprendedor desde su último corte (la comisión es el "
                            "4% del banco en pagos con tarjeta). Al registrar el corte, esas "
                            "ventas quedan marcadas como pagadas."),
            tabla.seccion(_COL_PENDIENTES, self._pendientes),
            ft.Container(content=self._vacio, padding=ft.Padding.only(left=24, top=8)),
            _titulo_seccion("Cortes realizados", "Historial de pagos a proveedores."),
            tabla.seccion(_COL_CORTES, self._cortes),
            ft.Container(height=24),
        ]
        self.refrescar()

    def refrescar(self):
        pendientes = self._al_pendientes()
        cortes = self._al_historial()
        total = sum(p.a_pagar for p in pendientes)
        self._datos.controls = [
            dato("Total pendiente de pagar", tema.dinero(total),
                 tema.ROSA_MEXICANO if total else tema.TINTA),
            dato("Proveedores con pendiente", str(len(pendientes))),
            dato("Último corte", _solo_fecha(cortes[0].fecha_pago) if cortes else "—"),
        ]
        self._pendientes.controls = [self._fila_pendiente(i, p) for i, p in enumerate(pendientes)]
        self._vacio.value = "" if pendientes else "No hay nada pendiente: todos los proveedores están al corriente."
        self._cortes.controls = [self._fila_corte(i, c) for i, c in enumerate(cortes)]

    def _fila_pendiente(self, indice, p):
        return tabla.fila(_COL_PENDIENTES, [
            texto(p.proveedor, negrita=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(_solo_fecha(p.desde), 14, color=tema.TINTA_SUAVE),
            texto(str(p.piezas)),
            texto(tema.dinero(p.vendido)),
            texto(f"−{tema.dinero(p.comision_tarjeta)}" if p.comision_tarjeta else "—",
                  color=tema.TINTA_SUAVE),
            texto(tema.dinero(p.a_pagar), negrita=True),
            ft.Row([
                boton("Ver", lambda e: self._al_ver(p), estilo="secundario", ancho=80, alto=32,
                      tam=14),
                boton("Registrar corte", lambda e: self._al_registrar(p), ancho=150, alto=32,
                      tam=14),
            ], spacing=8, tight=True),
        ], indice, alto=56, acento=tema.CEMPASUCHIL)

    def _fila_corte(self, indice, c):
        periodo = (_solo_fecha(c.periodo_inicio) if c.periodo_inicio[:10] == c.periodo_fin[:10]
                   else f"{_solo_fecha(c.periodo_inicio)} al {_solo_fecha(c.periodo_fin)}")
        return tabla.fila(_COL_CORTES, [
            texto(fecha_corta(c.fecha_pago), 14),
            texto(c.proveedor, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(periodo, 14, color=tema.TINTA_SUAVE),
            texto(str(c.piezas)),
            texto(tema.dinero(c.monto), negrita=True),
            texto(c.registro, 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
        ], indice, alto=52)


def dialogo_detalle_pendiente(ventana, pendiente, lineas):
    filas = []
    for i, l in enumerate(lineas):
        pago = (pildora("Tarjeta", tema.AVISO_FONDO, tema.AVISO_TEXTO) if l.forma_pago == TARJETA
                else pildora("Efectivo", tema.OK_FONDO, tema.OK_TEXTO))
        filas.append(tabla.fila(_COL_DETALLE, [
            texto(fecha_corta(l.fecha_hora), 14, color=tema.TINTA_SUAVE),
            texto(f"#{l.id_venta}"),
            texto(l.producto, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(str(l.cantidad)),
            pago,
            texto(tema.dinero(l.a_pagar), negrita=True),
        ], i, alto=48))
    contenido = ft.Column(
        [
            texto("Con tarjeta se descuenta el 4% que cobra el banco.", 15,
                  color=tema.TINTA_SUAVE),
            tabla.encabezado(_COL_DETALLE),
            ft.Column(filas, spacing=0, scroll=ft.ScrollMode.AUTO,
                      height=min(48 * len(filas), 320)),
            texto(f"Total a pagar: {tema.dinero(pendiente.a_pagar)}", 22, True),
        ],
        spacing=10, tight=True, width=760,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )
    ventana.mostrar_dialogo(ft.AlertDialog(
        title=texto(f"Pendiente de {pendiente.proveedor}", 24, True),
        content=contenido,
        actions=[boton("Cerrar", lambda e: ventana.cerrar_dialogo(), ancho=120, alto=44)],
        actions_alignment=ft.MainAxisAlignment.END,
        bgcolor=tema.TARJETA,
    ))
