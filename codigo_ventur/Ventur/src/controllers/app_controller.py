import flet as ft

from models import base_datos
from models.autenticacion import RepositorioUsuarios
from models.cortes import RepositorioCortes
from models.espacio import RepositorioEspacio
from models.proveedores import RepositorioProveedores
from models.movimientos import RepositorioMovimientos
from models.respaldo import CARPETA_RESPALDOS, RepositorioRespaldos
from models.usuario import Rol
from models.marca import VENTUR
from models.modulos import RepositorioModulos
from models.productos import Producto, RepositorioProductos
from models.venta import COMO_PAGO, RepositorioVentas, Venta
from views.formulario_producto import FormularioProducto
from views.tema import dinero
from views.ventana import Ventana
from views.vista_alertas import VistaAlertas
from views.vista_caja import DialogoCobro, VistaCaja
from views.vista_cortes import VistaCortes, dialogo_detalle_pendiente
from views.vista_dashboard import VistaDashboard
from views.vista_empleados import VistaEmpleados, formulario_empleado
from views.vista_espacio import VistaEspacio
from views.vista_historial import VistaHistorial, dialogo_detalle
from views.vista_login import VistaLogin
from views.vista_modulo import VistaModulo
from views.vista_movimientos import VistaMovimientos, formulario_movimiento
from views.vista_productos import VistaProductos
from views.vista_proveedores import VistaProveedores, formulario_proveedor
from views.vista_reporte import VistaReporte
from views.vista_respaldo import VistaRespaldo


class AppController:
    def __init__(self, page):
        base_datos.inicializar()
        self.marca = VENTUR
        self.usuarios = RepositorioUsuarios()
        self.catalogo_modulos = RepositorioModulos()
        self.productos = RepositorioProductos()
        self.ventas = RepositorioVentas()
        self.movimientos = RepositorioMovimientos()
        self.respaldos = RepositorioRespaldos()
        self.cortes = RepositorioCortes()
        self.proveedores = RepositorioProveedores()
        self.espacio = RepositorioEspacio()
        self.venta = Venta()
        self.usuario = None

        self._vista_login = None
        self._vista_caja = None
        self._vista_productos = None

        self.ventana = Ventana(page, self.marca.nombre)
        self.ventana.al_regresar = self._regresar
        self.ventana.al_girar = self._redibujar
        self._pantalla = None
        self._atras = None
        self.mostrar_login()

    def _en_movil(self):
        return self.ventana.page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)

    def _regresar(self):
        if not self.usuario:
            return
        if self._atras:
            self._atras()
        else:
            self.mostrar_dashboard()

    def _redibujar(self):
        if self._pantalla:
            self._pantalla()

    def mostrar_login(self):
        self.usuario = None
        self._vista_login = VistaLogin(self.marca.eslogan, al_entrar=self.iniciar_sesion)
        self._pantalla = self.mostrar_login
        self.ventana.mostrar(self._vista_login)

    def iniciar_sesion(self, nombre_usuario, contrasena):
        if not nombre_usuario.strip() or not contrasena:
            self._vista_login.mostrar_error("Escribe tu usuario y tu contraseña.")
            return
        usuario = self.usuarios.autenticar(nombre_usuario, contrasena)
        if usuario is None:
            self._vista_login.mostrar_error("El usuario o la contraseña no coinciden. Intenta de nuevo.")
            return
        self.usuario = usuario
        self.mostrar_dashboard()

    def cerrar_sesion(self):
        self.venta.limpiar()
        self.usuario = None
        self.mostrar_login()

    def mostrar_dashboard(self):
        self._atras = None
        modulos = self.catalogo_modulos.para_rol(self.usuario.rol)
        insignias = {}
        alertas = self.productos.con_alerta()
        if alertas:
            insignias["alertas"] = f"{alertas} alerta{'' if alertas == 1 else 's'}"
        vista = VistaDashboard(self.usuario, modulos, insignias,
                               al_abrir_modulo=self.abrir_modulo,
                               al_cerrar_sesion=self.cerrar_sesion)
        self._pantalla = self.mostrar_dashboard
        self.ventana.mostrar(vista)

    def abrir_modulo(self, modulo):
        if modulo.solo_admin and not self.usuario.es_admin:
            return
        self._atras = None
        if modulo.id == "productos":
            vista = VistaProductos(modulo, self.mostrar_dashboard,
                                   al_buscar=self.productos.buscar,
                                   al_marcas=self.productos.marcas,
                                   al_nuevo=self.productos_nuevo,
                                   al_editar=self.productos_editar,
                                   al_cambiar_activo=self.productos_cambiar_activo)
            self._vista_productos = vista
        elif modulo.id == "caja":
            vista = VistaCaja(modulo, self.mostrar_dashboard,
                              al_agregar=self.caja_agregar,
                              al_cambiar_cantidad=self.caja_cambiar_cantidad,
                              al_quitar=self.caja_quitar,
                              al_vaciar=self.caja_vaciar,
                              al_cobrar=self.caja_cobrar,
                              venta=self.venta,
                              al_buscar=self.productos.buscar,
                              al_elegir=self.caja_agregar_producto)
            self._vista_caja = vista
        elif modulo.id == "alertas":
            vista = VistaAlertas(modulo, self.mostrar_dashboard,
                                 al_listar=self.productos.en_alerta,
                                 al_editar=self.productos_editar)
        elif modulo.id == "movimientos":
            vista = VistaMovimientos(modulo, self.mostrar_dashboard,
                                     al_listar=lambda tipo, texto: self.movimientos.listar(tipo, texto),
                                     al_registrar=self.movimientos_nuevo)
        elif modulo.id == "empleados":
            vista = VistaEmpleados(modulo, self.mostrar_dashboard,
                                   al_listar=self.usuarios.listar,
                                   al_nuevo=lambda: self.empleados_formulario(None),
                                   al_editar=self.empleados_formulario,
                                   al_cambiar_activo=self.empleados_cambiar_activo)
        elif modulo.id == "historial":
            vista = VistaHistorial(modulo, self.mostrar_dashboard,
                                   al_listar=lambda desde: self.ventas.listar(desde),
                                   al_ver=lambda v: dialogo_detalle(self.ventana, v,
                                                                    self.ventas.detalle(v.id)))
        elif modulo.id == "cortes":
            vista = VistaCortes(modulo, self.mostrar_dashboard,
                                al_pendientes=self.cortes.pendientes,
                                al_historial=self.cortes.historial,
                                al_ver=lambda p: dialogo_detalle_pendiente(
                                    self.ventana, p, self.cortes.detalle_pendiente(p.id_proveedor)),
                                al_registrar=self.cortes_registrar)
        elif modulo.id == "respaldo":
            vista = VistaRespaldo(modulo, self.mostrar_dashboard,
                                  al_listar=self.respaldos.listar,
                                  al_crear=self.respaldo_crear,
                                  al_restaurar=self.respaldo_restaurar,
                                  carpeta=None if self._en_movil() else str(CARPETA_RESPALDOS),
                                  al_exportar=self.respaldo_exportar,
                                  al_importar=self.respaldo_importar)
        elif modulo.id == "proveedores":
            vista = VistaProveedores(modulo, self.mostrar_dashboard,
                                     al_listar=self.proveedores.listar,
                                     al_nuevo=lambda: self.proveedores_formulario(None),
                                     al_editar=self.proveedores_formulario,
                                     al_ver=lambda p: self.proveedores_espacio(p.id))
        elif modulo.id == "reporte":
            vista = VistaReporte(modulo, self.mostrar_dashboard,
                                 al_listar=lambda id_prov: self.productos.reporte(id_prov),
                                 al_proveedores=self.productos.proveedores)
        else:
            vista = VistaModulo(modulo, al_volver=self.mostrar_dashboard)
        self._pantalla = lambda: self.abrir_modulo(modulo)
        self.ventana.mostrar_modulo(vista)

    def productos_nuevo(self):
        FormularioProducto(self.ventana, "Nuevo producto", {}, self.productos.marcas(),
                           al_guardar=lambda d: self._guardar_producto(d, 0, nuevo=True))

    def productos_editar(self, producto):
        datos = {"codigo": producto.codigo, "nombre": producto.nombre,
                 "descripcion": producto.descripcion, "id_marca": str(producto.id_marca),
                 "precio": f"{producto.precio:.2f}", "existencia": str(producto.existencia)}
        FormularioProducto(self.ventana, "Editar producto", datos, self.productos.marcas(),
                           al_guardar=lambda d: self._guardar_producto(d, producto.id,
                                                                       nuevo=False))

    def _guardar_producto(self, datos, id_producto, nuevo):
        try:
            precio = float(datos["precio"].replace("$", "").replace(",", "").strip())
        except ValueError:
            return "El precio debe ser un número, por ejemplo 320.50."
        try:
            existencia = int(datos["existencia"].strip())
        except ValueError:
            return "La existencia debe ser un número entero, por ejemplo 12."
        producto = Producto(
            id=id_producto,
            codigo=datos["codigo"].strip(),
            nombre=datos["nombre"].strip(),
            descripcion=datos["descripcion"].strip(),
            id_marca=int(datos["id_marca"]) if datos["id_marca"] else 0,
            precio=precio,
            existencia=existencia,
        )
        try:
            self.productos.guardar(producto, nuevo, self.usuario.id_empleado)
        except ValueError as error:
            return str(error)
        self._refrescar_vista()
        return None

    def caja_agregar(self, texto):
        producto, error = self._resolver_producto(texto)
        if error:
            return self._caja_error(error)
        return self.caja_agregar_producto(producto)

    def caja_agregar_producto(self, producto):
        linea = self.venta.linea(producto.id)
        if linea:
            producto = linea.producto
        if not self.venta.agregar(producto):
            if producto.existencia <= 0:
                return self._caja_error(f"Ya no quedan piezas de {producto.nombre}.")
            return self._caja_error(f"Ya agregaste todas las piezas que hay de {producto.nombre}.")

        self._vista_caja.actualizar(self.venta)
        return True

    def _resolver_producto(self, texto):
        texto = texto.strip()
        if not texto:
            return None, "Escribe el código o el nombre del producto."
        producto = self.productos.obtener_por_codigo(texto)
        if producto:
            return producto, None
        coincidencias = self.productos.buscar(texto)
        exactas = [p for p in coincidencias if p.nombre.lower() == texto.lower()]
        if len(exactas) == 1:
            return exactas[0], None
        if len(coincidencias) == 1:
            return coincidencias[0], None
        if not coincidencias:
            return None, f"No encontramos «{texto}». Revisa cómo está escrito."
        return None, (f"Hay {len(coincidencias)} productos que coinciden. "
                      "Toca el que quieres en la lista.")

    def caja_cambiar_cantidad(self, id_producto, delta):
        if self.venta.cambiar_cantidad(id_producto, delta):
            self._vista_caja.actualizar(self.venta)
        elif delta > 0:
            linea = self.venta.linea(id_producto)
            nombre = linea.producto.nombre if linea else "el producto"
            self._caja_error(f"Ya agregaste todas las piezas que hay de {nombre}.")
        else:
            self._vista_caja.actualizar(self.venta)

    def caja_quitar(self, id_producto):
        self.venta.quitar(id_producto)
        self._vista_caja.actualizar(self.venta)

    def caja_vaciar(self):
        self.venta.limpiar()
        self._vista_caja.actualizar(self.venta)

    def caja_cobrar(self):
        if self.venta.vacia:
            self._caja_error("Agrega un producto para poder cobrar.")
            return
        DialogoCobro(self.ventana, self.venta.total, al_elegir=self._caja_registrar)

    def _caja_registrar(self, forma_pago):
        total = self.venta.total
        try:
            id_venta = self.ventas.registrar(self.venta, self.usuario.id_empleado, forma_pago)
        except ValueError as error:
            self._caja_error(str(error))
            return
        self.venta.limpiar()
        self._vista_caja.actualizar(self.venta)
        self.ventana.actualizar()
        self.ventana.avisar(self.marca.nombre,
                            f"¡Venta lista! Cobraste {dinero(total)} {COMO_PAGO[forma_pago]}.")

    def _caja_error(self, mensaje):
        self._vista_caja.actualizar(self.venta, error=mensaje)
        self.ventana.actualizar()
        return False

    def movimientos_nuevo(self):
        formulario_movimiento(self.ventana, self._guardar_movimiento)

    def _guardar_movimiento(self, datos):
        producto, error = self._resolver_producto(datos["producto"])
        if error:
            return error
        try:
            cantidad = int(datos["cantidad"].strip())
        except ValueError:
            return "La cantidad debe ser un número entero, por ejemplo 5."
        try:
            self.movimientos.registrar(producto.id, self.usuario.id_empleado, datos["tipo"],
                                       cantidad, datos["observaciones"])
        except ValueError as error:
            return str(error)
        self._refrescar_vista()
        return None

    def empleados_formulario(self, empleado):
        id_empleado = empleado.id if empleado else 0
        formulario_empleado(self.ventana, empleado,
                            lambda datos: self._guardar_empleado(id_empleado, datos))

    def _guardar_empleado(self, id_empleado, datos):
        rol = Rol.ADMIN if datos["rol"] == Rol.ADMIN.value else Rol.EMPLEADO
        if id_empleado == self.usuario.id_empleado and rol is not Rol.ADMIN:
            return "No puedes quitarle a tu propia cuenta el rol de administrador."
        try:
            self.usuarios.guardar(id_empleado, datos["nombre"], datos["usuario"], rol,
                                  datos["telefono"], datos["correo"], datos["direccion"],
                                  datos["contrasena"])
        except ValueError as error:
            return str(error)
        self._refrescar_vista()
        return None

    def empleados_cambiar_activo(self, empleado):
        def aplicar():
            try:
                self.usuarios.cambiar_activo(empleado.id, not empleado.activo,
                                             self.usuario.id_empleado)
            except ValueError as error:
                self.ventana.avisar("Algo salió mal", str(error))
                return
            self._refrescar_vista()

        if empleado.activo:
            self.ventana.confirmar(
                "Dar de baja", f"{empleado.nombre} ya no podrá entrar a Ventur. Sus ventas se quedan "
                "guardadas y puedes reactivarlo cuando quieras.",
                "Dar de baja", aplicar, peligro=True)
        else:
            aplicar()

    def cortes_registrar(self, pendiente):
        def aplicar():
            try:
                corte = self.cortes.registrar(pendiente.id_proveedor, self.usuario.id_empleado)
            except ValueError as error:
                self.ventana.avisar("Algo salió mal", str(error))
                return
            self._refrescar_vista()
            self.ventana.avisar(self.marca.nombre,
                                f"Listo, quedó registrado el pago de {dinero(corte.monto)} "
                                f"a {corte.proveedor}.")

        self.ventana.confirmar(
            "Registrar corte",
            f"¿Ya le pagaste {dinero(pendiente.a_pagar)} a {pendiente.proveedor}? "
            "Regístralo solo cuando ya le hayas dado el dinero.",
            "Registrar corte", aplicar)

    def respaldo_crear(self):
        try:
            respaldo = self.respaldos.crear()
        except Exception as error:
            self.ventana.vista_actual.aviso.mostrar(f"No pudimos guardar el respaldo. Intenta de nuevo. ({error})")
            return
        self._refrescar_vista()
        self.ventana.vista_actual.aviso.mostrar(
            "Listo, se guardó un respaldo de tu información.", "aviso")

    def respaldo_restaurar(self, respaldo):
        def aplicar():
            try:
                self.respaldos.restaurar(respaldo.ruta)
            except Exception as error:
                self.ventana.vista_actual.aviso.mostrar(f"No pudimos regresar la información. ({error})")
                return
            self.cerrar_sesion()
            self.ventana.avisar(self.marca.nombre,
                                f"Listo, todo regresó a como estaba el {respaldo.fecha_texto}. "
                                "Vuelve a entrar con tu usuario.")

        self.ventana.confirmar(
            "Restaurar respaldo",
            f"Todo regresará a como estaba el {respaldo.fecha_texto} y se perderá lo que "
            "hiciste después. Por si acaso, antes guardamos un respaldo de cómo está ahora.",
            "Restaurar", aplicar, peligro=True)

    async def respaldo_exportar(self, e=None):
        aviso = self.ventana.vista_actual.aviso
        try:
            nombre, datos = self.respaldos.exportar()
            ruta = await self.ventana.selector_archivos.save_file(
                dialog_title="¿Dónde guardamos el respaldo?", file_name=nombre, src_bytes=datos)
        except Exception as error:
            aviso.mostrar(f"No pudimos exportar el respaldo. ({error})")
            self.ventana.actualizar()
            return
        if ruta:
            aviso.mostrar("Listo, el respaldo quedó guardado donde elegiste.", "aviso")
            self.ventana.actualizar()

    async def respaldo_importar(self, e=None):
        aviso = self.ventana.vista_actual.aviso
        try:
            archivos = await self.ventana.selector_archivos.pick_files(
                dialog_title="Elige un respaldo de Ventur (.db)", with_data=True)
        except Exception as error:
            aviso.mostrar(f"No pudimos abrir el archivo. ({error})")
            self.ventana.actualizar()
            return
        if not archivos:
            return
        archivo = archivos[0]
        datos = archivo.bytes
        if datos is None and archivo.path:
            with open(archivo.path, "rb") as f:
                datos = f.read()

        def aplicar():
            try:
                self.respaldos.restaurar_desde_bytes(datos)
            except Exception as error:
                aviso.mostrar(f"No pudimos usar ese archivo. ({error})")
                self.ventana.actualizar()
                return
            self.cerrar_sesion()
            self.ventana.avisar(self.marca.nombre, "Listo, se cargó el respaldo. "
                                "Vuelve a entrar con tu usuario.")

        self.ventana.confirmar(
            "Importar respaldo",
            f"Toda la información se cambiará por la del archivo «{archivo.name}» y se perderá "
            "lo que hay ahora. Por si acaso, antes guardamos un respaldo de cómo está.",
            "Importar", aplicar, peligro=True)

    def productos_cambiar_activo(self, producto):
        def aplicar():
            self.productos.cambiar_activo(producto.id, not producto.activo)
            self._refrescar_vista()

        if producto.activo:
            self.ventana.confirmar(
                "Dar de baja", f"«{producto.nombre}» ya no aparecerá en Caja ni en los reportes. "
                "No se borra: sus ventas se quedan guardadas y puedes reactivarlo cuando quieras.",
                "Dar de baja", aplicar, peligro=True)
        else:
            aplicar()

    def proveedores_formulario(self, proveedor):
        id_prov = proveedor.id if proveedor else 0
        formulario_proveedor(self.ventana, proveedor,
                             lambda datos: self._guardar_proveedor(id_prov, datos))

    def _guardar_proveedor(self, id_proveedor, datos, despues=None):
        try:
            self.proveedores.guardar(id_proveedor, datos["nombre"], datos["telefono"],
                                     datos["correo"], datos.get("marca", ""))
        except ValueError as error:
            return str(error)
        if despues:
            despues()
        else:
            self._refrescar_vista()
        return None

    def _abrir_proveedores(self):
        modulo = next(m for m in self.catalogo_modulos.para_rol(self.usuario.rol)
                      if m.id == "proveedores")
        self.abrir_modulo(modulo)

    def proveedores_espacio(self, id_proveedor):
        if not self.usuario.es_admin:
            return
        proveedor = self.proveedores.obtener(id_proveedor)
        recargar = lambda: self.proveedores_espacio(id_proveedor)

        def agregar_marca(nombre):
            try:
                self.proveedores.agregar_marca(id_proveedor, nombre)
            except ValueError as error:
                vista.mostrar_error(str(error))
                self.ventana.actualizar()
                return
            self.proveedores_espacio(id_proveedor)
            self.ventana.vista_actual._elegir("marcas")

        def cambiar_activo():
            def aplicar():
                self.proveedores.cambiar_activo(id_proveedor, not proveedor.activo)
                recargar()

            if proveedor.activo:
                self.ventana.confirmar(
                    f"Dar de baja a {proveedor.nombre}", "Sus marcas ya no aparecerán al dar de alta productos. Si se le debe "
                    "algo, seguirá saliendo en el corte. No se borra nada y puedes reactivarlo.",
                    "Dar de baja", aplicar, peligro=True)
            else:
                aplicar()

        def editar():
            formulario_proveedor(self.ventana, proveedor,
                                 lambda datos: self._guardar_proveedor(id_proveedor, datos, recargar))

        vista = VistaEspacio(
            proveedor, self._abrir_proveedores,
            al_resumen=lambda: self.espacio.resumen(id_proveedor),
            al_productos=lambda: self.productos.de_proveedor(id_proveedor),
            al_ventas=lambda: self.espacio.ventas(id_proveedor),
            al_pagos=lambda: self.cortes.historial(id_proveedor=id_proveedor),
            al_editar=editar,
            al_agregar_marca=agregar_marca,
            al_cambiar_activo=cambiar_activo,
            al_actualizar_pantalla=self.ventana.actualizar)
        self._pantalla = recargar
        self._atras = self._abrir_proveedores
        self.ventana.mostrar_modulo(vista)

    def _refrescar_vista(self):
        # POLIMORFISMO: no importa qué pantalla esté abierta (productos, empleados, cortes...),
        # todas heredan de VistaBase y cada una responde a refrescar() a su manera.
        vista = self.ventana.vista_actual
        if hasattr(vista, "refrescar"):
            vista.refrescar()
        self.ventana.actualizar()
