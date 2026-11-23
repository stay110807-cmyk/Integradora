"""Piezas reutilizables: texto, botón, píldora, aviso, campo y selector."""
import inspect

import flet as ft

from . import tema

# estilo de botón: (fondo, color del texto, color del borde o None)
_ESTILOS_BOTON = {
    "primario": (tema.ROSA_MEXICANO, tema.BLANCO, None),
    "oscuro": (tema.TINTA, tema.BLANCO, None),
    "secundario": (tema.TARJETA, tema.TINTA, tema.TINTA),
    "peligro": (tema.TARJETA, tema.ROJO, tema.ROJO),
    "campo": (tema.TARJETA, tema.TINTA, tema.CAMPO_BORDE),
    "claro": (tema.TINTA, tema.BLANCO, tema.BLANCO),   # sobre el banner oscuro
}


def texto(valor, tam=16, negrita=False, color=tema.TINTA, **opciones):
    return ft.Text(valor, size=tam, color=color,
                   weight=ft.FontWeight.BOLD if negrita else None, **opciones)


def espacio(alto):
    return ft.Container(height=alto)


def papel_picado(alto=34, banderas=14, separacion=8):
    """Tira de papel picado: banderitas de colores colgando de un hilo.

    Cada bandera lleva "recortes" (puntos del color del fondo) como el papel picado real.
    """
    def recorte(tam):
        return ft.Container(width=tam, height=tam, bgcolor=tema.FONDO,
                            border_radius=ft.BorderRadius.all(tam / 2))

    def bandera(color):
        dibujo = ft.Column(
            [ft.Row([recorte(5), recorte(5)], spacing=5, tight=True,
                    alignment=ft.MainAxisAlignment.CENTER),
             recorte(8),
             ft.Row([recorte(4), recorte(4), recorte(4)], spacing=4, tight=True,
                    alignment=ft.MainAxisAlignment.CENTER)],
            spacing=3, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ) if alto >= 30 else None
        return ft.Container(
            content=dibujo,
            bgcolor=color,
            expand=True,
            height=alto,
            alignment=ft.Alignment.CENTER,
            border_radius=ft.BorderRadius.only(bottom_left=alto / 3, bottom_right=alto / 3),
        )

    return ft.Column(
        [
            ft.Container(height=2, bgcolor=tema.TINTA),          # el hilo
            ft.Row([bandera(tema.acento(i)) for i in range(banderas)], spacing=separacion),
        ],
        spacing=0,
    )


def boton(contenido, al_click, estilo="primario", ancho=None, alto=44, tam=16):
    """Botón con esquinas redondeadas. al_click recibe el evento (puede ser async)."""
    fondo, color, borde = _ESTILOS_BOTON[estilo]
    return ft.Container(
        content=ft.Text(contenido, size=tam, weight=ft.FontWeight.BOLD, color=color),
        width=ancho,
        height=alto,
        bgcolor=fondo,
        border=ft.Border.all(2, borde) if borde else None,
        border_radius=ft.BorderRadius.all(6),
        alignment=ft.Alignment.CENTER,
        # En botones angostos el margen de 24 px se comía el espacio del texto y lo
        # empujaba fuera del centro; ahí el texto se centra sin margen.
        padding=(ft.Padding.symmetric(horizontal=24, vertical=0)
                 if ancho is None or ancho >= 110 else None),
        ink=True,
        on_click=al_click,
    )


def boton_icono(icono, al_click, estilo="campo", tam=40, tam_icono=22):
    """Botón cuadrado con un ícono centrado (por ejemplo + y − de la Caja)."""
    fondo, color, borde = _ESTILOS_BOTON[estilo]
    return ft.Container(
        content=ft.Icon(icono, size=tam_icono, color=color),
        width=tam,
        height=tam,
        bgcolor=fondo,
        border=ft.Border.all(2, borde) if borde else None,
        border_radius=ft.BorderRadius.all(6),
        alignment=ft.Alignment.CENTER,
        ink=True,
        on_click=al_click,
    )


def pildora(contenido, fondo, color, tam=14):
    """Etiqueta redonda (estado de un producto, insignias)."""
    return ft.Container(
        content=ft.Text(contenido, size=tam, weight=ft.FontWeight.BOLD, color=color),
        bgcolor=fondo,
        border_radius=ft.BorderRadius.all(16),
        padding=ft.Padding.symmetric(horizontal=16, vertical=5),
    )


class Aviso:
    """Franja de aviso: roja = error, amarilla = advertencia. Empieza oculta."""

    _ESTILOS = {
        "error": (tema.ERROR_FONDO, tema.ERROR_BORDE, tema.ERROR_TEXTO),
        "aviso": (tema.AVISO_FONDO, tema.AVISO_BORDE, tema.AVISO_TEXTO),
    }

    def __init__(self):
        self._texto = ft.Text("", size=15, weight=ft.FontWeight.BOLD)
        self.control = ft.Container(
            content=self._texto,
            padding=ft.Padding.symmetric(horizontal=20, vertical=13),
            border_radius=ft.BorderRadius.all(6),
            visible=False,
        )

    def mostrar(self, mensaje, tipo="error"):
        fondo, borde, color = self._ESTILOS[tipo]
        self._texto.value = mensaje
        self._texto.color = color
        self.control.bgcolor = fondo
        self.control.border = ft.Border.all(1, borde)
        self.control.visible = True

    def ocultar(self):
        self.control.visible = False


def campo(sugerencia="", valor="", clave=False, solo_lectura=False, buscador=False,
          al_cambiar=None, al_enviar=None, teclado=None, autofocus=False, expand=False):
    """Campo de texto con el estilo de los mockups.

    al_cambiar / al_enviar reciben el evento (e.control.value trae el texto).
    clave=True oculta lo escrito y muestra el ojito para revelarlo.
    """
    opciones = {}
    if buscador:
        opciones["prefix_icon"] = ft.Icons.SEARCH
    if teclado is not None:
        opciones["keyboard_type"] = teclado
    if al_cambiar is not None:
        opciones["on_change"] = al_cambiar
    if al_enviar is not None:
        opciones["on_submit"] = al_enviar
    return ft.TextField(
        value=valor,
        hint_text=sugerencia,
        password=clave,
        can_reveal_password=clave,
        read_only=solo_lectura,
        filled=True,
        bgcolor=tema.CAMPO_SOLO_LECTURA if solo_lectura else tema.TARJETA,
        border=tema.borde_campo(),
        text_size=16,
        color=tema.TINTA,
        content_padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        autofocus=autofocus,
        expand=expand,
        **opciones,
    )


def opciones_selector(opciones):
    """Acepta textos ("Ropa") o pares (clave, texto) como ("3", "Hilos Ana · Ana")."""
    return [ft.DropdownOption(key=o[0], text=o[1]) if isinstance(o, tuple)
            else ft.DropdownOption(key=o, text=o) for o in opciones]


def selector(opciones, valor, al_cambiar=None, ancho=220, sugerencia=None, expand=False):
    """Lista desplegable. al_cambiar recibe el evento (e.control.value trae la clave)."""
    extra = {"on_select": al_cambiar} if al_cambiar is not None else {}
    return ft.Dropdown(
        width=None if expand else ancho,
        expand=expand,
        value=valor,
        hint_text=sugerencia,
        options=opciones_selector(opciones),
        border=tema.borde_campo(),
        content_padding=ft.Padding.symmetric(horizontal=16, vertical=14),
        **extra,
    )


def con_etiqueta(etiqueta, control, **opciones):
    """Etiqueta en negritas arriba de un campo."""
    opciones.setdefault("horizontal_alignment", ft.CrossAxisAlignment.STRETCH)
    return ft.Column([texto(etiqueta, 15, True), control], spacing=6, **opciones)


def dato(titulo, valor, color=tema.TINTA):
    """Recuadro con un número importante (totales del Historial y del Reporte)."""
    return ft.Container(
        content=ft.Column([texto(titulo, 14, color=tema.TINTA_SUAVE), texto(valor, 24, True, color)],
                          spacing=2, tight=True),
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        border=ft.Border.all(1, tema.BORDE),
        border_radius=ft.BorderRadius.all(8),
        bgcolor=tema.FONDO,
        expand=True,
    )


async def enfocar(control):
    """Pone el cursor en un campo (focus() es asíncrono en Flet 1.x)."""
    resultado = control.focus()
    if inspect.isawaitable(resultado):
        await resultado
