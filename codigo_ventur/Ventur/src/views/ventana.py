import flet as ft

from . import tema
from .componentes import boton, botones_dialogo, texto

ANCHO_COMPACTO = 1000
ALTO_TECLADO = 80
ALTO_MINIMO = 560


class Ventana:
    def __init__(self, page: ft.Page, titulo: str):
        self.page = page
        page.title = titulo
        page.padding = 0
        page.spacing = 0
        page.bgcolor = tema.FONDO
        page.theme_mode = ft.ThemeMode.LIGHT
        self._tamano_de_escritorio(page)

        self._raiz = ft.Container(expand=True, bgcolor=tema.FONDO)
        page.add(ft.SafeArea(content=self._raiz, expand=True))
        self.vista_actual = None
        self.al_girar = None
        self.al_regresar = None
        self._teclado = False
        self.selector_archivos = ft.FilePicker()

        tema.disposicion["compacto"] = self._es_compacto(page.width)
        tema.disposicion["al_enfocar"] = self._al_enfocar_campo
        page.on_resize = self._al_redimensionar
        page.on_media_change = self._al_cambiar_medios
        page.on_view_pop = self._al_presionar_atras

    @staticmethod
    def _es_compacto(ancho):
        return bool(ancho) and ancho < ANCHO_COMPACTO

    def _al_redimensionar(self, e):
        compacto = self._es_compacto(e.width)
        if compacto != tema.compacto():
            tema.disposicion["compacto"] = compacto
            if self.al_girar:
                self.al_girar()
                return
        if e.height:
            self._cambiar_teclado(e.height < ALTO_MINIMO)

    def _al_cambiar_medios(self, e):
        medios = e if hasattr(e, "view_insets") else self.page.media
        teclado = bool(medios and medios.view_insets and medios.view_insets.bottom > ALTO_TECLADO)
        alto = getattr(getattr(medios, "size", None), "height", None) if medios else None
        if alto:
            teclado = teclado or alto < ALTO_MINIMO
        self._cambiar_teclado(teclado)

    def _al_enfocar_campo(self, enfocado):
        if self.page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS):
            self._cambiar_teclado(enfocado)

    def _cambiar_teclado(self, teclado):
        if teclado == self._teclado:
            return
        self._teclado = teclado
        if hasattr(self.vista_actual, "ajustar_teclado"):
            self.vista_actual.ajustar_teclado(teclado)
            self.actualizar()

    def _al_presionar_atras(self, e):
        if self.al_regresar:
            self.al_regresar()

    @staticmethod
    def _tamano_de_escritorio(page):
        try:
            page.window.width = 1280
            page.window.height = 800
        except Exception:
            pass

    def mostrar(self, vista):
        del self.page.views[1:]
        self._raiz.content = vista.control
        self._activar(vista)

    def mostrar_modulo(self, vista):
        contenido = [ft.SafeArea(content=vista.control, expand=True)]
        if len(self.page.views) > 1:
            self.page.views[-1].controls = contenido
        else:
            self.page.views.append(ft.View(route="/modulo", controls=contenido, padding=0,
                                           spacing=0, bgcolor=tema.FONDO))
        self._activar(vista)

    def _activar(self, vista):
        self.vista_actual = vista
        if self._teclado and hasattr(vista, "ajustar_teclado"):
            vista.ajustar_teclado(True)
        self.actualizar()

    def actualizar(self):
        try:
            self.page.update()
        except Exception:
            pass

    def mostrar_dialogo(self, dialogo):
        self.page.show_dialog(dialogo)

    def cerrar_dialogo(self):
        self.page.pop_dialog()
        self.actualizar()

    def avisar(self, titulo, mensaje):
        dialogo = ft.AlertDialog(
            title=texto(titulo, 22, True),
            content=texto(mensaje, 16),
            actions=[boton("Aceptar", lambda e: self.cerrar_dialogo(), ancho=120, alto=44)],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=tema.TARJETA,
        )
        self.mostrar_dialogo(dialogo)

    def confirmar(self, titulo, mensaje, texto_boton, al_confirmar, peligro=False):
        def aceptar(e):
            self.cerrar_dialogo()
            al_confirmar()

        dialogo = ft.AlertDialog(
            modal=True,
            title=texto(titulo, 22, True),
            content=ft.Container(content=texto(mensaje, 16), width=480),
            actions=[botones_dialogo(
                boton("Cancelar", lambda e: self.cerrar_dialogo(), estilo="secundario",
                      ancho=150, alto=52),
                boton(texto_boton, aceptar, estilo="peligro" if peligro else "primario",
                      ancho=170, alto=52),
            )],
            actions_alignment=ft.MainAxisAlignment.END,
            actions_padding=ft.Padding.only(left=24, right=24, top=12, bottom=24),
            bgcolor=tema.TARJETA,
        )
        self.mostrar_dialogo(dialogo)
