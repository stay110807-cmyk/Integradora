import flet as ft

from models.productos import UMBRAL_STOCK_BAJO
from models.venta import EFECTIVO, PORCENTAJE_TARJETA, TARJETA, TRANSFERENCIA

from . import tabla, tema
from .componentes import Aviso, boton, boton_icono, campo, enfocar, texto
from .tabla import Columna
from .vista_base import VistaBase

MAX_SUGERENCIAS = 5

_COLUMNAS = [
    Columna("Producto", 5),
    Columna("Cant.", 3, "centro"),
    Columna("Precio", 2, "der"),
    Columna("Subtotal", 2, "der"),
    Columna("Quitar", 2, "centro"),
]


class VistaCaja(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_agregar, al_cambiar_cantidad,
                 al_quitar, al_vaciar, al_cobrar, venta, al_buscar, al_elegir):
        super().__init__(modulo, al_volver)
        self._al_agregar = al_agregar
        self._al_buscar = al_buscar
        self._al_elegir = al_elegir
        self._al_cambiar_cantidad = al_cambiar_cantidad
        self._al_quitar = al_quitar

        self._busqueda = campo("Escribe o escanea el código", buscador=True, expand=True,
                               autofocus=True, al_enviar=self._agregar,
                               al_cambiar=self._sugerir)
        self._sugerencias = ft.Column(spacing=0, visible=False)
        self._filas = tabla.cuerpo_con_scroll()
        self._aviso = Aviso()
        self._total = texto("Total: $0.00", 36, True)
        self._boton_cobrar = boton("Procesar cobro ($0.00)", lambda e: al_cobrar(),
                                   ancho=300, alto=56, tam=17)

        captura = ft.Column(
            [
                texto("Código o nombre del producto", 16, True),
                ft.Row([self._busqueda, boton("Agregar", self._agregar, ancho=136, alto=48)],
                       spacing=16, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                self._sugerencias,
            ],
            spacing=8,
        )
        cobro = ft.Row(
            [
                self._total,
                ft.Row([boton("Vaciar", lambda e: al_vaciar(), estilo="secundario", ancho=140,
                              alto=56, tam=17), self._boton_cobrar], spacing=20),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.cuerpo.controls = [
            ft.Container(content=captura,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            ft.Container(
                content=ft.Column([tabla.encabezado(_COLUMNAS), self._filas], spacing=0,
                                  expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
                padding=ft.Padding.symmetric(horizontal=24, vertical=0),
                expand=True,
            ),
            ft.Container(content=self._aviso.control,
                         padding=ft.Padding.only(left=24, right=24, top=16, bottom=0)),
            ft.Container(height=2, bgcolor=tema.BORDE, margin=ft.Margin.only(left=24, right=24, top=16)),
            ft.Container(content=cobro, padding=ft.Padding.symmetric(horizontal=24, vertical=20)),
        ]
        self.actualizar(venta)

    async def _agregar(self, e):
        if self._al_agregar(self._busqueda.value or ""):
            self._limpiar_busqueda()
        else:
            self._sugerir(None)
        await enfocar(self._busqueda)

    def _limpiar_busqueda(self):
        self._busqueda.value = ""
        self._sugerencias.controls = []
        self._sugerencias.visible = False

    def _sugerir(self, e):
        texto_busqueda = (self._busqueda.value or "").strip()
        productos = self._al_buscar(texto_busqueda) if len(texto_busqueda) >= 2 else []
        mostrar = productos[:MAX_SUGERENCIAS]
        filas = [self._sugerencia(i, p) for i, p in enumerate(mostrar)]
        if len(productos) > MAX_SUGERENCIAS:
            filas.append(ft.Container(
                content=texto(f"Hay {len(productos) - MAX_SUGERENCIAS} más. Escribe un poco más "
                              "para encontrarlo.", 14, color=tema.TINTA_SUAVE),
                padding=ft.Padding.symmetric(horizontal=16, vertical=8)))
        if texto_busqueda and len(texto_busqueda) >= 2 and not productos:
            filas = [ft.Container(
                content=texto(f"No hay productos con «{texto_busqueda}».", 14,
                              color=tema.TINTA_SUAVE),
                padding=ft.Padding.symmetric(horizontal=16, vertical=8))]
        self._sugerencias.controls = [ft.Container(
            content=ft.Column(filas, spacing=0, tight=True),
            border=ft.Border.all(1, tema.BORDE),
            border_radius=ft.BorderRadius.all(8),
            bgcolor=tema.TARJETA,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
        )] if filas else []
        self._sugerencias.visible = bool(filas)
        if e is not None:
            self._sugerencias.update()

    def _sugerencia(self, indice, p):
        agotado = p.existencia <= 0
        existencia = "Agotado" if agotado else f"{p.existencia} en tienda"

        async def elegir(e):
            if self._al_elegir(p):
                self._limpiar_busqueda()
            await enfocar(self._busqueda)

        return ft.Container(
            content=ft.Row([
                texto(p.nombre, 16, True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS,
                      expand=3, color=tema.TINTA_SUAVE if agotado else tema.TINTA),
                texto(p.marca, 14, color=tema.TINTA_SUAVE, max_lines=1,
                      overflow=ft.TextOverflow.ELLIPSIS, expand=2),
                texto(existencia, 14, color=tema.ROJO if agotado else tema.TINTA_SUAVE,
                      width=110),
                texto(tema.dinero(p.precio), 16, True, width=100, text_align=ft.TextAlign.RIGHT),
            ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding.symmetric(horizontal=16, vertical=0),
            height=46,
            bgcolor=tema.TARJETA if indice % 2 == 0 else tema.FILA_ALTERNA,
            ink=True,
            on_click=elegir,
        )

    def _stepper(self, linea):
        id_producto = linea.producto.id
        return ft.Row(
            [
                boton_icono(ft.Icons.REMOVE,
                            lambda e: self._al_cambiar_cantidad(id_producto, -1)),
                ft.Container(content=texto(str(linea.cantidad), 17, True), width=40,
                             alignment=ft.Alignment.CENTER),
                boton_icono(ft.Icons.ADD,
                            lambda e: self._al_cambiar_cantidad(id_producto, +1)),
            ],
            spacing=4,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def _fila(self, indice, linea):
        p = linea.producto
        id_producto = p.id
        return tabla.fila(_COLUMNAS, [
            texto(p.nombre, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
            self._stepper(linea),
            texto(tema.dinero(p.precio)),
            texto(tema.dinero(linea.subtotal), negrita=True),
            boton("Quitar", lambda e: self._al_quitar(id_producto), estilo="peligro",
                  ancho=96, alto=32, tam=14),
        ], indice, alto=60)

    def actualizar(self, venta, error=""):
        self._filas.controls = [self._fila(i, linea) for i, linea in enumerate(venta.lineas)]
        self._total.value = f"Total: {tema.dinero(venta.total)}"
        self._boton_cobrar.content.value = f"Procesar cobro ({tema.dinero(venta.total)})"

        if error:
            self._aviso.mostrar(error, "error")
            return
        avisos = self._avisos_de_stock(venta)
        if avisos:
            self._aviso.mostrar(avisos, "aviso")
        else:
            self._aviso.ocultar()

    @staticmethod
    def _avisos_de_stock(venta):
        lineas = []
        for linea in venta.lineas:
            if linea.restantes > UMBRAL_STOCK_BAJO:
                continue
            nombre = linea.producto.nombre
            if linea.restantes <= 0:
                lineas.append(f"Con esta venta se acaban las piezas de {nombre}.")
            elif linea.restantes == 1:
                lineas.append(f"Ojo: después de esta venta solo queda 1 pieza de {nombre}.")
            else:
                lineas.append(f"Ojo: después de esta venta solo quedan "
                              f"{linea.restantes} piezas de {nombre}.")
        return "\n".join(lineas)


class DialogoCobro:
    def __init__(self, ventana, total, al_elegir):
        self._ventana = ventana
        self._al_elegir = al_elegir

        def opcion(titulo, detalle, forma):
            return ft.Container(
                content=ft.Column([texto(titulo, 20, True), texto(detalle, 14, color=tema.TINTA_SUAVE)],
                                  spacing=4, tight=True),
                padding=ft.Padding.symmetric(horizontal=18, vertical=16),
                height=124,
                border=ft.Border.all(2, tema.TINTA),
                border_radius=ft.BorderRadius.all(8),
                bgcolor=tema.TARJETA,
                ink=True,
                expand=True,
                on_click=lambda e: self._elegir(forma),
            )

        porcentaje = f"{PORCENTAJE_TARJETA:g}"
        contenido = ft.Column(
            [
                texto(f"Total a cobrar: {tema.dinero(total)}", 22, True),
                texto("¿Cómo paga el cliente?", 16, color=tema.TINTA_SUAVE),
                ft.Row([
                    opcion("Efectivo", "Al emprendedor se le paga completo.", EFECTIVO),
                    opcion("Transferencia", "Al emprendedor se le paga completo.",
                           TRANSFERENCIA),
                    opcion("Tarjeta", f"Al emprendedor se le descuenta el {porcentaje}% del banco.",
                           TARJETA),
                ], spacing=14),
            ],
            spacing=14,
            tight=True,
            width=640,
        )
        self._dialogo = ft.AlertDialog(
            modal=True,
            title=texto("Procesar cobro", 26, True),
            content=contenido,
            actions=[boton("Cancelar", lambda e: ventana.cerrar_dialogo(), estilo="secundario",
                           ancho=130, alto=48)],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=tema.TARJETA,
        )
        ventana.mostrar_dialogo(self._dialogo)

    def _elegir(self, forma_pago):
        self._ventana.cerrar_dialogo()
        self._al_elegir(forma_pago)
