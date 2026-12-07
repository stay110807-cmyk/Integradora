from enum import Enum


class Rol(Enum):
    ADMIN = "Administrador"
    EMPLEADO = "Empleado"


class Usuario:
    """La sesión abierta. Atributos privados y de solo lectura (ENCAPSULAMIENTO)."""

    def __init__(self, usuario: str, nombre: str, rol: Rol, id_empleado: int = 0):
        self.__usuario = usuario
        self.__nombre = nombre
        self.__rol = rol
        self.__id_empleado = id_empleado

    @property
    def usuario(self) -> str:
        return self.__usuario

    @property
    def nombre(self) -> str:
        return self.__nombre

    @property
    def rol(self) -> Rol:
        return self.__rol

    @property
    def id_empleado(self) -> int:
        return self.__id_empleado

    def __repr__(self) -> str:
        return f"Usuario(usuario={self.usuario!r}, rol={self.rol.value!r})"

    @property
    def es_admin(self) -> bool:
        return self.rol is Rol.ADMIN

    def descripcion(self, titulos_modulos) -> str:
        if self.es_admin:
            return "Administrador · acceso completo"
        titulos = list(titulos_modulos)
        if len(titulos) > 1:
            return f"Acceso: {', '.join(titulos[:-1])} y {titulos[-1]}"
        return f"Acceso: {titulos[0]}" if titulos else "Sin módulos asignados"
