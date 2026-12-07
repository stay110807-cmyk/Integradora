from dataclasses import dataclass
from typing import List

from .usuario import Rol


@dataclass(frozen=True)
class Modulo:
    id: str
    titulo: str
    descripcion: str
    solo_admin: bool = False


class RepositorioModulos:
    _MODULOS = [
        Modulo("productos", "Productos", "Todo lo que hay en la tienda."),
        Modulo("caja", "Caja", "Aquí cobras tus ventas."),
        Modulo("movimientos", "Movimientos", "Lo que entra y sale de la tienda."),
        Modulo("alertas", "Alertas de stock", "Lo que se está acabando.", True),
        Modulo("empleados", "Empleados", "Tu equipo de trabajo.", True),
        Modulo("proveedores", "Proveedores y marcas", "Los emprendedores y sus marcas.", True),
        Modulo("historial", "Historial", "Las ventas que has hecho.", True),
        Modulo("cortes", "Corte a proveedores", "Lo que le toca a cada emprendedor.", True),
        Modulo("respaldo", "Respaldo y restauración", "Guarda una copia de tu información.", True),
        Modulo("reporte", "Reporte de existencias", "Cuánto tienes y cuánto vale.", True),
    ]

    def para_rol(self, rol: Rol) -> List[Modulo]:
        return [m for m in self._MODULOS if rol is Rol.ADMIN or not m.solo_admin]
