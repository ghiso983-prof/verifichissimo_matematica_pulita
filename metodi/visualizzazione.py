"""Primitive MathML e rendering delle espressioni intere."""

import re
from typing import Any


def mn(valore: Any) -> str:
    """Restituisce un numero MathML."""
    return "<mn>" + str(valore) + "</mn>"


def mo(valore: Any) -> str:
    """Restituisce un operatore MathML."""
    return "<mo>" + str(valore) + "</mo>"


def mat(contenuto: Any) -> str:
    """Racchiude il contenuto in un elemento MathML."""
    return "<math>" + str(contenuto) + "</math>"


def riga(contenuto: Any) -> str:
    """Racchiude il contenuto in una riga MathML."""
    return "<mrow>" + str(contenuto) + "</mrow>"


def parentesi(contenuto: Any) -> str:
    """Racchiude il contenuto tra parentesi tonde MathML."""
    return mo("(") + str(contenuto) + mo(")")


def normalizza_matematica_html(contenuto: Any) -> str:
    """Normalizza simboli MathML quando il contenuto entra nell'HTML."""
    testo = "" if contenuto is None else str(contenuto)
    testo = testo.replace("−", "&minus;")
    testo = testo.replace("·", "&middot;")
    testo = re.sub(r"\s+", " ", testo)
    return testo


def _mostra_numero(x: dict) -> str:
    numero = int(x["valore"])
    return (mo("−") if numero < 0 else "") + mn(abs(numero))


def _mostra_prodotto(x: dict) -> str:
    parti = []
    for fattore in x["fattori"]:
        tipo = fattore["tipo"]
        if tipo == "gruppo":
            parti.append(parentesi(_mostra_gruppo(fattore)))
        elif tipo == "prodotto":
            parti.append(_mostra_prodotto(fattore))
        else:
            parti.append(_mostra_numero(fattore))
    return mo("·").join(parti)


def _mostra_gruppo(x: dict) -> str:
    corpo = mostra_espressione(x["elementi"], contenitore=False)
    return (mo("−") if x.get("segno", 1) < 0 else "") + parentesi(corpo)


def mostra_espressione(vettore: list[dict], contenitore: bool = True) -> str:
    """Rappresenta una sequenza di nodi in MathML.

    Parametri:
        vettore: list[dict] - Nodi da rappresentare.
        contenitore: bool - Se vero aggiunge il tag ``math`` esterno.

    Restituisce:
        str - Espressione MathML corrispondente.

    Esempio:
        mostra_espressione([numero(2), numero(-3)])
    """
    parti = []
    for i, x in enumerate(vettore):
        tipo = x["tipo"]
        if tipo == "numero":
            n = int(x["valore"])
            segno = -1 if n < 0 else 1
            corpo = mn(abs(n))
        elif tipo == "gruppo":
            segno = -1 if x.get("segno", 1) < 0 else 1
            corpo = parentesi(mostra_espressione(x["elementi"], False))
        elif tipo == "prodotto":
            segno = 1
            corpo = _mostra_prodotto(x)
        else:
            segno = 1
            corpo = str(x)
        if i:
            parti.append(mo("−" if segno < 0 else "+"))
        elif segno < 0:
            parti.append(mo("−"))
        parti.append(corpo)
    corpo = riga("".join(parti) if parti else mn("0"))
    return mat(corpo) if contenitore else str(corpo)
