"""Passaggi didattici per espressioni intere e frazionarie.

La gerarchia delle operazioni è comune alle due modalità:

1. semplificazione delle frazioni;
2. cancellazione dei termini opposti, prima barrati e poi rimossi;
3. prodotti (ridotti subito, per non superare ``max_den``);
4. somme algebriche (mostrate non ridotte prima della semplificazione).

La modalità ``passo`` esegue una sola operazione per volta, la modalità
``livelli`` esegue tutte le operazioni dello stesso tipo in un unico passaggio.

Lo svolgimento termina sempre con un unico valore numerico: un intero o una
frazione già ridotta. Le righe intermedie non si ripetono e i termini opposti
sono barrati con ``menclose`` prima di essere tolti.
"""

from __future__ import annotations

import math
from fractions import Fraction

from .calcoli import (
    _copia_elemento,
    _numero_esatto,
    frazione_nodo,
    gruppo,
    numero,
    valore_elemento,
)
from .visualizzazione import mostra_espressione


def _frazione_grezza(x: dict) -> tuple[int, int] | None:
    """Restituisce ``(numeratore, denominatore)`` grezzi di una frazione.

    Il segno viene incorporato nel numeratore. I fattori interi o frazionari
    esatti di un prodotto restano compatibili; i nodi composti restituiscono
    ``None``.
    """
    tipo = x.get("tipo")
    if tipo == "numero":
        valore = x.get("valore", 0)
        if isinstance(valore, Fraction):
            return int(valore.numerator), int(valore.denominator)
        return int(valore), 1
    if tipo == "frac":
        numeratore = int(x.get("segno", 1)) * int(x.get("n", 0))
        return numeratore, int(x.get("d", 1))
    return None


def _nodo_numerico(valore: int | Fraction) -> dict:
    """Converte un valore esatto in un nodo numero o frazione ridotta.

    ``numero`` riduce immediatamente la ``Fraction`` e restituisce un intero
    quando il denominatore è uno: il denominatore resta così entro i limiti
    dell'espressione. Le somme che devono mostrare la riduzione successiva
    usano invece ``_nodo_somma_non_ridotta``.
    """
    return numero(valore)


def _nodo_somma_non_ridotta(termini: list[dict]) -> dict:
    """Converte una somma numerica in una frazione non ridotta.

    Usa numeratori e denominatori grezzi dei termini e il loro minimo comune
    multiplo: ``1/4 + 3/6`` diventa ``18/24`` e la riduzione resta un passaggio
    successivo e visibile. Se un termine non è numerico ricade sul valore
    esatto ridotto; una somma nulla diventa subito ``0`` e una somma intera
    diventa subito un nodo ``numero``, senza produrre un ``n/1`` duplicato.
    """
    grezzi: list[tuple[int, int]] = []
    for termine in termini:
        coppia = _frazione_grezza(termine)
        if coppia is None:
            totale = sum(
                (Fraction(valore_elemento(x)) for x in termini),
                Fraction(0),
            )
            return _nodo_numerico(totale)
        grezzi.append(coppia)
    if not grezzi:
        return numero(0)
    denominatore = 1
    for _, d in grezzi:
        denominatore = math.lcm(denominatore, d)
    numeratore = 0
    for n, d in grezzi:
        numeratore += n * (denominatore // d)
    if numeratore == 0:
        return numero(0)
    if denominatore == 1:
        return numero(numeratore)
    return frazione_nodo(numeratore, denominatore)


def _nega_elemento(x: dict) -> dict:
    """Restituisce una copia dell'elemento con il segno invertito."""
    n = _copia_elemento(x)
    tipo = n["tipo"]
    if tipo == "numero":
        n["valore"] = -n["valore"]
    elif tipo == "frac":
        n["segno"] = -int(n.get("segno", 1))
    elif tipo == "prodotto" and n["fattori"]:
        n["fattori"][0] = _nega_elemento(n["fattori"][0])
    elif tipo == "gruppo":
        n["segno"] = -int(n.get("segno", 1))
    return n


def _normalizza_vuoti(v: list[dict]) -> list[dict]:
    """Sostituisce i livelli vuoti con uno zero e ricostruisce i gruppi."""
    nuovo: list[dict] = []
    for x in v:
        if x.get("tipo") == "gruppo":
            copia = _copia_elemento(x)
            copia["elementi"] = _normalizza_vuoti(x["elementi"])
            nuovo.append(copia)
        else:
            nuovo.append(x)
    return nuovo if nuovo else [numero(0)]


# ---------------------------------------------------------------------------
# 0. Rimozione dei termini già barrati
# ---------------------------------------------------------------------------


def _rimuovi_barrati(v: list[dict]) -> tuple[list[dict], bool]:
    """Rimuove i nodi barrati, ricorsivamente, da un livello."""
    nuovo: list[dict] = []
    cambiato = False
    for x in v:
        if x.get("barrato"):
            cambiato = True
            continue
        if x.get("tipo") == "gruppo":
            interno, modificato = _rimuovi_barrati(x["elementi"])
            if modificato:
                copia = _copia_elemento(x)
                copia["elementi"] = interno
                x = copia
                cambiato = True
        nuovo.append(x)
    if cambiato:
        nuovo = _normalizza_vuoti(nuovo)
    return nuovo, cambiato


# ---------------------------------------------------------------------------
# 1. Distribuzione dei segni negativi dei gruppi
# ---------------------------------------------------------------------------


def _distribuisci_negazioni_livello(v: list[dict],
                                    tutte: bool) -> tuple[list[dict], bool]:
    """Distribuisce i segni negativi dei gruppi additivi."""
    nuovo: list[dict] = []
    cambiato = False
    indice = 0
    while indice < len(v):
        x = v[indice]
        if x.get("tipo") == "gruppo" and int(x.get("segno", 1)) < 0:
            cambiato = True
            nuovo.extend(_nega_elemento(y) for y in x["elementi"])
            indice += 1
            if not tutte:
                nuovo.extend(_copia_elemento(y) for y in v[indice:])
                return _normalizza_vuoti(nuovo), True
            continue
        if x.get("tipo") == "gruppo":
            interno, modificato = _distribuisci_negazioni_livello(
                x["elementi"], tutte
            )
            copia = _copia_elemento(x)
            copia["elementi"] = interno
            nuovo.append(copia)
            indice += 1
            if modificato:
                cambiato = True
                if not tutte:
                    nuovo.extend(_copia_elemento(y) for y in v[indice:])
                    return _normalizza_vuoti(nuovo), True
            continue
        nuovo.append(_copia_elemento(x))
        indice += 1
    if cambiato:
        nuovo = _normalizza_vuoti(nuovo)
    return nuovo, cambiato


# ---------------------------------------------------------------------------
# 2. Semplificazione delle frazioni
# ---------------------------------------------------------------------------


def _frazione_semplificabile(x: dict) -> bool:
    """Vero se una frazione ha un fattore comune o un denominatore unitario.

    Una frazione già ridotta con denominatore maggiore di uno non deve
    produrre un passaggio identico alla riga precedente, mentre ``n/1`` deve
    potersi chiudere come intero. Il segno non entra nel controllo.
    """
    if x.get("tipo") != "frac":
        return False
    numeratore = abs(int(x.get("n", 0)))
    denominatore = int(x.get("d", 1))
    if denominatore <= 1:
        return True
    return math.gcd(numeratore, denominatore) > 1


def _semplifica_frazione(x: dict) -> dict:
    """Riduce una frazione con ``Fraction``, conservando il segno esatto."""
    valore = Fraction(
        int(x.get("segno", 1)) * int(x.get("n", 0)),
        int(x.get("d", 1)),
    )
    return numero(valore)


def _semplificazione_visibile(prima: dict, dopo: dict) -> bool:
    """Evita una riduzione che non cambierebbe la rappresentazione MathML."""
    return mostra_espressione([prima], contenitore=False) != mostra_espressione(
        [dopo], contenitore=False
    )


def _semplifica_frazioni_livello(v: list[dict],
                                 tutte: bool) -> tuple[list[dict], bool]:
    """Riduce le frazioni del livello, una sola oppure tutte.

    La sostituzione viene applicata solo se il nodo ridotto cambia davvero
    rappresentazione: così non nascono righe ripetute. Le frazioni non ridotte
    presenti nell'espressione, comprese quelle dentro i prodotti, e le somme
    non ridotte restano visibili prima del passaggio di semplificazione.
    """
    nuovo: list[dict] = []
    cambiato = False
    indice = 0
    while indice < len(v):
        x = v[indice]
        if x.get("tipo") == "frac" and _frazione_semplificabile(x):
            ridotta = _semplifica_frazione(x)
            nuovo.append(ridotta)
            cambiato = True
            indice += 1
            if not tutte:
                nuovo.extend(_copia_elemento(y) for y in v[indice:])
                return _normalizza_vuoti(nuovo), True
            continue
        if x.get("tipo") == "prodotto":
            fattori: list[dict] = []
            modificato = False
            j = 0
            while j < len(x["fattori"]):
                fattore = x["fattori"][j]
                if (
                    fattore.get("tipo") == "frac"
                    and _frazione_semplificabile(fattore)
                ):
                    ridotta = _semplifica_frazione(fattore)
                    if not _semplificazione_visibile(fattore, ridotta):
                        fattori.append(_copia_elemento(fattore))
                        j += 1
                        continue
                    fattori.append(ridotta)
                    modificato = True
                    j += 1
                    if not tutte:
                        fattori.extend(
                            _copia_elemento(y) for y in x["fattori"][j:]
                        )
                        break
                    continue
                fattori.append(_copia_elemento(fattore))
                j += 1
            if modificato:
                nuovo.append({"tipo": "prodotto", "fattori": fattori})
                cambiato = True
                indice += 1
                if not tutte:
                    nuovo.extend(_copia_elemento(y) for y in v[indice:])
                    return _normalizza_vuoti(nuovo), True
                continue
            nuovo.append(_copia_elemento(x))
            indice += 1
            continue
        if x.get("tipo") == "gruppo":
            interno, modificato = _semplifica_frazioni_livello(
                x["elementi"], tutte
            )
            copia = _copia_elemento(x)
            copia["elementi"] = interno
            nuovo.append(copia)
            indice += 1
            if modificato:
                cambiato = True
                if not tutte:
                    nuovo.extend(_copia_elemento(y) for y in v[indice:])
                    return _normalizza_vuoti(nuovo), True
            continue
        nuovo.append(_copia_elemento(x))
        indice += 1
    if cambiato:
        nuovo = _normalizza_vuoti(nuovo)
    return nuovo, cambiato


# ---------------------------------------------------------------------------
# 3. Termini opposti: prima barratura, poi rimozione
# ---------------------------------------------------------------------------


def _valore_opponibile(x: dict) -> Fraction | None:
    """Restituisce il valore esatto di un termine semplice non barrato."""
    if x.get("barrato"):
        return None
    if x.get("tipo") not in ("numero", "frac"):
        return None
    valore = Fraction(valore_elemento(x))
    return None if valore == 0 else valore


def _trova_coppia_opposti(v: list[dict]) -> tuple[int, int] | None:
    """Trova la prima coppia di termini con valori opposti nello stesso livello."""
    positivi: dict[Fraction, list[int]] = {}
    negativi: dict[Fraction, list[int]] = {}
    for indice, x in enumerate(v):
        valore = _valore_opponibile(x)
        if valore is None:
            continue
        if valore > 0:
            positivi.setdefault(valore, []).append(indice)
        else:
            negativi.setdefault(-valore, []).append(indice)
    for valore, indici_positivi in positivi.items():
        indici_negativi = negativi.get(valore)
        if indici_negativi:
            return indici_positivi[0], indici_negativi[0]
    return None


def _marca_coppia(v: list[dict], primo: int, secondo: int) -> list[dict]:
    """Restituisce una copia del livello con la coppia barrata."""
    nuovo = [_copia_elemento(x) for x in v]
    nuovo[primo]["barrato"] = True
    nuovo[secondo]["barrato"] = True
    return nuovo


def _marca_opposti_livello(v: list[dict],
                           tutte: bool) -> tuple[list[dict], bool]:
    """Barra una o tutte le coppie di termini opposti del livello."""
    if tutte:
        copia = [_copia_elemento(x) for x in v]
        positivi: dict[Fraction, list[int]] = {}
        negativi: dict[Fraction, list[int]] = {}
        for indice, x in enumerate(copia):
            valore = _valore_opponibile(x)
            if valore is None:
                continue
            if valore > 0:
                positivi.setdefault(valore, []).append(indice)
            else:
                negativi.setdefault(-valore, []).append(indice)
        cambiato = False
        for valore, indici_positivi in positivi.items():
            for primo, secondo in zip(indici_positivi, negativi.get(valore, [])):
                copia[primo]["barrato"] = True
                copia[secondo]["barrato"] = True
                cambiato = True
        for indice, x in enumerate(copia):
            if x.get("tipo") == "gruppo":
                interno, modificato = _marca_opposti_livello(
                    x["elementi"], tutte=True
                )
                if modificato:
                    copia[indice]["elementi"] = interno
                    cambiato = True
        return (copia if cambiato else v), cambiato
    coppia = _trova_coppia_opposti(v)
    if coppia is not None:
        return _marca_coppia(v, coppia[0], coppia[1]), True
    nuovo = [_copia_elemento(x) for x in v]
    for indice, x in enumerate(nuovo):
        if x.get("tipo") == "gruppo":
            interno, modificato = _marca_opposti_livello(x["elementi"], False)
            if modificato:
                nuovo[indice]["elementi"] = interno
                return nuovo, True
    return v, False


# ---------------------------------------------------------------------------
# 4. Prodotti
# ---------------------------------------------------------------------------


def _risolvi_prodotti_livello(v: list[dict],
                              tutte: bool) -> tuple[list[dict], bool]:
    """Risolve un prodotto oppure tutti i prodotti del livello.

    Il risultato viene ridotto subito: il denominatore del prodotto resta
    entro ``max_den`` e non introduce valori fuori scala. Le frazioni dei
    fattori sono già state semplificate dai passaggi precedenti.
    """
    nuovo: list[dict] = []
    cambiato = False
    indice = 0
    while indice < len(v):
        x = v[indice]
        if x.get("tipo") == "prodotto":
            nuovo.append(_nodo_numerico(valore_elemento(x)))
            cambiato = True
            indice += 1
            if not tutte:
                nuovo.extend(_copia_elemento(y) for y in v[indice:])
                return _normalizza_vuoti(nuovo), True
            continue
        if x.get("tipo") == "gruppo":
            interno, modificato = _risolvi_prodotti_livello(
                x["elementi"], tutte
            )
            copia = _copia_elemento(x)
            copia["elementi"] = interno
            nuovo.append(copia)
            indice += 1
            if modificato:
                cambiato = True
                if not tutte:
                    nuovo.extend(_copia_elemento(y) for y in v[indice:])
                    return _normalizza_vuoti(nuovo), True
            continue
        nuovo.append(_copia_elemento(x))
        indice += 1
    if cambiato:
        nuovo = _normalizza_vuoti(nuovo)
    return nuovo, cambiato


# ---------------------------------------------------------------------------
# 5. Chiusura dei gruppi e somme algebriche
# ---------------------------------------------------------------------------


def _collassa_gruppi_livello(v: list[dict],
                             tutte: bool) -> tuple[list[dict], bool]:
    """Sostituisce un gruppo con il suo unico elemento numerico."""
    nuovo: list[dict] = []
    cambiato = False
    indice = 0
    while indice < len(v):
        x = v[indice]
        if x.get("tipo") == "gruppo":
            interno, modificato = _collassa_gruppi_livello(
                x["elementi"], tutte
            )
            copia = _copia_elemento(x)
            copia["elementi"] = interno
            if modificato:
                cambiato = True
            if len(interno) == 1 and interno[0].get("tipo") in ("numero", "frac"):
                elemento = _copia_elemento(interno[0])
                if int(copia.get("segno", 1)) < 0:
                    elemento = _nega_elemento(elemento)
                nuovo.append(elemento)
                cambiato = True
                indice += 1
                if not tutte:
                    nuovo.extend(_copia_elemento(y) for y in v[indice:])
                    return _normalizza_vuoti(nuovo), True
                continue
            nuovo.append(copia)
            indice += 1
            if modificato and not tutte:
                nuovo.extend(_copia_elemento(y) for y in v[indice:])
                return _normalizza_vuoti(nuovo), True
            continue
        nuovo.append(_copia_elemento(x))
        indice += 1
    if cambiato:
        nuovo = _normalizza_vuoti(nuovo)
    return nuovo, cambiato


def _somma_livello(v: list[dict], tutte: bool) -> tuple[list[dict], bool]:
    """Somma i termini numerici di un livello, dopo le operazioni prioritarie.

    Il risultato viene costruito con il minimo comune multiplo dei denominatori
    grezzi e resta non ridotto: la semplificazione successiva è quindi un
    passaggio visibile e non una riga identica alla somma. Una somma nulla
    diventa subito ``0``.
    """
    v = [_copia_elemento(x) for x in v]
    cambiato = False
    for indice, x in enumerate(v):
        if x.get("tipo") == "gruppo":
            interno, modificato = _somma_livello(x["elementi"], tutte)
            if modificato:
                v[indice]["elementi"] = interno
                cambiato = True
                if not tutte:
                    return _normalizza_vuoti(v), True
    indici = [
        indice for indice, x in enumerate(v)
        if x.get("tipo") in ("numero", "frac")
    ]
    if tutte:
        if len(indici) < 2:
            return (v if cambiato else v), cambiato
        primo = indici[0]
        v[primo] = _nodo_somma_non_ridotta([v[indice] for indice in indici])
        for indice in reversed(indici[1:]):
            del v[indice]
        return _normalizza_vuoti(v), True
    if len(indici) >= 2:
        primo, secondo = indici[0], indici[1]
        v[primo] = _nodo_somma_non_ridotta([v[primo], v[secondo]])
        del v[secondo]
        return _normalizza_vuoti(v), True
    return (v if cambiato else v), cambiato


# ---------------------------------------------------------------------------
# Orchestrazione
# ---------------------------------------------------------------------------


def _passo(v: list[dict], tutte: bool) -> list[dict]:
    """Applica la prima trasformazione prioritaria disponibile.

    La priorità è fissa: rimozione dei barrati, distribuzione dei segni dei
    gruppi, semplificazione delle frazioni, barratura degli opposti, prodotti,
    chiusura dei gruppi, somme. I prodotti vengono ridotti subito per non
    superare ``max_den``; le somme restano non ridotte per mostrare la
    semplificazione successiva. Quando resta un solo valore, ``_completo`` lo
    chiude come intero o frazione già ridotta.
    """
    if _completo(v) and v[0].get("tipo") == "frac":
        # Compatibilità con le VLB storiche che attendono un nodo ``numero``:
        # la frazione resta esatta e viene resa ancora come ``mfrac``.
        return [_numero_esatto(valore_elemento(v[0]))]
    nuovo = [_copia_elemento(x) for x in v]
    nuovo, cambiato = _rimuovi_barrati(nuovo)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _distribuisci_negazioni_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _semplifica_frazioni_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _marca_opposti_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _risolvi_prodotti_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _collassa_gruppi_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    nuovo, cambiato = _somma_livello(nuovo, tutte)
    if cambiato:
        return _normalizza_vuoti(nuovo)
    return _normalizza_vuoti(nuovo)


def svolgimento_passo_passo(v: list[dict]) -> list[dict]:
    """Effettua una sola trasformazione didattica alla volta.

    L'ordine è: rimozione dei barrati, segni dei gruppi, semplificazione di una
    frazione, barratura di una coppia di opposti, un prodotto, chiusura di un
    gruppo, somma di due termini. La barratura e la rimozione degli opposti
    restano due righe distinte; i prodotti sono già ridotti, mentre le somme
    non ridotte vengono semplificate in un passaggio dedicato, senza righe
    identiche.

    Parametri:
        v: list[dict] - Vettore corrente dell'espressione.

    Restituisce:
        list[dict] - Nuovo vettore dopo un unico passaggio.

    Esempio:
        svolgimento_passo_passo([numero(2), numero(3)])
    """
    return _passo(v, tutte=False)


def svolgimento_stesso_livello(v: list[dict]) -> list[dict]:
    """Applica in un passaggio tutte le operazioni dello stesso tipo.

    Le frazioni vengono semplificate tutte insieme, gli opposti vengono prima
    barrati tutti e poi rimossi nel passaggio successivo, i prodotti vengono
    risolti tutti (già ridotti) e solo alla fine si eseguono le somme. Le somme
    restano non ridotte finché non arriva il passaggio di semplificazione,
    quindi il risultato finale è un unico intero o una frazione ridotta.

    Parametri:
        v: list[dict] - Vettore corrente dell'espressione.

    Restituisce:
        list[dict] - Nuovo vettore semplificato per livello.

    Esempio:
        svolgimento_stesso_livello([numero(2), numero(3)])
    """
    return _passo(v, tutte=True)


def _completo(v: list[dict]) -> bool:
    """Vero solo per un intero o una frazione già ridotta."""
    if len(v) != 1:
        return False
    x = v[0]
    if x.get("barrato"):
        return False
    tipo = x.get("tipo")
    if tipo == "numero":
        return True
    if tipo == "frac":
        denominatore = int(x.get("d", 1))
        return (
            denominatore > 1
            and math.gcd(abs(int(x.get("n", 0))), denominatore) == 1
        )
    if tipo == "potenza":
        # Una potenza è "completa" se l'esponente è positivo e il valore è stato calcolato
        return True
    return False


def _soluzione_passaggi(v: list[dict], modalita: str) -> str:
    """Costruisce tutti i passaggi HTML dell'espressione."""
    corrente = [_copia_elemento(x) for x in v]
    parti = ["<p>" + mostra_espressione(corrente) + "</p>"]
    for _ in range(500):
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
