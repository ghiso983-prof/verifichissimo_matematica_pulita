"""Primitive MathML e rendering delle espressioni intere."""

from __future__ import annotations

import re
from typing import Any

from .calcoli import frac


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


# ---------------------------------------------------------------------------
# Frazioni
# ---------------------------------------------------------------------------


def frazione(numeratore: Any, denominatore: Any) -> str:
    """Racchiude numeratore e denominatore in un elemento ``mfrac``.

    Parametri:
        numeratore: Any - Valore del numeratore.
        denominatore: Any - Valore del denominatore.

    Restituisce:
        str - Frammento ``<mfrac>`` con numeratore e denominatore.

    Esempio:
        frazione("<mn>3</mn>", "<mn>4</mn>") restituisce "<mfrac><mn>3</mn><mn>4</mn></mfrac>"
    """
    return "<mfrac>" + str(numeratore) + str(denominatore) + "</mfrac>"


def numero_semplificato(valore: Any, risultato: Any, tipo: str = "apice",
                        lato: str = "destra") -> str:
    """Numero barrato con il valore risultante collocato in apice o pedice.

    Parametri:
        valore: Any - Valore originale barrato.
        risultato: Any - Valore risultante della semplificazione.
        tipo: str - Lato della semplificazione: ``apice`` oppure ``pedice``.
        lato: str - Lato di collocazione del risultato: ``destra`` oppure ``sinistra``.

    Restituisce:
        str - Numero barrato in MathML.

    Esempio:
        numero_semplificato(2, 1, "apice", "destra")
    """
    tipo = str(tipo).casefold()
    if tipo not in ("apice", "pedice"):
        raise ValueError("Il tipo deve essere 'apice' oppure 'pedice'.")
    lato = str(lato).casefold()
    if lato not in ("destra", "sinistra"):
        raise ValueError("Il lato deve essere 'destra' oppure 'sinistra'.")
    base = (
        "<mtext><span style='display:inline-block;position:relative;"
        "padding:0 2px;'>"
        f"{valore}"
        "<span class='barra-semplificazione' style='position:absolute;"
        "left:-1px;right:-1px;top:52%;height:2px;background:black;"
        "transform:rotate(-24deg);transform-origin:center;"
        "pointer-events:none;'></span></span></mtext>"
    )
    esito = mn(risultato)
    if lato == "destra":
        return f"<msup>{base}{esito}</msup>" if tipo == "apice" else f"<msub>{base}{esito}</msub>"
    if tipo == "apice":
        return f"<mmultiscripts>{base}<none/><none/><mprescripts/><none/>{esito}</mmultiscripts>"
    return f"<mmultiscripts>{base}<none/><none/><mprescripts/>{esito}<none/></mmultiscripts>"


def frazione_annotata(n: Any, d: Any, n_risultato: Any = None,
                     d_risultato: Any = None, lato_n: str = "destra",
                     lato_d: str = "destra") -> str:
    """Frazione con i termini originari barrati per le semplificazioni.

    Parametri:
        n: Any - Numeratore originale della frazione.
        d: Any - Denominatore originale della frazione.
        n_risultato: Any - Valore del numeratore ridotto; se ``None`` non si annota.
        d_risultato: Any - Valore del denominatore ridotto; se ``None`` non si annota.
        lato_n: str - Lato del numeratore: ``destra`` oppure ``sinistra``.
        lato_d: str - Lato del denominatore: ``destra`` oppure ``sinistra``.

    Restituisce:
        str - Frammento ``<mfrac>`` con eventuali termini barrati.

    Esempio:
        frazione_annotata(2, 4, 1, 2) restituisce la frazione ``2/4`` con ``1/2`` barrato.
    """
    numeratore = mn(n) if n_risultato is None else numero_semplificato(n, n_risultato, "apice", lato_n)
    denominatore = mn(d) if d_risultato is None else numero_semplificato(d, d_risultato, "pedice", lato_d)
    return frazione(numeratore, denominatore)


def frac_mathml(valore: frac) -> str:
    """Restituisce il frammento MathML di una frazione.

    Parametri:
        valore: frac - Frazione da rappresentare.

    Restituisce:
        str - Frammento ``<mfrac>``; un numero intero se il denominatore e' uno.

    Esempio:
        frac_mathml(frac(3, 4)) restituisce "<mfrac><mn>3</mn><mn>4</mn></mfrac>"
    """
    if valore.d == 1:
        return mn(valore.n)
    return frazione(mn(valore.n), mn(valore.d))


def frac_testo(valore: frac, con_segno: bool = False, html: bool = False) -> str:
    """Restituisce la rappresentazione testuale di una frazione.

    Parametri:
        valore: frac - Frazione da scrivere.
        con_segno: bool - Se vero aggiunge il segno davanti alla frazione.
        html: bool - Se vero usa la notazione HTML con stili della frazione.

    Restituisce:
        str - Testo della frazione, eventualmente con segno.

    Esempio:
        frac_testo(frac(3, 4)) restituisce "3/4"
    """
    if valore.d == 1:
        nome = str(valore.n)
    elif html:
        nome = (
            "<span class='fr'><span>" + str(valore.n)
            + "</span><span class='fd'>" + str(valore.d)
            + "</span></span>"
        )
    else:
        nome = f"{valore.n}/{valore.d}"
    if con_segno:
        return ("&minus;" if valore.segno < 0 else "+") + nome
    return ("&minus;" if valore.segno < 0 else "") + nome


def frac_con_segno_mathml(valore: frac, esplicito: bool = False) -> str:
    """Restituisce il MathML di una frazione con l'eventuale segno.

    Parametri:
        valore: frac - Frazione da rappresentare.
        esplicito: bool - Se vero aggiunge il segno positivo.

    Restituisce:
        str - Frammento MathML della frazione con segno.

    Esempio:
        frac_con_segno_mathml(frac(-1, 2)) restituisce il frammento con il segno meno.
    """
    corpo = frac_mathml(valore)
    if valore.segno < 0:
        return mo("&minus;") + corpo
    if esplicito:
        return mo("+") + corpo
    return corpo


# ---------------------------------------------------------------------------
# Rendering delle frazioni nelle espressioni
# ---------------------------------------------------------------------------


def _mostra_numero(x: Any) -> str:
    """Rende in MathML un numero intero o una frazione esatta.

    Parametri:
        x: Any - Intero, istanza ``frac`` o nodo da rappresentare.

    Restituisce:
        str - Frammento MathML della rappresentazione.

    Esempio:
        _mostra_numero(3) restituisce "<mn>3</mn>"
    """
    if isinstance(x, frac):
        return frac_con_segno_mathml(x, esplicito=False)
    if isinstance(x, dict) and x.get("tipo") == "frac":
        frazione_nodo = frac(int(x.get("n") or 0), int(x.get("d") or 1))
        if int(x.get("segno", 1)) < 0:
            frazione_nodo = -frazione_nodo
        return frac_con_segno_mathml(frazione_nodo, esplicito=False)
    numero_valore = int(x["valore"]) if isinstance(x, dict) else int(x)
    return (mo("−") if numero_valore < 0 else "") + mn(abs(numero_valore))


def _mostra_prodotto(x: dict) -> str:
    parti = []
    for indice, fattore in enumerate(x["fattori"]):
        if isinstance(fattore, dict) and fattore.get("tipo") == "gruppo":
            parti.append(_mostra_gruppo(fattore))
        elif isinstance(fattore, dict) and fattore.get("tipo") == "prodotto":
            parti.append(_mostra_prodotto(fattore))
        elif isinstance(fattore, frac):
            resa = frac_con_segno_mathml(fattore, esplicito=False)
            if indice > 0 and fattore.segno < 0:
                resa = parentesi(resa)
            parti.append(resa)
        elif isinstance(fattore, dict) and fattore.get("tipo") == "frac":
            resa = _mostra_numero(fattore)
            if indice > 0 and int(fattore.get("segno", 1)) < 0:
                resa = parentesi(resa)
            parti.append(resa)
        else:
            resa = _mostra_numero(fattore)
            if indice > 0 and int(fattore["valore"]) < 0:
                resa = parentesi(resa)
            parti.append(resa)
    return mo("⋅").join(parti)


def _mostra_gruppo(x: dict) -> str:
    corpo = mostra_espressione(x["elementi"], contenitore=False)
    return (mo("−") if x.get("segno", 1) < 0 else "") + parentesi(corpo)


def mostra_espressione(vettore: list, contenitore: bool = True) -> str:
    """Rappresenta una sequenza di nodi in MathML.

    Parametri:
        vettore: list - Nodi da rappresentare.
        contenitore: bool - Se vero aggiunge il tag ``math`` esterno.

    Restituisce:
        str - Espressione MathML corrispondente.

    Esempio:
        mostra_espressione([numero(2), numero(-3)])
    """
    parti = []
    for i, x in enumerate(vettore):
        segno = 1
        if isinstance(x, frac):
            segno = -1 if x.segno < 0 else 1
            corpo = frac_mathml(x)
        elif isinstance(x, dict):
            tipo = x.get("tipo")
            if tipo == "numero":
                n = int(x["valore"])
                segno = -1 if n < 0 else 1
                corpo = mn(abs(n))
            elif tipo == "gruppo":
                segno = -1 if x.get("segno", 1) < 0 else 1
                corpo = parentesi(mostra_espressione(x["elementi"], contenitore=False))
            elif tipo == "prodotto":
                segno = 1
                corpo = _mostra_prodotto(x)
            elif tipo == "frac":
                segno = -1 if int(x.get("segno", 1)) < 0 else 1
                frazione_nodo = frac(int(x.get("n") or 0), int(x.get("d") or 1))
                if int(x.get("segno", 1)) < 0:
                    frazione_nodo = -frazione_nodo
                corpo = frac_mathml(frazione_nodo)
            else:
                segno = 1
                corpo = str(x)
        else:
            segno = -1 if x.segno < 0 else 1
            corpo = frac_mathml(x)
        if i:
            parti.append(mo("−" if segno < 0 else "+"))
        elif segno < 0:
            parti.append(mo("−"))
        parti.append(corpo)
    corpo = riga("".join(parti) if parti else mn("0"))
    return mat(corpo) if contenitore else str(corpo)
