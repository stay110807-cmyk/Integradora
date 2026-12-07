-- Ventur: database structure for MySQL 8.0
-- Same tables, keys and rules as the SQLite database the app creates in src/models/base_datos.py.
-- Run with:  mysql -u root -p < ventur_mysql.sql

DROP DATABASE IF EXISTS ventur;
CREATE DATABASE ventur CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ventur;

CREATE TABLE proveedores (
    id_proveedor   INT AUTO_INCREMENT PRIMARY KEY,
    nombre_prove   VARCHAR(120) NOT NULL,
    fecha_ingreso  DATE         NOT NULL,
    estatus        TINYINT(1)   NOT NULL DEFAULT 1
) ENGINE = InnoDB;

CREATE TABLE proveedores_contactos (
    id_contacto    INT AUTO_INCREMENT PRIMARY KEY,
    id_proveedor   INT          NOT NULL,
    tipo_contacto  VARCHAR(20)  NOT NULL,
    contacto       VARCHAR(120) NOT NULL,
    CONSTRAINT fk_contacto_proveedor FOREIGN KEY (id_proveedor)
        REFERENCES proveedores (id_proveedor)
) ENGINE = InnoDB;

CREATE TABLE marcas (
    id_marca       INT AUTO_INCREMENT PRIMARY KEY,
    id_proveedor   INT          NOT NULL,
    nombre_marca   VARCHAR(120) NOT NULL,
    CONSTRAINT fk_marca_proveedor FOREIGN KEY (id_proveedor)
        REFERENCES proveedores (id_proveedor)
) ENGINE = InnoDB;

CREATE TABLE productos (
    id_producto    INT AUTO_INCREMENT PRIMARY KEY,
    id_marca       INT           NOT NULL,
    nombre_produ   VARCHAR(150)  NOT NULL,
    descripcion    VARCHAR(500)  NOT NULL DEFAULT '',
    precio_venta   DECIMAL(10,2) NOT NULL,
    stock_produ    INT           NOT NULL DEFAULT 0,
    codigo_barras  VARCHAR(50)   NULL UNIQUE,
    estatus        TINYINT(1)    NOT NULL DEFAULT 1,
    CONSTRAINT fk_producto_marca FOREIGN KEY (id_marca) REFERENCES marcas (id_marca),
    CONSTRAINT ck_producto_precio CHECK (precio_venta > 0),
    CONSTRAINT ck_producto_stock  CHECK (stock_produ >= 0)
) ENGINE = InnoDB;

CREATE TABLE empleados (
    id_empleado     INT AUTO_INCREMENT PRIMARY KEY,
    nombre_empleado VARCHAR(120) NOT NULL,
    rol             VARCHAR(20)  NOT NULL,
    telefono        VARCHAR(20)  NULL,
    correo          VARCHAR(120) NULL,
    direccion       VARCHAR(200) NULL,
    usuario         VARCHAR(50)  NOT NULL UNIQUE,
    contrasena_hash CHAR(64)     NOT NULL,
    sal             CHAR(32)     NOT NULL,
    activo          TINYINT(1)   NOT NULL DEFAULT 1,
    CONSTRAINT ck_empleado_rol CHECK (rol IN ('Administrador', 'Empleado'))
) ENGINE = InnoDB;

CREATE TABLE movimientos_inventario (
    id_movimiento  INT AUTO_INCREMENT PRIMARY KEY,
    id_producto    INT          NOT NULL,
    id_empleado    INT          NOT NULL,
    tipo           VARCHAR(10)  NOT NULL,
    cantidad       INT          NOT NULL,
    fecha_hora     DATETIME     NOT NULL,
    observaciones  VARCHAR(300) NOT NULL DEFAULT '',
    CONSTRAINT fk_movimiento_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto),
    CONSTRAINT fk_movimiento_empleado FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT ck_movimiento_tipo CHECK (tipo IN ('entrada', 'salida', 'ajuste', 'venta'))
) ENGINE = InnoDB;

CREATE TABLE ventas (
    id_venta           INT AUTO_INCREMENT PRIMARY KEY,
    id_empleado        INT          NOT NULL,
    fecha_hora         DATETIME     NOT NULL,
    forma_pago         VARCHAR(15)  NOT NULL,
    porcentaje_tarjeta DECIMAL(5,2) NOT NULL DEFAULT 0,
    CONSTRAINT fk_venta_empleado FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT ck_venta_forma_pago CHECK (forma_pago IN ('efectivo', 'transferencia', 'tarjeta'))
) ENGINE = InnoDB;

CREATE TABLE pagos_proveedores (
    id_pago        INT AUTO_INCREMENT PRIMARY KEY,
    id_proveedor   INT           NOT NULL,
    id_empleado    INT           NOT NULL,
    fecha_pago     DATETIME      NOT NULL,
    periodo_inicio DATETIME      NOT NULL,
    periodo_fin    DATETIME      NOT NULL,
    monto_total    DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_pago_proveedor FOREIGN KEY (id_proveedor) REFERENCES proveedores (id_proveedor),
    CONSTRAINT fk_pago_empleado  FOREIGN KEY (id_empleado)  REFERENCES empleados (id_empleado)
) ENGINE = InnoDB;

CREATE TABLE detalle_venta (
    id_detalle      INT AUTO_INCREMENT PRIMARY KEY,
    id_venta        INT           NOT NULL,
    id_producto     INT           NOT NULL,
    id_pago         INT           NULL,
    cantidad        INT           NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    monto_proveedor DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_detalle_venta    FOREIGN KEY (id_venta)    REFERENCES ventas (id_venta),
    CONSTRAINT fk_detalle_producto FOREIGN KEY (id_producto) REFERENCES productos (id_producto),
    CONSTRAINT fk_detalle_pago     FOREIGN KEY (id_pago)     REFERENCES pagos_proveedores (id_pago),
    CONSTRAINT ck_detalle_cantidad CHECK (cantidad > 0)
) ENGINE = InnoDB;
