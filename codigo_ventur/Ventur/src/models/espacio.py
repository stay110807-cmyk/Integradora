from dataclasses import dataclass
from typing import List

from .base_datos import transaccion


@dataclass
class Resumen:
    productos: int
    piezas: int
    vendido: float
    pendiente: float
    pagado: float


@dataclass
class VentaProveedor:
    fecha_hora: str
    producto: str
    marca: str
    cantidad: int
    vendido: float
    le_toca: float
    forma_pago: str
    pagado: bool


class RepositorioEspacio:
    def resumen(self, id_proveedor: int) -> Resumen:
        with transaccion() as bd:
            inventario = bd.execute(
                """SELECT COUNT(*) AS productos, COALESCE(SUM(p.stock_produ), 0) AS piezas
                   FROM productos p JOIN marcas m ON m.id_marca = p.id_marca
                   WHERE m.id_proveedor = ? AND p.estatus = 1""", (id_proveedor,)).fetchone()
            ventas = bd.execute(
                """SELECT COALESCE(SUM(d.cantidad * d.precio_unitario), 0) AS vendido,
                          COALESCE(SUM(CASE WHEN d.id_pago IS NULL
                                       THEN d.monto_proveedor END), 0) AS pendiente
                   FROM detalle_venta d
                   JOIN productos p ON p.id_producto = d.id_producto
                   JOIN marcas m    ON m.id_marca = p.id_marca
                   WHERE m.id_proveedor = ?""", (id_proveedor,)).fetchone()
            pagado = bd.execute(
                "SELECT COALESCE(SUM(monto_total), 0) FROM pagos_proveedores "
                "WHERE id_proveedor = ?", (id_proveedor,)).fetchone()[0]
        return Resumen(inventario["productos"], inventario["piezas"],
                       round(ventas["vendido"], 2), round(ventas["pendiente"], 2),
                       round(pagado, 2))

    def ventas(self, id_proveedor: int, limite: int = 300) -> List[VentaProveedor]:
        with transaccion() as bd:
            filas = bd.execute(
                """SELECT v.fecha_hora, v.forma_pago, p.nombre_produ, m.nombre_marca,
                          d.cantidad, d.cantidad * d.precio_unitario AS vendido,
                          d.monto_proveedor, d.id_pago
                   FROM detalle_venta d
                   JOIN ventas v    ON v.id_venta = d.id_venta
                   JOIN productos p ON p.id_producto = d.id_producto
                   JOIN marcas m    ON m.id_marca = p.id_marca
                   WHERE m.id_proveedor = ?
                   ORDER BY v.fecha_hora DESC, d.id_detalle DESC
                   LIMIT ?""", (id_proveedor, limite)).fetchall()
        return [VentaProveedor(f["fecha_hora"], f["nombre_produ"], f["nombre_marca"],
                               f["cantidad"], f["vendido"], f["monto_proveedor"],
                               f["forma_pago"], f["id_pago"] is not None)
                for f in filas]
