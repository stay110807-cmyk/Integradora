"""Vista: módulo Respaldo y restauración."""
import flet as ft

from . import tabla, tema
from .componentes import Aviso, boton, pildora, texto
from .tabla import Columna
from .vista_base import VistaBase

_COLUMNAS = [
    Columna("Fecha", 3),
    Columna("Tipo", 3),
    Columna("Tamaño", 2, "der"),
    Columna("Acciones", 2, "centro"),
]


class VistaRespaldo(VistaBase):
    """al_listar() -> [Respaldo]; al_crear(); al_restaurar(respaldo); carpeta: texto."""

    def __init__(self, modulo, al_volver, al_listar, al_crear, al_restaurar, carpeta):
        super().__init__(modulo, al_volver)
        self._al_listar = al_listar
        self._al_restaurar = al_restaurar

        self.aviso = Aviso()
        self._filas = tabla.cuerpo_con_scroll()
        self._resumen = texto("", 15, color=tema.TINTA_SUAVE)
        superior = ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [texto("Haz un respaldo al cerrar el día.", 18, True),
                             texto("Restaurar regresa toda la información (productos, ventas, "
                                   "empleados) a como estaba en ese respaldo. Antes de restaurar "
                                   "se guarda solo un respaldo automático de cómo estaba.", 15,
                                   color=tema.TINTA_SUAVE)],
                            spacing=4, expand=True),
                        boton("Crear respaldo ahora", lambda e: al_crear(), alto=52),
                    ],
                    spacing=24,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self.aviso.control,
            ],
            spacing=16,
        )
        self.cuerpo.controls = [
            ft.Container(content=superior,
                         padding=ft.Padding.only(left=24, right=24, top=24, bottom=20)),
            tabla.seccion(_COLUMNAS, self._filas),
            ft.Container(
                content=ft.Column([self._resumen,
                                   texto(f"Carpeta: {carpeta}", 13, color=tema.TINTA_SUAVE,
                                         selectable=True)], spacing=4),
                padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self.refrescar()

    def refrescar(self):
        respaldos = self._al_listar()
        self._filas.controls = [self._fila(i, r) for i, r in enumerate(respaldos)]
        n = len(respaldos)
        self._resumen.value = (f"{n} respaldo{'' if n == 1 else 's'} guardado{'' if n == 1 else 's'} "
                               "(se conservan los 30 más recientes)"
                               if respaldos else "Todavía no hay respaldos.")

    def _fila(self, indice, r):
        if r.automatico:
            tipo = pildora("Automático (antes de restaurar)", tema.AVISO_FONDO, tema.AVISO_TEXTO)
        else:
            tipo = pildora("Manual", tema.OK_FONDO, tema.OK_TEXTO)
        return tabla.fila(_COLUMNAS, [
            texto(r.fecha_texto, negrita=True),
            tipo,
            texto(f"{r.tamano_kb:,.1f} KB", color=tema.TINTA_SUAVE),
            boton("Restaurar", lambda e: self._al_restaurar(r), estilo="secundario",
                  ancho=120, alto=32, tam=14),
        ], indice, alto=56)
