"""Validadores de formato: CNPJ (dígito verificador), datas, valores, UF, URL.

Somente biblioteca padrão. Cada validador devolve (ok, motivo) — o motivo
é texto curto para o relatório, nunca um juízo sobre o órgão publicador.
"""
import re
from datetime import date, datetime
from urllib.parse import urlparse

UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS",
    "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC",
    "SP", "SE", "TO",
}

_VAZIOS = {"", "null", "none", "nan", "n/a", "-", "--"}


def is_empty(value):
    """Vazio = ausente, string em branco ou marcador comum de ausência."""
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip().lower() in _VAZIOS
    return False


def only_digits(value):
    return re.sub(r"\D", "", str(value))


def valid_cnpj(value):
    """CNPJ de 14 dígitos com os dois dígitos verificadores corretos.

    Aceita com ou sem máscara (00.000.000/0001-00). Sequências repetidas
    (000...0, 111...1) são rejeitadas mesmo quando o cálculo fecha.
    Não consulta a Receita: valida formato, não existência nem situação.
    """
    digits = only_digits(value)
    if len(digits) != 14:
        return False, f"CNPJ com {len(digits)} dígitos (esperado 14)"
    if len(set(digits)) == 1:
        return False, "CNPJ com todos os dígitos iguais"
    for size, weights in (
        (12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
        (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
    ):
        total = sum(int(d) * w for d, w in zip(digits[:size], weights))
        rest = total % 11
        expected = 0 if rest < 2 else 11 - rest
        if int(digits[size]) != expected:
            return False, "dígito verificador do CNPJ não confere"
    return True, ""


_DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S", "%d-%m-%Y")


def parse_date(value):
    """Devolve datetime.date ou None. Aceita ISO e dd/mm/aaaa."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    return None


def valid_date(value, reference=None, max_future_days=366):
    parsed = parse_date(value)
    if parsed is None:
        return False, "data fora dos formatos ISO ou dd/mm/aaaa, ou inexistente"
    if parsed.year < 1900:
        return False, f"data anterior a 1900 ({parsed.isoformat()})"
    if reference is not None and (parsed - reference).days > max_future_days:
        return False, f"data mais de {max_future_days} dias no futuro ({parsed.isoformat()})"
    return True, ""


def parse_number(value):
    """Número em formato brasileiro (1.234,56) ou internacional (1234.56)."""
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace("R$", "").strip()
    if not text:
        return None
    if "," in text:  # 1.234,56 -> 1234.56
        text = text.replace(".", "").replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def valid_value(value, allow_zero=True, allow_negative=False):
    number = parse_number(value)
    if number is None:
        return False, "valor não numérico"
    if number < 0 and not allow_negative:
        return False, f"valor negativo ({number})"
    if number == 0 and not allow_zero:
        return False, "valor zero onde se espera valor positivo"
    return True, ""


def valid_integer(value):
    if isinstance(value, int):
        return True, ""
    text = str(value).strip()
    if re.fullmatch(r"-?\d+", text):
        return True, ""
    number = parse_number(value)
    if number is not None and number == int(number):
        return False, "inteiro gravado com casas decimais"
    return False, "não é um inteiro"


def valid_uf(value):
    if str(value).strip().upper() in UFS:
        return True, ""
    return False, f"UF fora da lista oficial ({value!r})"


def valid_url(value):
    """Formato de URL http(s). Não faz requisição: link morto de verdade
    só se confirma acessando, o que esta ferramenta não faz (ver limites)."""
    parsed = urlparse(str(value).strip())
    if parsed.scheme in ("http", "https") and "." in parsed.netloc:
        return True, ""
    return False, "URL malformada ou sem esquema http(s)"


VALIDATORS = {
    "cnpj": lambda v, ref=None: valid_cnpj(v),
    "data": lambda v, ref=None: valid_date(v, reference=ref),
    "valor": lambda v, ref=None: valid_value(v),
    "valor_positivo": lambda v, ref=None: valid_value(v, allow_zero=False),
    "inteiro": lambda v, ref=None: valid_integer(v),
    "uf": lambda v, ref=None: valid_uf(v),
    "url": lambda v, ref=None: valid_url(v),
}
