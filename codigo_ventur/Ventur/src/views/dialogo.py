"""Diálogo de formulario genérico: campos, aviso de error y botones Cancelar / Guardar."""
import flet as ft

from . import tema
from .componentes import Aviso, boton, texto


class DialogoFormulario:
    """campos: {clave: control}. filas: controles a mostrar (ya acomodados).
    al_guardar(datos) devuelve un mensaje de error, o None si todo salió bien."""

    def __init__(self, ventana, titulo, campos, filas, al_guardar, ancho=560,
                 texto_guardar="Guardar", aviso_inicial=None):
        self._ventana = ventana
        self._campos = campos
        self._al_guardar = al_guardar
        self.aviso = Aviso()
        if aviso_inicial:
            self.aviso.mostrar(aviso_inicial, "aviso")

        contenido = ft.Column(
            [self.aviso.control, *filas],
            spacing=16,
            tight=True,
            width=ancho,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self._dialogo = ft.AlertDialog(
            modal=True,
            title=texto(titulo, 26, True),
            content=contenido,
            actions=[
                boton("Cancelar", lambda e: ventana.cerrar_dialogo(), estilo="secundario",
                      ancho=130, alto=48),
                boton(texto_guardar, self._guardar, alto=48),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=tema.TARJETA,
        )
        ventana.mostrar_dialogo(self._dialogo)

    def _guardar(self, e):
        datos = {clave: (control.value or "") for clave, control in self._campos.items()}
        error = self._al_guardar(datos)
        if error:
            self.aviso.mostrar(error, "error")
        else:
            self._ventana.cerrar_dialogo()
