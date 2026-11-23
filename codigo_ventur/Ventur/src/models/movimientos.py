"""Modelo: movimientos de inventario (tabla movimientos_inventario).

cantidad lleva signo: positivo = entra mercancía, negativo = sale.
"""
from dataclasses import dataclass
from typing import List, Optional

from .base_datos import ahora, transaccion

ENTRADA = "entrada"
SALIDA = "salida"
AJUSTE = "ajuste"
VENTA = "venta"

NOMBRES_TIPO = {
    ENTRADA: "Entrada",
    SALIDA: "Salida",
    AJUSTE: "Ajuste",
    VENTA: "Venta",
}


@dataclass
class Movimiento:
    id: int
    fecha_hora: str
    tipo: str
    cantidad: int
    producto: str
    empleado: str
    observaciones: str


class RepositorioMovimientos:
    def listar(self, tipo: Optional[str] = None, texto: str = "",
               limite: int = 300) -> List[Movimiento]:
        """Los más recientes primero."""
        condiciones, valores = [], []
        if tipo:
            condiciones.append("m.tipo = ?")
            valores.append(tipo)
        texto = texto.strip()
        if texto:
            condiciones.append("(p.nombre_produ LIKE ? OR p.codigo_barras LIKE ? OR "
                               "m.observaciones LIKE ? OR e.nombre_empleado LIKE ?)")
            valores += [f"%{texto}%"] * 4
        donde = ("WHERE " + " AND ".join(condiciones)) if condiciones else ""
        sql = f"""
            SELECT m.id_movimiento, m.fecha_hora, m.tipo, m.cantidad, m.observaciones,
                   p.nombre_produ, e.nombre_empleado
            FROM movimientos_inventario m
            JOIN productos p ON p.id_producto = m.id_producto
            JOIN empleados e ON e.id_empleado = m.id_empleado
            {donde}
            ORDER BY m.fecha_hora DESC, m.id_movimiento DESC
            LIMIT ?"""
        with transaccion() as bd:
            filas = bd.execute(sql, valores + [limite]).fetchall()
        return [Movimiento(f["id_movimiento"], f["fecha_hora"], f["tipo"], f["cantidad"],
                           f["nombre_produ"], f["nombre_empleado"], f["observaciones"])
                for f in filas]

    def registrar(self, id_producto: int, id_empleado: int, tipo: str, cantidad: int,
                  observaciones: str = "") -> None:
        """Registra una entrada (llegó mercancía) o salida (merma, devolución al proveedor…)
        y actualiza la existencia. Lanza ValueError con un mensaje legible."""
        if tipo not in (ENTRADA, SALIDA):
            raise ValueError("Elige si es entrada o salida.")
        if cantidad <= 0:
            raise ValueError("La cantidad debe ser mayor que cero.")
        if tipo == SALIDA and not observaciones.strip():
            raise ValueError("Escribe el motivo de la salida (merma, devolución, etc.).")
        cambio = cantidad if tipo == ENTRADA else -cantidad

        with transaccion() as bd:
            producto = bd.execute(
                "SELECT nombre_produ, stock_produ FROM productos "
                "WHERE id_producto = ? AND estatus = 1", (id_producto,)).fetchone()
            if producto is None:
                raise ValueError("Elige un producto.")
            if producto["stock_produ"] + cambio < 0:
                raise ValueError(f"Solo hay {producto['stock_produ']} piezas de "
                                 f"{producto['nombre_produ']}; no puedes sacar {cantidad}.")
            bd.execute("UPDATE productos SET stock_produ = stock_produ + ? WHERE id_producto = ?",
                       (cambio, id_producto))
            bd.execute(
                """INSERT INTO movimientos_inventario
                       (id_producto, id_empleado, tipo, cantidad, fecha_hora, observaciones)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (id_producto, id_empleado, tipo, cambio, ahora(), observaciones.strip()))
