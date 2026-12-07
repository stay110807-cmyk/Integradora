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
    """Clase hija de VistaBase (HERENCIA)."""

    def __init__(self, modulo, al_volver, al_listar, al_crear, al_restaurar, carpeta,
                 al_exportar, al_importar):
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
                            [texto("Te recomendamos guardar un respaldo al cerrar el día.", 18, True),
                             texto("Si algo sale mal, puedes regresar toda la información a como "
                                   "estaba en un respaldo. Antes de hacerlo, guardamos uno de "
                                   "cómo está ahora, por si acaso.", 15,
                                   color=tema.TINTA_SUAVE)],
                            spacing=4, expand=True),
                        boton("Guardar respaldo ahora", lambda e: al_crear(), alto=52),
                    ],
                    spacing=24,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    [
                        ft.Column(
                            [texto("¿Lo quieres fuera de la tablet?", 16, True),
                             texto("Expórtalo para pasarlo a una USB, a Drive o por WhatsApp. "
                                   "Con «Importar» cargas uno que guardaste antes.", 14,
                                   color=tema.TINTA_SUAVE)],
                            spacing=2, expand=True),
                        boton("Exportar", al_exportar, estilo="secundario", ancho=130, alto=44),
                        boton("Importar", al_importar, estilo="secundario", ancho=130, alto=44),
                    ],
                    spacing=12,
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
                content=ft.Column([self._resumen] + ([
                                   texto(f"Se guardan en: {carpeta}", 13, color=tema.TINTA_SUAVE,
                                         selectable=True)] if carpeta else []), spacing=4),
                padding=ft.Padding.only(left=24, right=24, top=14, bottom=24)),
        ]
        self.refrescar()

    def refrescar(self):
        """POLIMORFISMO: sobrescribe VistaBase.refrescar()."""
        respaldos = self._al_listar()
        self._filas.controls = [self._fila(i, r) for i, r in enumerate(respaldos)]
        n = len(respaldos)
        self._resumen.value = (f"{n} respaldo{'' if n == 1 else 's'} guardado{'' if n == 1 else 's'} "
                               "· se guardan los 30 más recientes"
                               if respaldos else "Aún no hay respaldos guardados.")

    def _fila(self, indice, r):
        if r.automatico:
            tipo = pildora("Automático", tema.AVISO_FONDO, tema.AVISO_TEXTO)
        else:
            tipo = pildora("Manual", tema.OK_FONDO, tema.OK_TEXTO)
        return tabla.fila(_COLUMNAS, [
            texto(r.fecha_texto, negrita=True),
            tipo,
            texto(f"{r.tamano_kb:,.1f} KB", color=tema.TINTA_SUAVE),
            boton("Restaurar", lambda e: self._al_restaurar(r), estilo="secundario",
                  ancho=120, alto=32, tam=14),
        ], indice, alto=56)
