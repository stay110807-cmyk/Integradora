import flet as ft

from . import tema
from .componentes import boton, papel_picado, texto


class VistaBase:
    """Clase padre de todas las pantallas de módulo (HERENCIA).

    Arma lo que comparten: papel picado, botón Volver, título del módulo y la tarjeta
    blanca (self.cuerpo) donde cada clase hija pone su contenido. Las hijas
    (VistaProductos, VistaCaja, VistaEmpleados, VistaProveedores, etc.) sobrescriben
    refrescar() y, si lo necesitan, ajustar_teclado() (POLIMORFISMO): el controlador llama
    vista.refrescar() sin saber qué pantalla es, y cada una se vuelve a dibujar a su manera.
    """

    def __init__(self, modulo, al_volver, texto_volver=None):
        compacto = tema.compacto()
        self._barra = ft.Row(
            [
                boton(texto_volver or ("Volver" if compacto else "Volver al panel"),
                      lambda e: al_volver(),
                      estilo="oscuro", ancho=120 if compacto else 200, alto=52),
                ft.Column(
                    [texto(modulo.titulo, 26 if compacto else 32, True),
                     texto(modulo.descripcion, 15 if compacto else 17, color=tema.TINTA_SUAVE)],
                    spacing=0,
                    expand=True,
                ),
            ],
            spacing=20 if compacto else 30,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self._picado = papel_picado(alto=14, banderas=12 if compacto else 24, separacion=6)
        margen = 16 if compacto else 40
        self.cuerpo = ft.Column(spacing=0, expand=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        tarjeta = ft.Container(
            content=self.cuerpo,
            bgcolor=tema.TARJETA,
            border=ft.Border.all(1, tema.BORDE),
            border_radius=ft.BorderRadius.all(8),
            expand=True,
        )
        self._margen = margen
        self.control = ft.Container(
            content=ft.Column([self._picado, self._barra, tarjeta], spacing=20, expand=True),
            padding=ft.Padding.only(left=margen, right=margen, top=0, bottom=margen),
            bgcolor=tema.FONDO,
            expand=True,
        )

    def refrescar(self):
        """POLIMORFISMO: método base que cada pantalla hija sobrescribe para recargar sus datos."""

    def ajustar_teclado(self, abierto):
        """Oculta el encabezado cuando el teclado está abierto. Las hijas pueden sobrescribirlo."""
        self._picado.visible = not abierto
        self._barra.visible = not abierto
        abajo = 8 if abierto else self._margen
        self.control.padding = ft.Padding.only(left=self._margen, right=self._margen,
                                               top=8 if abierto else 0, bottom=abajo)
