"""Generatori casuali atomici e costruzione delle espressioni."""

import random

from .calcoli import (
    _copia_elemento,
    calcolo_totale,
    gruppo,
    numero,
    prodotto,
)
from .visualizzazione import mn, mo, mat, riga, mostra_espressione


def casuale_intero(minimo: int = -10, massimo: int = 10,
                   escludi_zero: bool = False) -> int:
    """Estrae un intero casuale nell'intervallo richiesto.

    Parametri:
        minimo: int - Limite inferiore dell'intervallo.
        massimo: int - Limite superiore dell'intervallo.
        escludi_zero: bool - Se vero, evita il valore zero.

    Restituisce:
        int - Numero casuale compreso tra minimo e massimo.

    Esempio:
        casuale_intero(-5, 5, True)
    """
    minimo, massimo = int(minimo), int(massimo)
    if minimo > massimo:
        raise ValueError("Intervallo casuale non valido.")
    if escludi_zero and minimo <= 0 <= massimo:
        candidati = [n for n in range(minimo, massimo + 1) if n != 0]
        return random.choice(candidati)
    return random.randint(minimo, massimo)


def genera_intero(minimo: int = -10, massimo: int = 10,
                  escludi_zero: bool = False) -> dict:
    """Genera un nodo numero casuale.

    Parametri:
        minimo: int - Limite inferiore.
        massimo: int - Limite superiore.
        escludi_zero: bool - Se vero, evita lo zero.

    Restituisce:
        dict - Nodo ``numero`` pronto per un'espressione.

    Esempio:
        genera_intero(-5, 5, True)
    """
    return numero(casuale_intero(minimo, massimo, escludi_zero))


def genera_prodotto_interi(minimo: int = -10, massimo: int = 10,
                           escludi_zero: bool = False) -> dict:
    """Genera un prodotto di due nodi interi casuali.

    Parametri:
        minimo: int - Limite inferiore dei fattori.
        massimo: int - Limite superiore dei fattori.
        escludi_zero: bool - Se vero, evita fattori nulli.

    Restituisce:
        dict - Nodo ``prodotto`` con due fattori casuali.

    Esempio:
        genera_prodotto_interi(-10, 10, True)
    """
    return prodotto(
        genera_intero(minimo, massimo, escludi_zero),
        genera_intero(minimo, massimo, escludi_zero),
    )


def genera_espressione(rmin: int = -20, rmax: int = 20,
                       nmin: int = -10, nmax: int = 10,
                       numero_numeri: int = 4,
                       numeri_moltiplicati: int = 1,
                       risultato=None) -> list[dict]:
    """Genera una somma di interi e prodotti con risultato controllato.

    Parametri:
        rmin: int - Limite inferiore del risultato obiettivo.
        rmax: int - Limite superiore del risultato obiettivo.
        nmin: int - Limite inferiore dei termini casuali.
        nmax: int - Limite superiore dei termini casuali.
        numero_numeri: int - Numero complessivo dei termini.
        numeri_moltiplicati: int - Numero dei prodotti nell'espressione.
        risultato: int | None - Risultato desiderato, se impostato.

    Restituisce:
        list[dict] - Elenco di nodi che forma l'espressione.

    Esempio:
        genera_espressione(numero_numeri=4, numeri_moltiplicati=1)
    """
    valori = (rmin, rmax, nmin, nmax, numero_numeri, numeri_moltiplicati)
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in valori):
        raise ValueError("I parametri della generazione devono essere interi.")
    if rmin > rmax or nmin > nmax:
        raise ValueError("Intervalli non validi.")
    if numero_numeri < 2 or numeri_moltiplicati < 0 or numeri_moltiplicati >= numero_numeri:
        raise ValueError("Numero di termini o di prodotti non valido.")
    obiettivo = casuale_intero(rmin, rmax) if risultato is None else int(risultato)
    quantita_numeri = numero_numeri - numeri_moltiplicati - 1
    for _ in range(6000):
        termini = []
        parziale = 0
        for _ in range(numeri_moltiplicati):
            p = genera_prodotto_interi(nmin, nmax)
            termini.append(p)
            parziale += p["fattori"][0]["valore"] * p["fattori"][1]["valore"]
        for _ in range(quantita_numeri):
            n = genera_intero(nmin, nmax)
            termini.append(n)
            parziale += n["valore"]
        mancante = obiettivo - parziale
        if nmin <= mancante <= nmax:
            termini.append(numero(mancante))
            random.shuffle(termini)
            return termini
    raise ValueError("Nessuna combinazione valida per il risultato richiesto.")


def genera_annidata() -> list[dict]:
    """Genera un'espressione con una parentesi interna valida.

    Restituisce:
        list[dict] - Espressione annidata pronta per lo svolgimento.

    Esempio:
        genera_annidata()
    """
    for _ in range(120):
        esterna = genera_espressione()
        indici = [i for i, x in enumerate(esterna) if x["tipo"] == "numero"]
        random.shuffle(indici)
        for i in indici:
            obiettivo = esterna[i]["valore"]
            try:
                interna = genera_espressione(
                    nmin=-10, nmax=10,
                    numero_numeri=3, numeri_moltiplicati=1,
                    risultato=obiettivo,
                )
            except ValueError:
                continue
            esterna[i] = gruppo(interna)
            return esterna
    raise ValueError("Non è stato possibile generare una parentesi valida.")


def crea_esercizio(annidata: bool = False, modalita: str = "totale") -> list[str]:
    """Crea testo, svolgimento e risultato per un esercizio.

    Parametri:
        annidata: bool - Se vero genera un'espressione con parentesi.
        modalita: str - Una tra ``totale``, ``livelli`` o ``passo``.

    Restituisce:
        list[str] - Lista con testo, soluzione e risultato testuale.

    Esempio:
        crea_esercizio(False, "totale")
    """
    if modalita not in ("totale", "livelli", "passo"):
        raise ValueError("Modalità di svolgimento non riconosciuta.")
    from .svolgimento import _soluzione_passaggi
    vettore = genera_annidata() if annidata else genera_espressione()
    risultato = calcolo_totale(vettore)
    testo = "<p>Calcola: " + mostra_espressione(vettore) + "</p>"
    if modalita == "totale":
        soluzione = "<p>Risultato: " + mat(riga(mn(risultato))) + "</p>"
    else:
        soluzione = _soluzione_passaggi(vettore, modalita)
        soluzione += "<p>Risultato: " + mat(riga(mn(risultato))) + "</p>"
    return [testo, soluzione, str(risultato)]
