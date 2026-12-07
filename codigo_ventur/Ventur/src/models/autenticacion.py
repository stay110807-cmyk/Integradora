import hashlib
import hmac
import os
import sqlite3
from typing import List, Optional, Tuple

from . import validacion
from .base_datos import transaccion
from .persona import Persona
from .usuario import Rol, Usuario

CUENTAS_INICIALES = [
    {"nombre": "Sofía Núñez Montúfar", "usuario": "Sofianumont",
     "direccion": "Fray Diego de la Cadena 430, Barrio de Analco",
     "hash": "c43d2c5c08a7a8ad564e349a2edd2a98e857812fd8a1a5887f4febb91c4ae93e",
     "sal": "abdd357d6ec8b97f27269d6d8e3fa764"},
    {"nombre": "Nadia Itzae Rivera Rodríguez", "usuario": "Nadia",
     "direccion": "Vicente Guerrero 100, Col. Chapultepec",
     "hash": "c08d4aa505bf37f8e47e491a6b2d61551eae0cccd075ac651db4a7e45903a932",
     "sal": "23a6486b22190e5708b7c965c4ef00dd"},
]

_ITERACIONES = 100_000
LARGO_MINIMO_CONTRASENA = 6


class Empleado(Persona):
    """Clase hija de Persona (HERENCIA): agrega usuario, rol y dirección."""

    def __init__(self, id_empleado: int, nombre: str, usuario: str, rol: Rol,
                 telefono: str = "", correo: str = "", direccion: str = "", activo: bool = True):
        super().__init__(id_empleado, nombre, telefono, correo, activo)
        self.__usuario = usuario
        self.__rol = rol
        self.direccion = direccion

    @property
    def usuario(self) -> str:
        return self.__usuario

    @property
    def rol(self) -> Rol:
        return self.__rol

    @property
    def direccion(self) -> str:
        return self.__direccion

    @direccion.setter
    def direccion(self, valor: str) -> None:
        self.__direccion = (valor or "").strip()

    def tipo(self) -> str:
        """POLIMORFISMO: sobrescribe Persona.tipo()."""
        return self.rol.value

    def descripcion(self) -> str:
        """POLIMORFISMO: sobrescribe Persona.descripcion()."""
        return f"{self.tipo()} · usuario {self.usuario}"


def _derivar(contrasena: str, sal: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, _ITERACIONES)


def crear_hash(contrasena: str) -> Tuple[str, str]:
    sal = os.urandom(16)
    return _derivar(contrasena, sal).hex(), sal.hex()


def contrasena_coincide(contrasena: str, hash_hex: str, sal_hex: str) -> bool:
    calculado = _derivar(contrasena, bytes.fromhex(sal_hex))
    return hmac.compare_digest(calculado, bytes.fromhex(hash_hex))


def validar_usuario(usuario: str) -> str:
    usuario = usuario.strip()
    if not usuario or " " in usuario:
        raise ValueError("Escribe un usuario sin espacios (ej. luis).")
    return usuario


def validar_contrasena(contrasena: str) -> None:
    if len(contrasena) < LARGO_MINIMO_CONTRASENA:
        raise ValueError(f"La contraseña debe tener al menos "
                         f"{LARGO_MINIMO_CONTRASENA} caracteres.")


def usuario_ocupado(bd, usuario: str, id_empleado: int = 0) -> bool:
    return bd.execute(
        "SELECT 1 FROM empleados WHERE usuario = ? COLLATE NOCASE AND id_empleado != ?",
        (usuario, id_empleado)).fetchone() is not None


def _a_usuario(fila) -> Usuario:
    rol = Rol.ADMIN if fila["rol"] == Rol.ADMIN.value else Rol.EMPLEADO
    return Usuario(fila["usuario"], fila["nombre_empleado"], rol,
                   id_empleado=fila["id_empleado"])


class RepositorioUsuarios:
    def __init__(self):
        with transaccion() as bd:
            hay_admin = bd.execute(
                "SELECT 1 FROM empleados WHERE rol = ? AND activo = 1", (Rol.ADMIN.value,)
            ).fetchone()
            if hay_admin:
                return
            for c in CUENTAS_INICIALES:
                if usuario_ocupado(bd, c["usuario"]):
                    continue
                bd.execute(
                    """INSERT INTO empleados (nombre_empleado, rol, telefono, correo, direccion,
                                              usuario, contrasena_hash, sal)
                       VALUES (?, ?, '', '', ?, ?, ?, ?)""",
                    (c["nombre"], Rol.ADMIN.value, c["direccion"], c["usuario"], c["hash"],
                     c["sal"]))

    def registrar(self, usuario: str, contrasena: str, nombre: str, rol: Rol,
                  telefono: str = "", correo: str = "", direccion: str = "") -> int:
        hash_hex, sal_hex = crear_hash(contrasena)
        with transaccion() as bd:
            cursor = bd.execute(
                """INSERT INTO empleados (nombre_empleado, rol, telefono, correo, direccion,
                                          usuario, contrasena_hash, sal)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (nombre, rol.value, telefono, correo, direccion, usuario.strip(),
                 hash_hex, sal_hex),
            )
            return cursor.lastrowid

    def autenticar(self, nombre_usuario: str, contrasena: str) -> Optional[Usuario]:
        nombre_usuario = nombre_usuario.strip()
        with transaccion() as bd:
            empleado = bd.execute(
                "SELECT * FROM empleados WHERE usuario = ? AND activo = 1",
                (nombre_usuario,)).fetchone()
        if empleado:
            if contrasena_coincide(contrasena, empleado["contrasena_hash"], empleado["sal"]):
                return _a_usuario(empleado)
            return None
        _derivar(contrasena, b"\0" * 16)
        return None

    def listar(self) -> List[Empleado]:
        with transaccion() as bd:
            filas = bd.execute("SELECT * FROM empleados "
                               "ORDER BY activo DESC, nombre_empleado").fetchall()
        return [Empleado(f["id_empleado"], f["nombre_empleado"], f["usuario"],
                         Rol.ADMIN if f["rol"] == Rol.ADMIN.value else Rol.EMPLEADO,
                         validacion.mostrar_telefono(f["telefono"] or ""), f["correo"] or "",
                         f["direccion"] or "", bool(f["activo"]))
                for f in filas]

    def guardar(self, id_empleado: int, nombre: str, usuario: str, rol: Rol,
                telefono: str, correo: str, direccion: str, contrasena: str = "") -> None:
        nombre = nombre.strip()
        if not nombre:
            raise ValueError("Escribe el nombre del empleado.")
        usuario = validar_usuario(usuario)
        if id_empleado == 0 or contrasena:
            validar_contrasena(contrasena)
        telefono = validacion.telefono(telefono)
        correo = validacion.correo(correo)
        try:
            with transaccion() as bd:
                if usuario_ocupado(bd, usuario, id_empleado=id_empleado):
                    raise sqlite3.IntegrityError
                if id_empleado == 0:
                    hash_hex, sal_hex = crear_hash(contrasena)
                    bd.execute(
                        """INSERT INTO empleados (nombre_empleado, rol, telefono, correo,
                               direccion, usuario, contrasena_hash, sal)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (nombre, rol.value, telefono, correo, direccion.strip(),
                         usuario, hash_hex, sal_hex))
                    return
                bd.execute(
                    """UPDATE empleados SET nombre_empleado = ?, rol = ?, telefono = ?,
                           correo = ?, direccion = ?, usuario = ?
                       WHERE id_empleado = ?""",
                    (nombre, rol.value, telefono, correo, direccion.strip(),
                     usuario, id_empleado))
                if contrasena:
                    hash_hex, sal_hex = crear_hash(contrasena)
                    bd.execute("UPDATE empleados SET contrasena_hash = ?, sal = ? "
                               "WHERE id_empleado = ?", (hash_hex, sal_hex, id_empleado))
                self._exigir_un_admin(bd)
        except sqlite3.IntegrityError:
            raise ValueError(f"Ya hay alguien con el usuario «{usuario}». Prueba con otro.") from None

    def cambiar_activo(self, id_empleado: int, activo: bool, id_quien: int) -> None:
        if not activo and id_empleado == id_quien:
            raise ValueError("No puedes dar de baja tu propia cuenta.")
        with transaccion() as bd:
            bd.execute("UPDATE empleados SET activo = ? WHERE id_empleado = ?",
                       (1 if activo else 0, id_empleado))
            self._exigir_un_admin(bd)

    @staticmethod
    def _exigir_un_admin(bd) -> None:
        if not bd.execute("SELECT 1 FROM empleados WHERE rol = ? AND activo = 1",
                          (Rol.ADMIN.value,)).fetchone():
            raise ValueError("Necesitas dejar al menos un administrador para poder manejar la app.")
