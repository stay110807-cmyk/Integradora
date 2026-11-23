"""Vista: módulo Empleados (altas, edición, bajas y reactivación)."""
import flet as ft

from models.usuario import Rol

from . import tabla, tema
from .componentes import boton, campo, con_etiqueta, pildora, selector, texto
from .dialogo import DialogoFormulario
from .tabla import Columna
from .vista_base import VistaBase

_COLUMNAS = [
    Columna("Nombre", 3),
    Columna("Usuario", 2),
    Columna("Rol", 2),
    Columna("Teléfono", 2),
    Columna("Correo", 3),
    Columna("Estado", 2),
    Columna("Acciones", 3, "centro"),
]


class VistaEmpleados(VistaBase):
    """al_listar() -> [Empleado]; al_nuevo(); al_editar(empleado);
    al_cambiar_activo(empleado) da de baja o reactiva."""

    def __init__(self, modulo, al_volver, al_listar, al_nuevo, al_editar, al_cambiar_activo):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar
        self._al_editar = al_editar
        self._al_cambiar_activo = al_cambiar_activo

        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)
        superior = ft.Row(
            [
                texto("Las bajas no se borran: así se conservan sus ventas y movimientos.",
                      16, color=tema.TINTA_SUAVE, expand=True),
                boton("Nuevo empleado", lambda e: al_nuevo(), alto=48),
            ],
            spacing=16,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.cuerpo.controls = [
            ft.Container(content=superior,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            tabla.seccion(_COLUMNAS, self._filas),
            ft.Container(content=self._resumen,
                         padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self.refrescar()

    def refrescar(self):
        empleados = self._al_listar()
        self._filas.controls = [self._fila(i, e) for i, e in enumerate(empleados)]
        activos = sum(1 for e in empleados if e.activo)
        bajas = len(empleados) - activos
        self._resumen.value = (f"{activos} activo{'' if activos == 1 else 's'}"
                               + (f" · {bajas} dado{'' if bajas == 1 else 's'} de baja"
                                  if bajas else ""))

    def _fila(self, indice, e):
        gris = tema.TINTA if e.activo else tema.TINTA_SUAVE
        if e.activo:
            estado = pildora("Activo", tema.OK_FONDO, tema.OK_TEXTO)
            accion = boton("Dar de baja", lambda ev: self._al_cambiar_activo(e),
                           estilo="peligro", alto=32, tam=14)
        else:
            estado = pildora("Baja", tema.CAMPO_SOLO_LECTURA, tema.TINTA_SUAVE)
            accion = boton("Reactivar", lambda ev: self._al_cambiar_activo(e),
                           estilo="secundario", alto=32, tam=14)
        return tabla.fila(_COLUMNAS, [
            texto(e.nombre, negrita=True, color=gris, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(e.usuario, color=gris),
            texto(e.rol.value, color=gris),
            texto(e.telefono or "—", 14, color=tema.TINTA_SUAVE),
            texto(e.correo or "—", 14, color=tema.TINTA_SUAVE, max_lines=1,
                  overflow=ft.TextOverflow.ELLIPSIS),
            estado,
            ft.Row([boton("Editar", lambda ev: self._al_editar(e), estilo="secundario",
                          ancho=88, alto=32, tam=14), accion],
                   spacing=8, tight=True),
        ], indice, alto=60)


def formulario_empleado(ventana, empleado, al_guardar):
    """empleado = None para alta. al_guardar(datos) -> error o None."""
    nuevo = empleado is None
    e = empleado
    campos = {
        "nombre": campo("Ej. Luis Hernández", "" if nuevo else e.nombre, autofocus=True),
        "usuario": campo("Ej. luis", "" if nuevo else e.usuario, expand=True),
        "rol": selector([(Rol.EMPLEADO.value, "Empleado"), (Rol.ADMIN.value, "Administrador")],
                        Rol.EMPLEADO.value if nuevo else e.rol.value, expand=True),
        "contrasena": campo("Mínimo 6 caracteres" if nuevo else "Déjala vacía para no cambiarla",
                            clave=True),
        "telefono": campo("Ej. 618 123 4567", "" if nuevo else e.telefono, expand=True,
                          teclado=ft.KeyboardType.PHONE),
        "correo": campo("Ej. luis@correo.com", "" if nuevo else e.correo, expand=True,
                        teclado=ft.KeyboardType.EMAIL),
        "direccion": campo("Calle, número y colonia", "" if nuevo else e.direccion),
    }
    filas = [
        con_etiqueta("Nombre completo", campos["nombre"]),
        ft.Row([con_etiqueta("Usuario para entrar", campos["usuario"], expand=True),
                con_etiqueta("Rol", campos["rol"], expand=True)], spacing=16,
               vertical_alignment=ft.CrossAxisAlignment.START),
        con_etiqueta("Contraseña" if nuevo else "Nueva contraseña", campos["contrasena"]),
        ft.Row([con_etiqueta("Teléfono", campos["telefono"], expand=True),
                con_etiqueta("Correo", campos["correo"], expand=True)], spacing=16),
        con_etiqueta("Dirección", campos["direccion"]),
    ]
    titulo = "Nuevo empleado" if nuevo else "Editar empleado"
    return DialogoFormulario(ventana, titulo, campos, filas, al_guardar, ancho=600)
