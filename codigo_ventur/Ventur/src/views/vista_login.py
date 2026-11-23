"""Vista: inicio de sesión (Ventur_Mockup_Login.svg)."""
import flet as ft

from . import tema
from .componentes import Aviso, boton, campo, espacio, papel_picado, texto


class VistaLogin:
    def __init__(self, eslogan, al_entrar):
        self._al_entrar = al_entrar
        self._aviso = Aviso()
        self._usuario = campo("Tu usuario", autofocus=True, al_enviar=self._entrar)
        self._contrasena = campo("Tu contraseña", clave=True, al_enviar=self._entrar)

        tarjeta = ft.Container(
            width=450,
            padding=ft.Padding.all(40),
            bgcolor=tema.TARJETA,
            border=ft.Border.all(1, tema.BORDE),
            border_radius=ft.BorderRadius.all(10),
            content=ft.Column(
                [
                    ft.Row([ft.Image(src="catrina.svg", width=96, height=105),
                            ft.Image(src="logo_oscuro_login.png", width=117, height=88)],
                           spacing=20, alignment=ft.MainAxisAlignment.CENTER,
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Row([texto(eslogan, 15, color=tema.TINTA_SUAVE)],
                           alignment=ft.MainAxisAlignment.CENTER),
                    espacio(18),
                    texto("Iniciar sesión", 28, True),
                    espacio(2),
                    self._aviso.control,
                    texto("Usuario", 16, True),
                    self._usuario,
                    espacio(6),
                    texto("Contraseña", 16, True),
                    self._contrasena,
                    espacio(14),
                    boton("Entrar", self._entrar, alto=52, tam=17),
                    espacio(6),
                    ft.Row([texto("Funciona sin conexión a internet", 14, color=tema.TINTA_SUAVE)],
                           alignment=ft.MainAxisAlignment.CENTER),
                ],
                spacing=6,
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )
        # Franja rosa mexicano arriba de la tarjeta (el fondo rosa asoma 6 px).
        tarjeta_con_franja = ft.Container(content=tarjeta, bgcolor=tema.ROSA_MEXICANO,
                                          padding=ft.Padding.only(top=6),
                                          border_radius=ft.BorderRadius.all(12))
        self.control = ft.Container(
            bgcolor=tema.FONDO,
            expand=True,
            padding=ft.Padding.symmetric(horizontal=40, vertical=0),
            content=ft.Column(
                [
                    papel_picado(alto=40, banderas=16),
                    # Con scroll, la tarjeta sigue siendo usable cuando el teclado ocupa
                    # media pantalla.
                    ft.Column([tarjeta_con_franja], scroll=ft.ScrollMode.AUTO, expand=True,
                              alignment=ft.MainAxisAlignment.CENTER,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                ],
                spacing=0,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
        )

    def _entrar(self, e):
        self._al_entrar(self._usuario.value or "", self._contrasena.value or "")

    def mostrar_error(self, mensaje):
        """El controlador lo llama cuando las credenciales no son válidas."""
        self._aviso.mostrar(mensaje, "error")
        self._contrasena.value = ""
