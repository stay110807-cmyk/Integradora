"""Modelo: corte a proveedores (tabla pagos_proveedores).

Cada producto vendido deja en detalle_venta lo que le toca al emprendedor
(monto_proveedor, ya con el 4% descontado si se pagó con tarjeta). Mientras no se
le pague, id_pago queda vacío. Al registrar un corte se crea un renglón en
pagos_proveedores y todas esas ventas quedan ligadas a él (id_pago), para que no se
paguen dos veces.
"""
from dataclasses import dataclass
from typing import List

from .base_datos import ahora, transaccion

_PENDIENTES = """
    FROM detalle_venta d
    JOIN ventas v       ON v.id_venta = d.id_venta
    JOIN productos p    ON p.id_producto = d.id_producto
    JOIN marcas m       ON m.id_marca = p.id_marca
    JOIN proveedores pr ON pr.id_proveedor = m.id_proveedor
    WHERE d.id_pago IS NULL
"""


@dataclass
class Pendiente:
    """Lo que se le debe a un proveedor desde su último corte."""
    id_proveedor: int
    proveedor: str
    piezas: int
    vendido: float          # lo que pagaron los clientes
    a_pagar: float          # lo que le toca al proveedor
    desde: str              # primera venta pendiente
    hasta: str              # última venta pendiente

    @property
    def comision_tarjeta(self) -> float:
        return round(self.vendido - self.a_pagar, 2)


@dataclass
class LineaPendiente:
    fecha_hora: str
    id_venta: int
    producto: str
    cantidad: int
    vendido: float
    a_pagar: float
    forma_pago: str


@dataclass
class Corte:
    id: int
    proveedor: str
    fecha_pago: str
    periodo_inicio: str
    periodo_fin: str
    monto: float
    piezas: int
    registro: str           # quién lo registró


class RepositorioCortes:
    def pendientes(self) -> List[Pendiente]:
        with transaccion() as bd:
            filas = bd.execute(f"""
                SELECT pr.id_proveedor, pr.nombre_prove,
                       SUM(d.cantidad) AS piezas,
                       SUM(d.cantidad * d.precio_unitario) AS vendido,
                       SUM(d.monto_proveedor) AS a_pagar,
                       MIN(v.fecha_hora) AS desde, MAX(v.fecha_hora) AS hasta
                {_PENDIENTES}
                GROUP BY pr.id_proveedor
                ORDER BY pr.nombre_prove""").fetchall()
        return [Pendiente(f["id_proveedor"], f["nombre_prove"], f["piezas"],
                          round(f["vendido"], 2), round(f["a_pagar"], 2), f["desde"], f["hasta"])
                for f in filas]

    def detalle_pendiente(self, id_proveedor: int) -> List[LineaPendiente]:
        with transaccion() as bd:
            filas = bd.execute(f"""
                SELECT v.fecha_hora, v.id_venta, v.forma_pago, p.nombre_produ, d.cantidad,
                       d.cantidad * d.precio_unitario AS vendido, d.monto_proveedor
                {_PENDIENTES} AND pr.id_proveedor = ?
                ORDER BY v.fecha_hora, d.id_detalle""", (id_proveedor,)).fetchall()
        return [LineaPendiente(f["fecha_hora"], f["id_venta"], f["nombre_produ"], f["cantidad"],
                               f["vendido"], f["monto_proveedor"], f["forma_pago"])
                for f in filas]

    def registrar(self, id_proveedor: int, id_empleado: int) -> Corte:
        """Registra el pago de todo lo pendiente del proveedor. Lanza ValueError si no
        tiene nada pendiente."""
        with transaccion() as bd:
            filas = bd.execute(f"""
                SELECT d.id_detalle, d.cantidad, d.monto_proveedor, v.fecha_hora
                {_PENDIENTES} AND pr.id_proveedor = ?""", (id_proveedor,)).fetchall()
            if not filas:
                raise ValueError("Este proveedor no tiene ventas pendientes de pago.")
            monto = round(sum(f["monto_proveedor"] for f in filas), 2)
            fechas = sorted(f["fecha_hora"] for f in filas)
            id_pago = bd.execute(
                """INSERT INTO pagos_proveedores (id_proveedor, id_empleado, fecha_pago,
                                                  periodo_inicio, periodo_fin, monto_total)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (id_proveedor, id_empleado, ahora(), fechas[0], fechas[-1], monto)).lastrowid
            # Solo las ventas que se sumaron arriba (aunque entre otra venta mientras tanto).
            bd.executemany("UPDATE detalle_venta SET id_pago = ? WHERE id_detalle = ?",
                           [(id_pago, f["id_detalle"]) for f in filas])
        return self.historial(id_pago=id_pago)[0]

    def historial(self, limite: int = 200, id_pago: int = 0) -> List[Corte]:
        """Cortes ya registrados, los más recientes primero."""
        donde, valores = ("WHERE pp.id_pago = ?", [id_pago]) if id_pago else ("", [])
        with transaccion() as bd:
            filas = bd.execute(f"""
                SELECT pp.id_pago, pr.nombre_prove, pp.fecha_pago, pp.periodo_inicio,
                       pp.periodo_fin, pp.monto_total, e.nombre_empleado,
                       (SELECT COALESCE(SUM(cantidad), 0) FROM detalle_venta
                        WHERE id_pago = pp.id_pago) AS piezas
                FROM pagos_proveedores pp
                JOIN proveedores pr ON pr.id_proveedor = pp.id_proveedor
                JOIN empleados e    ON e.id_empleado = pp.id_empleado
                {donde}
                ORDER BY pp.fecha_pago DESC, pp.id_pago DESC
                LIMIT ?""", valores + [limite]).fetchall()
        return [Corte(f["id_pago"], f["nombre_prove"], f["fecha_pago"], f["periodo_inicio"],
                      f["periodo_fin"], f["monto_total"], f["piezas"], f["nombre_empleado"])
                for f in filas]
