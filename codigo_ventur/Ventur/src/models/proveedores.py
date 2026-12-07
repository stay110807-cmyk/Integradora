from typing import List, Optional

from . import validacion
from .base_datos import ahora, transaccion
from .persona import Persona

TIPOS_TELEFONO = ("Teléfono", "WhatsApp", "Celular")
TIPO_CORREO = "Correo"


class Marca:
    def __init__(self, id_marca: int, nombre: str, productos: int = 0):
        self.__id = id_marca
        self.__nombre = nombre
        self.__productos = productos

    @property
    def id(self) -> int:
        return self.__id

    @property
    def nombre(self) -> str:
        return self.__nombre

    @property
    def productos(self) -> int:
        return self.__productos


class Proveedor(Persona):
    """Clase hija de Persona (HERENCIA): el emprendedor que deja sus marcas en el bazar."""

    def __init__(self, id_proveedor: int, nombre: str, fecha_ingreso: str, activo: bool = True,
                 telefono: str = "", correo: str = "", marcas: Optional[List[Marca]] = None):
        super().__init__(id_proveedor, nombre, telefono, correo, activo)
        self.__fecha_ingreso = fecha_ingreso
        self.__marcas = list(marcas or [])

    @property
    def fecha_ingreso(self) -> str:
        return self.__fecha_ingreso

    @property
    def marcas(self) -> List[Marca]:
        return list(self.__marcas)

    def agregar_marca(self, marca: Marca) -> None:
        self.__marcas.append(marca)

    def tipo(self) -> str:
        """POLIMORFISMO: sobrescribe Persona.tipo()."""
        return "Emprendedor"

    def descripcion(self) -> str:
        """POLIMORFISMO: sobrescribe Persona.descripcion()."""
        cuantas = len(self.__marcas)
        return f"{self.tipo()} · {cuantas} marca{'' if cuantas == 1 else 's'}"


class RepositorioProveedores:
    def listar(self) -> List[Proveedor]:
        with transaccion() as bd:
            filas = bd.execute("SELECT * FROM proveedores "
                               "ORDER BY estatus DESC, nombre_prove").fetchall()
            contactos = bd.execute("SELECT * FROM proveedores_contactos "
                                   "ORDER BY id_contacto").fetchall()
            marcas = bd.execute(
                """SELECT m.id_marca, m.id_proveedor, m.nombre_marca,
                          (SELECT COUNT(*) FROM productos p
                           WHERE p.id_marca = m.id_marca AND p.estatus = 1) AS productos
                   FROM marcas m ORDER BY m.nombre_marca""").fetchall()
        proveedores = {}
        for f in filas:
            proveedores[f["id_proveedor"]] = Proveedor(
                f["id_proveedor"], f["nombre_prove"], f["fecha_ingreso"], bool(f["estatus"]))
        for c in contactos:
            p = proveedores.get(c["id_proveedor"])
            if not p:
                continue
            if c["tipo_contacto"] in TIPOS_TELEFONO and not p.telefono:
                p.telefono = validacion.mostrar_telefono(c["contacto"])
            elif c["tipo_contacto"] == TIPO_CORREO and not p.correo:
                p.correo = c["contacto"]
        for m in marcas:
            p = proveedores.get(m["id_proveedor"])
            if p:
                p.agregar_marca(Marca(m["id_marca"], m["nombre_marca"], m["productos"]))
        return list(proveedores.values())

    def obtener(self, id_proveedor: int) -> Proveedor:
        for p in self.listar():
            if p.id == id_proveedor:
                return p
        raise ValueError("Ese proveedor ya no existe.")

    def guardar(self, id_proveedor: int, nombre: str, telefono: str, correo: str,
                marca_inicial: str = "") -> int:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("Escribe el nombre del emprendedor.")
        telefono = validacion.telefono(telefono)
        correo = validacion.correo(correo)

        with transaccion() as bd:
            actual = None
            if id_proveedor:
                actual = bd.execute("SELECT * FROM proveedores WHERE id_proveedor = ?",
                                    (id_proveedor,)).fetchone()
                if actual is None:
                    raise ValueError("Ese proveedor ya no existe.")

            if actual is None:
                id_proveedor = bd.execute(
                    "INSERT INTO proveedores (nombre_prove, fecha_ingreso) VALUES (?, ?)",
                    (nombre, ahora()[:10])).lastrowid
            else:
                bd.execute("UPDATE proveedores SET nombre_prove = ? WHERE id_proveedor = ?",
                           (nombre, id_proveedor))

            tipos = TIPOS_TELEFONO + (TIPO_CORREO,)
            bd.execute(f"DELETE FROM proveedores_contactos WHERE id_proveedor = ? "
                       f"AND tipo_contacto IN ({','.join('?' * len(tipos))})",
                       (id_proveedor, *tipos))
            if telefono:
                bd.execute("INSERT INTO proveedores_contactos (id_proveedor, tipo_contacto, "
                           "contacto) VALUES (?, 'Teléfono', ?)", (id_proveedor, telefono))
            if correo:
                bd.execute("INSERT INTO proveedores_contactos (id_proveedor, tipo_contacto, "
                           "contacto) VALUES (?, 'Correo', ?)", (id_proveedor, correo))

            if marca_inicial.strip():
                self._insertar_marca(bd, id_proveedor, marca_inicial)
        return id_proveedor

    def agregar_marca(self, id_proveedor: int, nombre: str) -> None:
        with transaccion() as bd:
            self._insertar_marca(bd, id_proveedor, nombre)

    @staticmethod
    def _insertar_marca(bd, id_proveedor: int, nombre: str) -> None:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("Escribe el nombre de la marca.")
        repetida = bd.execute(
            "SELECT 1 FROM marcas WHERE id_proveedor = ? AND nombre_marca = ? COLLATE NOCASE",
            (id_proveedor, nombre)).fetchone()
        if repetida:
            raise ValueError(f"Este emprendedor ya tiene la marca «{nombre}».")
        bd.execute("INSERT INTO marcas (id_proveedor, nombre_marca) VALUES (?, ?)",
                   (id_proveedor, nombre))

    def cambiar_activo(self, id_proveedor: int, activo: bool) -> None:
        with transaccion() as bd:
            bd.execute("UPDATE proveedores SET estatus = ? WHERE id_proveedor = ?",
                       (1 if activo else 0, id_proveedor))
