import flet as ft

from models.movimientos import AJUSTE, ENTRADA, NOMBRES_TIPO, SALIDA, VENTA

from . import tabla, tema
from .componentes import boton, campo, con_etiqueta, pildora, selector, texto
from .dialogo import DialogoFormulario
from .tabla import Columna
from .vista_base import VistaBase

TODOS = "todos"

_COLORES = {
    ENTRADA: (tema.OK_FONDO, tema.OK_TEXTO),
    SALIDA: (tema.ERROR_FONDO, tema.ERROR_TEXTO),
    AJUSTE: (tema.AVISO_FONDO, tema.AVISO_TEXTO),
    VENTA: (tema.CAMPO_SOLO_LECTURA, tema.TINTA),
}

_COLUMNAS = [
    Columna("Fecha", 3),
    Columna("Producto", 4),
    Columna("Tipo", 2),
    Columna("Cantidad", 2, "centro"),
    Columna("Empleado", 2, en_vertical=False),
    Columna("Observaciones", 4, en_vertical=False),
]


def fecha_corta(fecha_hora):
    try:
        fecha, hora = fecha_hora.split(" ")
        a, m, d = fecha.split("-")
        return f"{d}/{m}/{a} {hora[:5]}"
    except ValueError:
        return fecha_hora


class VistaMovimientos(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_listar, al_registrar):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar

        self._busqueda = campo("Producto, empleado u observación", buscador=True, expand=True,
                               al_cambiar=lambda e: self._nueva_busqueda())
        self._limite = tabla.PAGINA
        opciones = [(TODOS, "Todos los tipos")] + list(NOMBRES_TIPO.items())
        self._tipo = selector(opciones, TODOS, lambda e: self._nueva_busqueda(), ancho=220)
        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)

        superior = ft.Column(
            [
                texto("Buscar", 16, True),
                ft.Row([self._busqueda, self._tipo,
                        boton("Registrar movimiento", lambda e: al_registrar(), alto=48)],
                       spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ],
            spacing=8,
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
        tipo = None if self._tipo.value in (None, TODOS) else self._tipo.value
        movimientos = self._al_listar(tipo, self._busqueda.value or "")
        self._filas.controls = tabla.paginar(movimientos, self._fila, self._limite, self._ver_mas)
        if movimientos:
            self._resumen.value = f"Los últimos {len(movimientos)} movimientos"
        elif self._busqueda.value or tipo:
            self._resumen.value = "No encontramos movimientos con esa búsqueda."
        else:
            self._resumen.value = "Todavía no hay movimientos registrados."

    def _fila(self, indice, m):
        fondo, color = _COLORES.get(m.tipo, (tema.FONDO, tema.TINTA))
        signo = f"+{m.cantidad}" if m.cantidad > 0 else str(m.cantidad)
        return tabla.fila(_COLUMNAS, [
            texto(fecha_corta(m.fecha_hora), 14, color=tema.TINTA_SUAVE),
            texto(m.producto, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            pildora(NOMBRES_TIPO.get(m.tipo, m.tipo), fondo, color),
            texto(signo, negrita=True, color=tema.OK_TEXTO if m.cantidad > 0 else tema.ROJO),
            texto(m.empleado, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            texto(m.observaciones or "—", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
        ], indice, alto=56)


def formulario_movimiento(ventana, al_guardar):
    campos = {
        "producto": campo("Escanea el código o escribe el nombre", autofocus=True),
        "tipo": selector([(ENTRADA, "Entrada (llegó mercancía)"),
                          (SALIDA, "Salida (merma, devolución…)")], ENTRADA, expand=True),
        "cantidad": campo("0", expand=True, teclado=ft.KeyboardType.NUMBER, filtro="entero"),
        "observaciones": campo("Ej. Entrega del proveedor / pieza dañada"),
    }
    filas = [
        con_etiqueta("Producto", campos["producto"]),
        ft.Row([con_etiqueta("Tipo", campos["tipo"], expand=True),
                con_etiqueta("Cantidad", campos["cantidad"], expand=True)], spacing=16),
        con_etiqueta("Observaciones", campos["observaciones"]),
    ]
    return DialogoFormulario(ventana, "Registrar movimiento", campos, filas, al_guardar)
