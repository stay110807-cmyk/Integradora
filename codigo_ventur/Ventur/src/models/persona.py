class Persona:
    """Clase padre de la jerarquía de personas del bazar (HERENCIA).

    Empleado y Proveedor heredan de Persona los datos que comparten: id, nombre,
    teléfono, correo y si están activos. Los atributos son privados (doble guion bajo),
    así que solo se leen y se cambian por medio del constructor, los getters (@property)
    y los setters, que validan el dato antes de guardarlo (ENCAPSULAMIENTO).
    """

    def __init__(self, id_persona: int, nombre: str, telefono: str = "", correo: str = "",
                 activo: bool = True):
        self.__id = id_persona
        self.nombre = nombre
        self.telefono = telefono
        self.correo = correo
        self.activo = activo

    @property
    def id(self) -> int:
        return self.__id

    @property
    def nombre(self) -> str:
        return self.__nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        valor = (valor or "").strip()
        if not valor:
            raise ValueError("El nombre no puede quedar vacío.")
        self.__nombre = valor

    @property
    def telefono(self) -> str:
        return self.__telefono

    @telefono.setter
    def telefono(self, valor: str) -> None:
        self.__telefono = (valor or "").strip()

    @property
    def correo(self) -> str:
        return self.__correo

    @correo.setter
    def correo(self, valor: str) -> None:
        self.__correo = (valor or "").strip()

    @property
    def activo(self) -> bool:
        return self.__activo

    @activo.setter
    def activo(self, valor: bool) -> None:
        self.__activo = bool(valor)

    def tipo(self) -> str:
        """POLIMORFISMO: cada clase hija sobrescribe este método con su propio tipo."""
        raise NotImplementedError("Cada clase hija debe decir qué tipo de persona es.")

    def contacto(self) -> str:
        return " · ".join(x for x in (self.telefono, self.correo) if x) or "Sin teléfono ni correo"

    def descripcion(self) -> str:
        """POLIMORFISMO: la clase padre da una descripción general; las hijas la sobrescriben."""
        return f"{self.tipo()}: {self.nombre}"

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id}, nombre={self.nombre!r})"
