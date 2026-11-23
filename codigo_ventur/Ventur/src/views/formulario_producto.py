"""Vista: diálogo para crear o editar un producto (flujo "Formulario" del mapa de navegación)."""
import flet as ft

from . import tema
from .componentes import Aviso, boton, campo, con_etiqueta, selector, texto


class FormularioProducto:
    """Diálogo modal. al_guardar(datos) devuelve un mensaje de error, o None si todo salió bien.

    datos: diccionario con los valores iniciales (vacío para un producto nuevo).
    marcas: lista de OpcionMarca para el selector de marca.
    """

    def __init__(self, ventana, titulo, datos, marcas, al_guardar):
        self._ventana = ventana
        self._al_guardar = al_guardar
        self._aviso = Aviso()

        opciones_marca = [(str(m.id), m.etiqueta) for m in marcas]
        self._campos = {
            "nombre": campo("Ej. Camisa Deportiva M", datos.get("nombre", ""), autofocus=True),
            "codigo": campo("Escanéalo o déjalo vacío", datos.get("codigo", ""), expand=True),
            "id_marca": selector(opciones_marca, datos.get("id_marca") or None,
                                 sugerencia="Elige la marca", expand=True),
            "descripcion": campo("Ej. Algodón, talla M", datos.get("descripcion", "")),
            "precio": campo("0.00", datos.get("precio", ""), expand=True,
                            teclado=ft.KeyboardType.NUMBER),
            "existencia": campo("0", datos.get("existencia", ""), expand=True,
                                teclado=ft.KeyboardType.NUMBER),
        }
        if not marcas:
            self._aviso.mostrar("Todavía no hay marcas registradas. Da de alta un proveedor "
                                "y su marca antes de crear productos.", "aviso")

        c = self._campos
        contenido = ft.Column(
            [
                self._aviso.control,
                con_etiqueta("Nombre", c["nombre"]),
                ft.Row([con_etiqueta("Código de barras", c["codigo"], expand=True),
                        con_etiqueta("Marca · proveedor", c["id_marca"], expand=True)],
                       spacing=16, vertical_alignment=ft.CrossAxisAlignment.START),
                con_etiqueta("Descripción", c["descripcion"]),
                ft.Row([con_etiqueta("Precio de venta", c["precio"], expand=True),
                        con_etiqueta("Existencia", c["existencia"], expand=True)], spacing=16),
            ],
            spacing=16,
            tight=True,
            width=560,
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
                boton("Guardar", self._guardar, ancho=150, alto=48),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=tema.TARJETA,
        )
        ventana.mostrar_dialogo(self._dialogo)

    def _guardar(self, e):
        datos = {clave: (control.value or "") for clave, control in self._campos.items()}
        error = self._al_guardar(datos)
        if error:
            self._aviso.mostrar(error, "error")
        else:
            self._ventana.cerrar_dialogo()
