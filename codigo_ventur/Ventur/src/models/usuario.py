"""Modelo: usuario de la sesión y su rol."""
from dataclasses import dataclass
from enum import Enum


class Rol(Enum):
    ADMIN = "Administrador"
    EMPLEADO = "Empleado"


@dataclass(frozen=True)
class Usuario:
    usuario: str          # nombre con el que inicia sesión (ej. "admin")
    nombre: str           # nombre para mostrar (ej. "Rosa")
    rol: Rol
    id_empleado: int = 0  # llave de la tabla empleados (para ventas y movimientos)

    @property
    def es_admin(self) -> bool:
        return self.rol is Rol.ADMIN

    def descripcion(self, titulos_modulos) -> str:
        """Línea que aparece bajo el saludo del panel."""
        if self.es_admin:
            return "Administrador · acceso completo"
        titulos = list(titulos_modulos)
        if len(titulos) > 1:
            return f"Acceso: {', '.join(titulos[:-1])} y {titulos[-1]}"
        return f"Acceso: {titulos[0]}" if titulos else "Sin módulos asignados"
