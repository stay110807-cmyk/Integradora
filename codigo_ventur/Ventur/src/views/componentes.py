import inspect

import flet as ft

from . import tema

_ESTILOS_BOTON = {
    "primario": (tema.ROSA_MEXICANO, tema.BLANCO, None),
    "oscuro": (tema.TINTA, tema.BLANCO, None),
    "secundario": (tema.TARJETA, tema.TINTA, tema.TINTA),
    "peligro": (tema.TARJETA, tema.ROJO, tema.ROJO),
    "campo": (tema.TARJETA, tema.TINTA, tema.CAMPO_BORDE),
    "claro": (tema.TINTA, tema.BLANCO, tema.BLANCO),
}


def texto(valor, tam=16, negrita=False, color=tema.TINTA, **opciones):
    return ft.Text(valor, size=tam, color=color,
                   weight=ft.FontWeight.BOLD if negrita else None, **opciones)


def espacio(alto):
    return ft.Container(height=alto)


def papel_picado(alto=34, banderas=14, separacion=8):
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
            ft.Container(height=2, bgcolor=tema.TINTA),
            ft.Row([bandera(tema.acento(i)) for i in range(banderas)], spacing=separacion),
        ],
        spacing=0,
    )


def boton(contenido, al_click, estilo="primario", ancho=None, alto=44, tam=16):
    fondo, color, borde = _ESTILOS_BOTON[estilo]
    return ft.Container(
        content=ft.Text(contenido, size=tam, weight=ft.FontWeight.BOLD, color=color),
        width=ancho,
        height=alto,
        bgcolor=fondo,
        border=ft.Border.all(2, borde) if borde else None,
        border_radius=ft.BorderRadius.all(6),
        alignment=ft.Alignment.CENTER,
        padding=(ft.Padding.symmetric(horizontal=24, vertical=0)
                 if ancho is None or ancho >= 170 else None),
        ink=True,
        on_click=al_click,
    )


def pildora_pago(forma_pago):
    colores = {"tarjeta": (tema.AVISO_FONDO, tema.AVISO_TEXTO),
               "transferencia": (tema.INFO_FONDO, tema.INFO_TEXTO)}
    fondo, color = colores.get(forma_pago, (tema.OK_FONDO, tema.OK_TEXTO))
    return pildora(forma_pago.capitalize(), fondo, color)


def botones_dialogo(cancelar, accion):
    return ft.Row([cancelar, accion], spacing=64, tight=True,
                  alignment=ft.MainAxisAlignment.END)


def boton_icono(icono, al_click, estilo="campo", tam=40, tam_icono=22):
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
    return ft.Container(
        content=ft.Text(contenido, size=tam, weight=ft.FontWeight.BOLD, color=color),
        bgcolor=fondo,
        border_radius=ft.BorderRadius.all(16),
        padding=ft.Padding.symmetric(horizontal=16, vertical=5),
    )


class Aviso:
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


_FILTROS = {
    "telefono": r"^[0-9 ]*$",
    "entero": r"^[0-9]*$",
    "precio": r"^[0-9]*[.]?[0-9]{0,2}$",
}


def campo(sugerencia="", valor="", clave=False, solo_lectura=False, buscador=False,
          al_cambiar=None, al_enviar=None, teclado=None, autofocus=False, expand=False,
          solo_numeros=False, filtro=None):
    opciones = {}
    if solo_numeros:
        filtro = "telefono"
    if filtro:
        opciones["input_filter"] = ft.InputFilter(regex_string=_FILTROS[filtro], allow=True,
                                                  replacement_string="")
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
        on_focus=lambda e: tema.avisar_foco(True),
        on_blur=lambda e: tema.avisar_foco(False),
        **opciones,
    )


def opciones_selector(opciones):
    return [ft.DropdownOption(key=o[0], text=o[1]) if isinstance(o, tuple)
            else ft.DropdownOption(key=o, text=o) for o in opciones]


def selector(opciones, valor, al_cambiar=None, ancho=220, sugerencia=None, expand=False):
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
    opciones.setdefault("horizontal_alignment", ft.CrossAxisAlignment.STRETCH)
    return ft.Column([texto(etiqueta, 15, True), control], spacing=6, **opciones)


def dato(titulo, valor, color=tema.TINTA):
    return ft.Container(
        content=ft.Column([texto(titulo, 14, color=tema.TINTA_SUAVE), texto(valor, 24, True, color)],
                          spacing=2, tight=True),
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        border=ft.Border.all(1, tema.BORDE),
        border_radius=ft.BorderRadius.all(8),
        bgcolor=tema.FONDO,
        expand=True,
    )


def fila_datos(datos):
    if not tema.compacto():
        return ft.Row(datos, spacing=16)
    filas = [ft.Row(datos[i:i + 3], spacing=12) for i in range(0, len(datos), 3)]
    return ft.Column(filas, spacing=12)


async def enfocar(control):
    resultado = control.focus()
    if inspect.isawaitable(resultado):
        await resultado
