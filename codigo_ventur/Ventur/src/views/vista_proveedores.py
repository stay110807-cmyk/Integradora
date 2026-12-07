import flet as ft

from . import tabla, tema
from .componentes import boton, campo, con_etiqueta, pildora, texto
from .dialogo import DialogoFormulario
from .tabla import Columna
from .vista_base import VistaBase

_COLUMNAS = [
    Columna("Emprendedor", 3),
    Columna("Marcas", 4),
    Columna("Teléfono", 2, en_vertical=False),
    Columna("Productos", 2, "centro"),
    Columna("Estado", 2, en_vertical=False),
    Columna("Acciones", 3, "centro"),
]


def _texto_marcas(proveedor):
    if not proveedor.marcas:
        return "Sin marcas"
    return ", ".join(m.nombre for m in proveedor.marcas)


class VistaProveedores(VistaBase):
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_listar, al_nuevo, al_editar, al_ver):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar
        self._al_editar = al_editar
        self._al_ver = al_ver

        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)
        superior = ft.Row(
            [
                texto("Toca el nombre de un emprendedor para ver sus productos, ventas, marcas y pagos.",
                      16, color=tema.TINTA_SUAVE, expand=True),
                boton("Nuevo emprendedor", lambda e: al_nuevo(), alto=48),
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
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        proveedores = self._al_listar()
        self._filas.controls = [self._fila(i, p) for i, p in enumerate(proveedores)]
        activos = sum(1 for p in proveedores if p.activo)
        marcas = sum(len(p.marcas) for p in proveedores if p.activo)
        bajas = len(proveedores) - activos
        self._resumen.value = (f"{activos} emprendedor{'' if activos == 1 else 'es'} · "
                               f"{marcas} marca{'' if marcas == 1 else 's'}"
                               + (f" · {bajas} dado{'' if bajas == 1 else 's'} de baja"
                                  if bajas else ""))

    def _fila(self, indice, p):
        gris = tema.TINTA if p.activo else tema.TINTA_SUAVE
        productos = sum(m.productos for m in p.marcas)
        nombre = ft.Container(
            content=ft.Row([
                texto(p.nombre, negrita=True, color=gris, max_lines=1,
                      overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, size=20, color=tema.TINTA_SUAVE),
            ], spacing=4),
            on_click=lambda e: self._al_ver(p),
            padding=ft.Padding.only(right=8),
        )
        estado = (pildora("Activo", tema.OK_FONDO, tema.OK_TEXTO) if p.activo
                  else pildora("Baja", tema.CAMPO_SOLO_LECTURA, tema.TINTA_SUAVE))
        return tabla.fila(_COLUMNAS, [
            nombre,
            texto(_texto_marcas(p), 14, color=tema.TINTA_SUAVE, max_lines=2,
                  overflow=ft.TextOverflow.ELLIPSIS),
            texto(p.telefono or "—", 14, color=tema.TINTA_SUAVE),
            texto(str(productos), negrita=True, color=gris),
            estado,
            ft.Row([boton("Abrir", lambda e: self._al_ver(p), ancho=70, alto=32, tam=14),
                    boton("Editar", lambda e: self._al_editar(p), estilo="secundario",
                          ancho=76, alto=32, tam=14)],
                   spacing=8, tight=True),
        ], indice, alto=60)


def formulario_proveedor(ventana, proveedor, al_guardar):
    nuevo = proveedor is None
    p = proveedor
    campos = {
        "nombre": campo("Ej. María Pérez", "" if nuevo else p.nombre, autofocus=True),
        "telefono": campo("Ej. 618 123 4567", "" if nuevo else p.telefono, expand=True,
                          teclado=ft.KeyboardType.PHONE, solo_numeros=True),
        "correo": campo("Ej. maria@correo.com", "" if nuevo else p.correo, expand=True,
                        teclado=ft.KeyboardType.EMAIL),
    }
    filas = [con_etiqueta("Nombre del emprendedor", campos["nombre"])]
    if nuevo:
        campos["marca"] = campo("Ej. Bordados María")
        filas.append(con_etiqueta("Su primera marca", campos["marca"]))
    filas += [
        ft.Row([con_etiqueta("Teléfono", campos["telefono"], expand=True),
                con_etiqueta("Correo", campos["correo"], expand=True)], spacing=16),
    ]
    titulo = "Nuevo emprendedor" if nuevo else "Editar emprendedor"
    return DialogoFormulario(ventana, titulo, campos, filas, al_guardar, ancho=600)
