import flet as ft
from types import SimpleNamespace

from models.productos import AGOTADO, STOCK_BAJO

from . import tabla, tema
from .componentes import Aviso, boton, campo, dato, fila_datos, pildora, pildora_pago, texto
from .tabla import Columna
from .vista_base import VistaBase
from .vista_movimientos import fecha_corta

_COL_PRODUCTOS = [
    Columna("Producto", 4),
    Columna("Marca", 3, en_vertical=False),
    Columna("Precio", 2, "der"),
    Columna("En tienda", 2, "centro"),
    Columna("Estado", 2),
]

_COL_VENTAS = [
    Columna("Fecha", 3),
    Columna("Producto", 4),
    Columna("Cant.", 1, "centro"),
    Columna("Pago", 2, en_vertical=False),
    Columna("Le toca", 2, "der"),
    Columna("¿Ya se le pagó?", 2),
]

_COL_PAGOS = [
    Columna("Fecha del pago", 3),
    Columna("Ventas del periodo", 4, en_vertical=False),
    Columna("Piezas", 2, "centro"),
    Columna("Se le pagó", 2, "der"),
]

_SECCIONES = [("productos", "Productos"), ("ventas", "Ventas"),
              ("marcas", "Marcas"), ("pagos", "Pagos")]


class VistaEspacio(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, proveedor, al_volver, al_resumen, al_productos, al_ventas, al_pagos,
                 al_editar, al_agregar_marca, al_cambiar_activo, al_actualizar_pantalla):
        p = proveedor
        contacto = " · ".join(x for x in (p.telefono, p.correo) if x) or "Sin teléfono ni correo"
        if not p.activo:
            contacto += " · Dado de baja"
        super().__init__(SimpleNamespace(titulo=p.nombre, descripcion=contacto), al_volver,
                         texto_volver="Volver")
        self._proveedor = p
        self._al = {"resumen": al_resumen, "productos": al_productos, "ventas": al_ventas,
                    "pagos": al_pagos}
        self._al_agregar_marca = al_agregar_marca
        self._actualizar_pantalla = al_actualizar_pantalla
        self._seccion = "productos"
        self._limite = tabla.PAGINA
        self._aviso = Aviso()
        self._nueva_marca = campo("Nombre de la nueva marca", expand=True)

        compacto = tema.compacto()
        acciones = ft.Row(
            [
                texto("Todo lo de este emprendedor en el bazar.", 16, color=tema.TINTA_SUAVE,
                      expand=True),
                boton("Editar datos", lambda e: al_editar(), estilo="secundario",
                      ancho=140, alto=44),
                boton("Dar de baja", lambda e: al_cambiar_activo(), estilo="peligro",
                      ancho=140, alto=44) if p.activo
                else boton("Reactivar", lambda e: al_cambiar_activo(), estilo="secundario",
                           ancho=140, alto=44),
            ],
            spacing=12,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._datos = ft.Container()
        self._pestanas = ft.Row(spacing=10)
        self._contenido = ft.Container(expand=True)
        relleno = 16 if compacto else 24
        self.cuerpo.controls = [
            ft.Container(content=ft.Column([acciones, self._datos, self._pestanas], spacing=16),
                         padding=ft.Padding.only(left=relleno, right=relleno, top=20, bottom=16)),
            self._contenido,
            ft.Container(height=20),
        ]
        self.refrescar()

    def refrescar(self):
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        r = self._al["resumen"]()
        self._datos.content = fila_datos([
            dato("Productos en tienda", str(r.productos)),
            dato("Piezas en tienda", f"{r.piezas:,}"),
            dato("Vendido en total", tema.dinero(r.vendido)),
            dato("Por pagarle", tema.dinero(r.pendiente),
                 tema.ROSA_MEXICANO if r.pendiente else tema.TINTA),
            dato("Ya se le pagó", tema.dinero(r.pagado)),
        ])
        self._pestanas.controls = [
            boton(titulo, (lambda clave: lambda e: self._elegir(clave))(clave),
                  estilo="primario" if clave == self._seccion else "secundario",
                  ancho=130 if tema.compacto() else 150, alto=44)
            for clave, titulo in _SECCIONES
        ]
        self._contenido.content = getattr(self, f"_seccion_{self._seccion}")()

    def mostrar_error(self, mensaje):
        self._aviso.mostrar(mensaje, "error")

    def _ver_mas(self):
        self._limite += tabla.PAGINA
        self.refrescar()
        self._actualizar_pantalla()

    def _elegir(self, clave):
        self._seccion = clave
        self._limite = tabla.PAGINA
        self.refrescar()
        self._actualizar_pantalla()

    def _tabla(self, columnas, filas, vacio):
        if not filas:
            return ft.Container(content=texto(vacio, 16, color=tema.TINTA_SUAVE),
                                padding=ft.Padding.symmetric(horizontal=24, vertical=12))
        cuerpo = tabla.cuerpo_con_scroll()
        cuerpo.controls = filas
        return tabla.seccion(columnas, cuerpo)

    def _seccion_productos(self):
        def fila(i, p):
            if p.estado == AGOTADO:
                estado = pildora("Agotado", tema.ERROR_FONDO, tema.ERROR_TEXTO)
            elif p.estado == STOCK_BAJO:
                estado = pildora("Quedan pocos", tema.AVISO_FONDO, tema.AVISO_TEXTO)
            else:
                estado = pildora("Disponible", tema.OK_FONDO, tema.OK_TEXTO)
            return tabla.fila(_COL_PRODUCTOS, [
                texto(p.nombre, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                texto(p.marca, 14, color=tema.TINTA_SUAVE, max_lines=1,
                      overflow=ft.TextOverflow.ELLIPSIS),
                texto(tema.dinero(p.precio)),
                texto(str(p.existencia), negrita=True),
                estado,
            ], i, alto=52)

        filas = tabla.paginar(self._al["productos"](), fila, self._limite, self._ver_mas)
        return self._tabla(_COL_PRODUCTOS, filas, "Todavía no tiene productos en la tienda.")

    def _seccion_ventas(self):
        def fila(i, v):
            pago = pildora_pago(v.forma_pago)
            pagado = (pildora("Sí", tema.OK_FONDO, tema.OK_TEXTO) if v.pagado
                      else pildora("Pendiente", tema.AVISO_FONDO, tema.AVISO_TEXTO))
            return tabla.fila(_COL_VENTAS, [
                texto(fecha_corta(v.fecha_hora), 14, color=tema.TINTA_SUAVE),
                texto(v.producto, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                texto(str(v.cantidad)),
                pago,
                texto(tema.dinero(v.le_toca), negrita=True),
                pagado,
            ], i, alto=52)

        filas = tabla.paginar(self._al["ventas"](), fila, self._limite, self._ver_mas)
        return self._tabla(_COL_VENTAS, filas, "Todavía no se ha vendido nada suyo.")

    def _seccion_marcas(self):
        marcas = self._proveedor.marcas
        if marcas:
            filas = [ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.SELL_OUTLINED, size=22, color=tema.acento(i)),
                    texto(m.nombre, 18, True, expand=True),
                    texto(f"{m.productos} producto{'' if m.productos == 1 else 's'} en tienda", 15,
                          color=tema.TINTA_SUAVE),
                ], spacing=14),
                padding=ft.Padding.symmetric(horizontal=24, vertical=10),
            ) for i, m in enumerate(marcas)]
        else:
            filas = [ft.Container(content=texto("Todavía no tiene marcas registradas.", 16,
                                                color=tema.TINTA_SUAVE),
                                  padding=ft.Padding.symmetric(horizontal=24, vertical=12))]
        agregar = ft.Container(
            content=ft.Column([
                self._aviso.control,
                ft.Row([self._nueva_marca,
                        boton("Agregar marca",
                              lambda e: self._al_agregar_marca(self._nueva_marca.value or ""),
                              alto=48, ancho=160)], spacing=12),
            ], spacing=8, tight=True),
            padding=ft.Padding.only(left=24, right=24, top=4, bottom=8),
        )
        return ft.Column([agregar, *filas], spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)

    def _seccion_pagos(self):
        filas = []
        for i, c in enumerate(self._al["pagos"]()):
            periodo = (fecha_corta(c.periodo_inicio)[:10] if c.periodo_inicio[:10] == c.periodo_fin[:10]
                       else f"{fecha_corta(c.periodo_inicio)[:10]} al {fecha_corta(c.periodo_fin)[:10]}")
            filas.append(tabla.fila(_COL_PAGOS, [
                texto(fecha_corta(c.fecha_pago), 14),
                texto(periodo, 14, color=tema.TINTA_SUAVE),
                texto(str(c.piezas)),
                texto(tema.dinero(c.monto), negrita=True),
            ], i, alto=52))
        return self._tabla(_COL_PAGOS, filas, "Todavía no se le ha pagado nada.")
