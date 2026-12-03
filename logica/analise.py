from math import fsum
from string import ascii_letters, digits

from periodictable import elements, formula
from pyparsing import ParseBaseException

from dados.nomes import simbolo_nome


SUBSCRITOS = str.maketrans("₀₁₂₃₄₅₆₇₈₉·", "0123456789+")
CARACTERES = frozenset(ascii_letters + digits + "()[]{}+-. \t\r\n")

# Isótopos do hidrogênio com nome próprio: (nome curto, descrição completa).
ISOTOPOS_HIDROGENIO = {
    1: ("prótio", "prótio, hidrogênio-1"),
    2: ("deutério", "deutério, hidrogênio-2"),
    3: ("trítio", "trítio, hidrogênio-3"),
}

# Ânions monoatômicos usuais: (símbolo, carga) -> nome com o sufixo -eto.
ANIONS = {
    ("H", -1): "hidreto",
    ("F", -1): "fluoreto",
    ("Cl", -1): "cloreto",
    ("Br", -1): "brometo",
    ("I", -1): "iodeto",
    ("O", -2): "óxido",
    ("S", -2): "sulfeto",
    ("Se", -2): "seleneto",
    ("Te", -2): "telureto",
    ("N", -3): "nitreto",
    ("P", -3): "fosfeto",
    ("As", -3): "arseneto",
    ("C", -4): "carbeto",
}


def nomear(atomo):
    """Devolve o nome em português de um elemento, isótopo ou íon."""
    simbolo = elements[atomo.number].symbol
    nome = simbolo_nome.get(simbolo, atomo.name or simbolo).lower()
    isotopo = getattr(atomo, "isotope", None)
    carga = getattr(atomo, "charge", 0) or 0

    if isotopo is not None and simbolo == "H" and isotopo in ISOTOPOS_HIDROGENIO:
        curto, completo = ISOTOPOS_HIDROGENIO[isotopo]
    elif isotopo is not None:
        curto = completo = f"{nome}-{isotopo}"
    else:
        curto = completo = nome

    if carga == 0:
        return completo

    texto_carga = f"carga {abs(carga)}{'+' if carga > 0 else '−'}"
    if carga > 0:
        return f"cátion {curto}, {texto_carga}"
    if isotopo is None and (simbolo, carga) in ANIONS:
        return f"ânion {ANIONS[simbolo, carga]}, {texto_carga}"
    return f"ânion {curto}, {texto_carga}"


def analisar(texto):
    texto = texto.strip()
    if not texto:
        raise ValueError("Digite uma fórmula química.")
    if len(texto) > 256:
        raise ValueError("Use uma fórmula com até 256 caracteres.")

    normalizada = texto.translate(SUBSCRITOS)
    # Restringe a entrada a fórmulas; exclui misturas em %, densidades e sequências.
    if any(caractere not in CARACTERES for caractere in normalizada):
        raise ValueError("Há caracteres não aceitos. Consulte os exemplos de notação.")

    try:
        composto = formula(normalizada)
    except (ParseBaseException, ValueError, KeyError, ZeroDivisionError):
        raise ValueError("Fórmula inválida. Confira símbolos, isótopos, cargas e parênteses.") from None
    except TypeError:
        # No periodictable 2.1.0, Og[294], por exemplo, falha ao calcular a densidade.
        raise ValueError("A biblioteca não consegue processar este isótopo isolado por falta de dados de densidade. Tente o símbolo sem o isótopo.") from None

    if hasattr(composto, "total_mass") or hasattr(composto, "thickness"):
        raise ValueError("Digite apenas a fórmula, sem unidades como g, mL ou nm.")

    composicao = []
    total_atomos = 0
    tem_ions = False
    for atomo, quantidade in composto.atoms.items():
        if quantidade <= 0 or quantidade != int(quantidade):
            raise ValueError("As quantidades finais de átomos devem ser inteiras e positivas.")

        quantidade = int(quantidade)
        massa = atomo.mass
        contribuicao = quantidade * massa
        composicao.append({
            "simbolo": str(atomo),
            "nome": nomear(atomo),
            "quantidade": quantidade,
            "massa": massa,
            "contribuicao": contribuicao,
        })
        total_atomos += quantidade
        tem_ions = tem_ions or atomo.charge != 0

    massa_molar = fsum(item["contribuicao"] for item in composicao)

    for item in composicao:
        item["percentual"] = item["contribuicao"] * 100 / massa_molar

    return {
        "formula": texto,
        "composicao": composicao,
        "total_atomos": total_atomos,
        "massa_molar": massa_molar,
        "tem_ions": tem_ions,
    }
