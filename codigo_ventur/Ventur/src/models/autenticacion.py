"""Modelo: cuentas y verificación de contraseñas (funciona sin internet).

Las cuentas viven en la tabla empleados. Las contraseñas no se guardan en texto
plano: se guarda un hash PBKDF2 con una sal propia por cuenta.

IMPORTANTE: la primera vez que se abre la app se crea la cuenta del administrador de
abajo. Es de DESARROLLO: antes de entregar, cambia la contraseña.
"""
import hashlib
import hmac
import os
import sqlite3
from dataclasses import dataclass
from typing import List, Optional

from .base_datos import transaccion
from .usuario import Rol, Usuario

# --- Cuenta inicial del administrador (solo si no existe ningún administrador) ---
USUARIO_ADMIN = "admin"
CONTRASENA_ADMIN = "admin123"
NOMBRE_ADMIN = "Rosa"

_ITERACIONES = 100_000
LARGO_MINIMO_CONTRASENA = 6


@dataclass
class Empleado:
    id: int
    nombre: str
    usuario: str
    rol: Rol
    telefono: str
    correo: str
    direccion: str
    activo: bool


def _derivar(contrasena: str, sal: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, _ITERACIONES)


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
        if not hay_admin:
            self.registrar(USUARIO_ADMIN, CONTRASENA_ADMIN, NOMBRE_ADMIN, Rol.ADMIN)

    def registrar(self, usuario: str, contrasena: str, nombre: str, rol: Rol,
                  telefono: str = "", correo: str = "", direccion: str = "") -> int:
        """Da de alta un empleado con su cuenta. Devuelve su id_empleado."""
        sal = os.urandom(16)
        with transaccion() as bd:
            cursor = bd.execute(
                """INSERT INTO empleados (nombre_empleado, rol, telefono, correo, direccion,
                                          usuario, contrasena_hash, sal)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (nombre, rol.value, telefono, correo, direccion, usuario.strip(),
                 _derivar(contrasena, sal).hex(), sal.hex()),
            )
            return cursor.lastrowid

    def autenticar(self, nombre_usuario: str, contrasena: str) -> Optional[Usuario]:
        """Devuelve el Usuario si las credenciales son correctas; si no, None."""
        with transaccion() as bd:
            fila = bd.execute(
                "SELECT * FROM empleados WHERE usuario = ? AND activo = 1",
                (nombre_usuario.strip(),),
            ).fetchone()
        if fila is None:
            _derivar(contrasena, b"\0" * 16)  # tarda lo mismo exista o no el usuario
            return None
        esperado = bytes.fromhex(fila["contrasena_hash"])
        calculado = _derivar(contrasena, bytes.fromhex(fila["sal"]))
        return _a_usuario(fila) if hmac.compare_digest(calculado, esperado) else None

    # ---------------- Módulo Empleados ----------------
    def listar(self) -> List[Empleado]:
        """Activos primero, luego por nombre."""
        with transaccion() as bd:
            filas = bd.execute("SELECT * FROM empleados "
                               "ORDER BY activo DESC, nombre_empleado").fetchall()
        return [Empleado(f["id_empleado"], f["nombre_empleado"], f["usuario"],
                         Rol.ADMIN if f["rol"] == Rol.ADMIN.value else Rol.EMPLEADO,
                         f["telefono"] or "", f["correo"] or "", f["direccion"] or "",
                         bool(f["activo"]))
                for f in filas]

    def guardar(self, id_empleado: int, nombre: str, usuario: str, rol: Rol,
                telefono: str, correo: str, direccion: str, contrasena: str = "") -> None:
        """id_empleado = 0 para alta. En edición, contraseña vacía = no cambiarla.
        Lanza ValueError con un mensaje legible."""
        nombre, usuario = nombre.strip(), usuario.strip()
        if not nombre:
            raise ValueError("Escribe el nombre del empleado.")
        if not usuario or " " in usuario:
            raise ValueError("Escribe un usuario sin espacios (ej. luis).")
        if id_empleado == 0 or contrasena:
            if len(contrasena) < LARGO_MINIMO_CONTRASENA:
                raise ValueError(f"La contraseña debe tener al menos "
                                 f"{LARGO_MINIMO_CONTRASENA} caracteres.")
        try:
            with transaccion() as bd:
                if id_empleado == 0:
                    sal = os.urandom(16)
                    bd.execute(
                        """INSERT INTO empleados (nombre_empleado, rol, telefono, correo,
                               direccion, usuario, contrasena_hash, sal)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (nombre, rol.value, telefono.strip(), correo.strip(), direccion.strip(),
                         usuario, _derivar(contrasena, sal).hex(), sal.hex()))
                    return
                bd.execute(
                    """UPDATE empleados SET nombre_empleado = ?, rol = ?, telefono = ?,
                           correo = ?, direccion = ?, usuario = ?
                       WHERE id_empleado = ?""",
                    (nombre, rol.value, telefono.strip(), correo.strip(), direccion.strip(),
                     usuario, id_empleado))
                if contrasena:
                    sal = os.urandom(16)
                    bd.execute("UPDATE empleados SET contrasena_hash = ?, sal = ? "
                               "WHERE id_empleado = ?",
                               (_derivar(contrasena, sal).hex(), sal.hex(), id_empleado))
                self._exigir_un_admin(bd)
        except sqlite3.IntegrityError:
            raise ValueError(f"El usuario «{usuario}» ya está ocupado.") from None

    def cambiar_activo(self, id_empleado: int, activo: bool, id_quien: int) -> None:
        """Da de baja o reactiva. Las bajas no se borran para conservar sus ventas."""
        if not activo and id_empleado == id_quien:
            raise ValueError("No puedes dar de baja tu propia cuenta.")
        with transaccion() as bd:
            bd.execute("UPDATE empleados SET activo = ? WHERE id_empleado = ?",
                       (1 if activo else 0, id_empleado))
            self._exigir_un_admin(bd)

    @staticmethod
    def _exigir_un_admin(bd) -> None:
        """Si el cambio deja la app sin administrador activo, se deshace todo (ValueError)."""
        if not bd.execute("SELECT 1 FROM empleados WHERE rol = ? AND activo = 1",
                          (Rol.ADMIN.value,)).fetchone():
            raise ValueError("Debe quedar al menos un administrador activo.")
