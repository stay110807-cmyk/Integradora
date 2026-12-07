import re

_CORREO = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def correo(texto: str) -> str:
    texto = texto.strip()
    if texto and not _CORREO.match(texto):
        raise ValueError("Revisa el correo, debe verse así: nombre@correo.com")
    return texto


def telefono(texto: str) -> str:
    digitos = re.sub(r"\D", "", texto)
    if not digitos:
        return ""
    if len(digitos) == 12 and digitos.startswith("52"):
        digitos = digitos[2:]
    if len(digitos) != 10:
        raise ValueError("El teléfono debe tener 10 dígitos, por ejemplo 618 123 4567.")
    return digitos


def mostrar_telefono(digitos: str) -> str:
    if len(digitos) == 10 and digitos.isdigit():
        return f"{digitos[:3]} {digitos[3:6]} {digitos[6:]}"
    return digitos
