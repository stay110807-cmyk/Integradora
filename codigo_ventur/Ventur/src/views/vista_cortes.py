import flet as ft


from . import tabla, tema
from .componentes import boton, dato, fila_datos, pildora_pago, texto
from .tabla import Columna
from .vista_base import VistaBase
from .vista_movimientos import fecha_corta

_COL_PENDIENTES = [
    Columna("Proveedor", 3),
    Columna("Ventas desde", 2, en_vertical=False),
    Columna("Piezas", 2, "centro"),
    Columna("Vendido", 2, "der"),
    Columna("Comisión", 2, "der", en_vertical=False),
    Columna("A pagar", 2, "der"),
    Columna("Acciones", 4, "centro"),
]

_COL_CORTES = [
    Columna("Fecha del corte", 3),
    Columna("Proveedor", 3),
    Columna("Periodo de ventas", 4, en_vertical=False),
    Columna("Piezas", 1, "centro"),
    Columna("Pagado", 2, "der"),
    Columna("Registró", 2, en_vertical=False),
]

_COL_DETALLE = [
    Columna("Fecha", 3),
    Columna("Venta", 1),
    Columna("Producto", 4),
    Columna("Cant.", 1, "centro"),
    Columna("Pago", 2, en_vertical=False),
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
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_pendientes, al_historial, al_ver, al_registrar):
        super().__init__(modulo, al_volver)
        self._al_pendientes = al_pendientes
        self._al_historial = al_historial
        self._al_ver = al_ver
        self._al_registrar = al_registrar

        self._datos = ft.Container()
        self._pendientes = tabla.cuerpo_con_scroll()
        self._cortes = tabla.cuerpo_con_scroll()
        self._vacio = texto("", 15, color=tema.TINTA_SUAVE)

        self.cuerpo.controls = [
            ft.Container(content=self._datos,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=0)),
            _titulo_seccion("Pendiente de pagar",
                            "Lo que ha vendido cada emprendedor desde su último pago (con tarjeta "
                            "se descuenta el 4% del banco). Cuando le pagues, toca «Registrar corte»."),
            tabla.seccion(_COL_PENDIENTES, self._pendientes),
            ft.Container(content=self._vacio, padding=ft.Padding.only(left=24, top=8)),
            _titulo_seccion("Cortes realizados", "Los pagos que ya hiciste."),
            tabla.seccion(_COL_CORTES, self._cortes),
            ft.Container(height=24),
        ]
        self.refrescar()

    def refrescar(self):
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        pendientes = self._al_pendientes()
        cortes = self._al_historial()
        total = sum(p.a_pagar for p in pendientes)
        self._datos.content = fila_datos([
            dato("Total pendiente de pagar", tema.dinero(total),
                 tema.ROSA_MEXICANO if total else tema.TINTA),
            dato("Proveedores con pendiente", str(len(pendientes))),
            dato("Último corte", _solo_fecha(cortes[0].fecha_pago) if cortes else "—"),
        ])
        self._pendientes.controls = [self._fila_pendiente(i, p) for i, p in enumerate(pendientes)]
        self._vacio.value = "" if pendientes else "¡Todo al día! No le debes nada a ningún emprendedor."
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
                boton("Ver", lambda e: self._al_ver(p), estilo="secundario", ancho=64, alto=32,
                      tam=14),
                boton("Registrar corte", lambda e: self._al_registrar(p), ancho=136, alto=32,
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
        pago = pildora_pago(l.forma_pago)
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
