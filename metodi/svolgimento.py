"""Passaggi intermedi didattici per somme e prodotti di interi."""

from fractions import Fraction

from .calcoli import (
    _copia_elemento,
    calcolo_totale,
    frac,
    gruppo,
    numero,
)
from .visualizzazione import mostra_espressione


def _nodo_numerico(valore: int | Fraction) -> dict:
    if isinstance(valore, Fraction):
        return numero(frac(valore.numerator, valore.denominator))
    return numero(valore)


def _nega_elemento(x: dict) -> dict:
    n = _copia_elemento(x)
    if n["tipo"] == "numero":
        n["valore"] = -n["valore"]
    elif n["tipo"] == "frac":
        n["segno"] *= -1
    elif n["tipo"] == "prodotto" and n["fattori"]:
        from .calcoli import valore_elemento
        n["fattori"][0] = _nodo_numerico(-valore_elemento(n["fattori"][0]))
    elif n["tipo"] == "gruppo":
        n["segno"] *= -1
    return n


def _contiene_gruppo_negativo(v: list[dict]) -> bool:
    return any(
        x["tipo"] == "gruppo" and
        (x.get("segno", 1) < 0 or _contiene_gruppo_negativo(x["elementi"]))
        for x in v
    )


def _distribuisci_negazioni(v: list[dict]) -> list[dict]:
    """Distribuisce i segni negativi sui contenuti dei gruppi."""
    risultato = []
    for x in v:
        if x["tipo"] != "gruppo":
            risultato.append(_copia_elemento(x))
        elif x.get("segno", 1) < 0:
            risultato.extend(_nega_elemento(y) for y in x["elementi"])
        else:
            risultato.append(gruppo(_distribuisci_negazioni(x["elementi"])))
    return risultato


def _contiene_prodotto(v: list[dict]) -> bool:
    return any(
        x["tipo"] == "prodotto" or
        (x["tipo"] == "gruppo" and _contiene_prodotto(x["elementi"]))
        for x in v
    )


def _prodotti_svolti(v: list[dict]) -> list[dict]:
    risultato = []
    for x in v:
        if x["tipo"] == "prodotto":
            from .calcoli import valore_elemento
            risultato.append(_nodo_numerico(valore_elemento(x)))
        elif x["tipo"] == "gruppo":
            interno = _prodotti_svolti(x["elementi"])
            risultato.append(gruppo(interno, x.get("segno", 1)))
        else:
            risultato.append(_copia_elemento(x))
    return risultato


def _passaggio_prodotto_singolo(vettore: list[dict]) -> list[dict]:
    """Risolve il primo prodotto presente nel vettore."""
    nuovo = [_copia_elemento(x) for x in vettore]
    for i, x in enumerate(nuovo):
        if x["tipo"] == "prodotto":
            from .calcoli import valore_elemento
            nuovo[i] = _nodo_numerico(valore_elemento(x))
            return nuovo
    return nuovo


def svolgimento_passo_passo(v: list[dict]) -> list[dict]:
    """Effettua una sola trasformazione didattica alla volta.

    Parametri:
        v: list[dict] - Vettore corrente dell'espressione.

    Restituisce:
        list[dict] - Nuovo vettore dopo un unico passaggio.

    Esempio:
        svolgimento_passo_passo([numero(2), numero(3)])
    """
    nuovo = [_copia_elemento(x) for x in v]
    if _contiene_gruppo_negativo(nuovo):
        return _distribuisci_negazioni(nuovo)
    for i, x in enumerate(nuovo):
        if x["tipo"] == "gruppo":
            interno = svolgimento_passo_passo(x["elementi"])
            if len(interno) == 1 and interno[0]["tipo"] in ("numero", "frac"):
                nuovo[i] = interno[0]
            else:
                nuovo[i] = gruppo(interno)
            return nuovo
    for i, x in enumerate(nuovo):
        if x["tipo"] == "prodotto":
            from .calcoli import valore_elemento
            nuovo[i] = _nodo_numerico(valore_elemento(x))
            return nuovo
    if len(nuovo) > 1:
        from .calcoli import valore_elemento
        nuovo = [
            _nodo_numerico(valore_elemento(nuovo[0]) + valore_elemento(nuovo[1]))
        ] + nuovo[2:]
    return nuovo


def svolgimento_stesso_livello(v: list[dict]) -> list[dict]:
    """Applica in un passaggio tutte le operazioni dello stesso livello.

    Parametri:
        v: list[dict] - Vettore corrente dell'espressione.

    Restituisce:
        list[dict] - Nuovo vettore semplificato per livello.

    Esempio:
        svolgimento_stesso_livello([numero(2), numero(3)])
    """
    nuovo = [_copia_elemento(x) for x in v]
    if _contiene_gruppo_negativo(nuovo):
        return _distribuisci_negazioni(nuovo)
    if _contiene_prodotto(nuovo):
        return _prodotti_svolti(nuovo)
    if any(x["tipo"] == "gruppo" for x in nuovo):
        from .calcoli import valore_elemento
        return [
            _nodo_numerico(valore_elemento(x)) if x["tipo"] == "gruppo"
            else _copia_elemento(x)
            for x in nuovo
        ]
    return [_nodo_numerico(calcolo_totale(nuovo))]


def _completo(v: list[dict]) -> bool:
    return len(v) == 1 and v[0]["tipo"] in ("numero", "frac")


def _soluzione_passaggi(v: list[dict], modalita: str) -> str:
    """Costruisce tutti i passaggi HTML dell'espressione."""
    corrente = [_copia_elemento(x) for x in v]
    parti = ["<p>" + mostra_espressione(corrente) + "</p>"]
    for _ in range(200):
        if _completo(corrente):
            break
        precedente = corrente
        corrente = (
            svolgimento_stesso_livello(corrente)
            if modalita == "livelli"
            else svolgimento_passo_passo(corrente)
        )
        if corrente == precedente:
            raise RuntimeError("Lo svolgimento non ha prodotto un nuovo passaggio.")
        parti.append("<p>" + mostra_espressione(corrente) + "</p>")
    if not _completo(corrente):
        raise RuntimeError("Numero massimo di passaggi superato.")
    return "".join(parti)
