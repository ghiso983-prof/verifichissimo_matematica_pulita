"""Generatori casuali atomici e costruzione delle espressioni intere e frazionarie."""

from __future__ import annotations

import math
import random
from fractions import Fraction

from .calcoli import (
    _copia_elemento,
    calcolo_totale,
    frazione_nodo,
    gruppo,
    numero,
    prodotto,
    valore_elemento,
)
from .visualizzazione import mn, mat, riga, mostra_espressione


# Primi di base usati per costruire denominatori didattici: potenze e prodotti
# di due primi. Il limite effettivo resta sempre ``max_den``.
PRIMI_DENOMINATORI = (2, 3, 5, 7)


def _denominatore_ridotto(valore: int | Fraction) -> int:
    """Restituisce il denominatore ridotto di un intero o di una ``Fraction``."""
    if isinstance(valore, Fraction):
        return int(valore.denominator)
    if isinstance(valore, bool) or not isinstance(valore, int):
        raise TypeError("Il valore deve essere un intero o una Fraction.")
    return 1


def _denominatore_termine(elemento: dict) -> int:
    """Denominatore ridotto di un nodo numerico, frazionario o prodotto.

    Per una frazione non ridotta usa il rapporto ``d / gcd(n, d)``: è il
    denominatore che comparirà dopo la semplificazione e quindi l'unico che
    deve essere contabilizzato nell'MCM dell'espressione. Per un prodotto usa
    il denominatore ridotto del valore esatto: la semplificazione incrociata
    tra i fattori può abbassarlo e non deve essere ignorata.
    """
    tipo = elemento.get("tipo")
    if tipo == "numero":
        return _denominatore_ridotto(elemento.get("valore", 0))
    if tipo == "frac":
        numeratore = abs(int(elemento.get("n", 0)))
        denominatore = int(elemento.get("d", 1))
        if denominatore <= 1:
            return 1
        return denominatore // math.gcd(numeratore, denominatore)
    if tipo == "prodotto":
        valore = Fraction(1)
        for fattore in elemento["fattori"]:
            valore *= Fraction(valore_elemento(fattore))
        return int(valore.denominator)
    raise ValueError("Nodo non valido per il calcolo del denominatore ridotto.")


def _mcm_reale(vec: list[dict], mcm_corrente: int = 1) -> int:
    """Aggiorna ``mcm_corrente`` con i denominatori ridotti di una sequenza."""
    risultato = int(mcm_corrente)
    for elemento in vec:
        if elemento.get("tipo") == "gruppo":
            risultato = _mcm_reale(elemento["elementi"], risultato)
        else:
            risultato = math.lcm(risultato, _denominatore_termine(elemento))
    return risultato


def denominatori_ammessi(max_den: int = 60) -> list[int]:
    """Restituisce i denominatori generabili entro il limite indicato.

    I denominatori sono potenze di un primo oppure prodotti di due primi
    distinti, costruiti sui primi di base ``2, 3, 5, 7``. Il valore ``1`` non
    compare: le frazioni generate restano frazioni proprie o improprie, non
    interi camuffati. Un denominatore composto è ammesso solo se il suo MCM con
    l'altro fattore resta entro ``max_den``: il vincolo è quindi coerente con
    quello applicato a ``genera_denominatore`` e con l'MCM dell'espressione.

    Parametri:
        max_den: int - Denominatore massimo consentito.

    Restituisce:
        list[int] - Denominatori ammessi, ordinati e senza duplicati.

    Esempio:
        denominatori_ammessi(12) restituisce [2, 3, 4, 5, 6, 7, 8, 9, 10, 12]
    """
    if isinstance(max_den, bool) or not isinstance(max_den, int) or max_den <= 0:
        raise ValueError("max_den deve essere un intero positivo.")
    candidati: set[int] = set()
    for primo in PRIMI_DENOMINATORI:
        potenza = primo
        while potenza <= max_den:
            candidati.add(potenza)
            potenza *= primo
    for indice, primo in enumerate(PRIMI_DENOMINATORI):
        for secondo in PRIMI_DENOMINATORI[indice + 1:]:
            if math.lcm(primo, secondo) <= max_den:
                candidati.add(primo * secondo)
    if not candidati:
        raise ValueError("max_den è troppo piccolo per generare un denominatore.")
    return sorted(candidati)


def genera_denominatore(max_den: int = 60, mcm_corrente: int = 1,
                        includi_interi: bool = False) -> int:
    """Estrae un denominatore ammesso rispettando il minimo comune multiplo.

    Il denominatore estratto è già il denominatore ridotto del termine. La
    compatibilità usa ``math.lcm(mcm_corrente, denominatore)`` e non il
    semplice prodotto dei fattori, così anche i denominatori composti restano
    entro ``max_den`` e non producono espressioni fuori scala.

    Parametri:
        max_den: int - Denominatore massimo consentito.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        includi_interi: bool - Se vero ammette anche il denominatore ``1``.

    Restituisce:
        int - Denominatore casuale compatibile con i limiti.

    Esempio:
        genera_denominatore(20, mcm_corrente=4)
    """
    if isinstance(mcm_corrente, bool) or not isinstance(mcm_corrente, int) or mcm_corrente <= 0:
        raise ValueError("mcm_corrente deve essere un intero positivo.")
    if isinstance(max_den, bool) or not isinstance(max_den, int) or max_den <= 0:
        raise ValueError("max_den deve essere un intero positivo.")
    if max_den == 1:
        if includi_interi and mcm_corrente == 1:
            return 1
        raise ValueError("max_den è troppo piccolo per generare un denominatore.")
    if mcm_corrente > max_den:
        raise ValueError(
            "Nessun denominatore compatibile: l'MCM corrente supera max_den."
        )
    candidati = denominatori_ammessi(max_den)
    if includi_interi:
        candidati = [1] + candidati
    compatibili = [
        denominatore
        for denominatore in candidati
        if math.lcm(mcm_corrente, denominatore) <= max_den
    ]
    if not compatibili:
        raise ValueError(
            "Nessun denominatore compatibile con max_den e l'MCM corrente "
            f"(max_den={max_den}, mcm={mcm_corrente})."
        )
    return random.choice(compatibili)


def genera_frazione(max_den: int = 60, min_num: int = -9, max_num: int = 9,
                    escludi_zero: bool = True, includi_interi: bool = False,
                    mcm_corrente: int = 1) -> dict:
    """Genera un nodo frazione non ridotto con denominatori controllati.

    Il numeratore viene estratto con ``casuale_intero`` nell'intervallo
    richiesto e non può annullare la frazione trasformandola in un intero.
    Il denominatore proviene da ``genera_denominatore``: è una potenza di un
    primo oppure il prodotto di due primi, entro ``max_den``. Il nodo conserva
    numeratore e denominatore originali, così la semplificazione può essere
    mostrata come passaggio separato.

    Il vincolo di scala usa il denominatore ridotto ``d / gcd(n, d)``: è quello
    che resterà dopo la semplificazione e che deve rispettare sia ``max_den``
    sia ``math.lcm(mcm_corrente, denominatore)``. Il numeratore ridotto non può
    superare il denominatore ridotto per ``max_den``, così anche con
    ``max_den`` piccolo il risultato resta leggibile.

    Parametri:
        max_den: int - Denominatore massimo consentito.
        min_num: int - Numeratore minimo incluso.
        max_num: int - Numeratore massimo incluso.
        escludi_zero: bool - Se vero, evita il numeratore nullo.
        includi_interi: bool - Se vero, ammette anche denominatori unitari.
        mcm_corrente: int - MCM già raggiunto dall'espressione.

    Restituisce:
        dict - Nodo ``numero`` oppure ``frac`` pronto per un'espressione.

    Esempio:
        genera_frazione(max_den=20) restituisce un nodo con ``n``, ``d`` e ``segno``.
    """
    if isinstance(min_num, bool) or not isinstance(min_num, int):
        raise ValueError("min_num deve essere un intero.")
    if isinstance(max_num, bool) or not isinstance(max_num, int):
        raise ValueError("max_num deve essere un intero.")
    if min_num > max_num:
        raise ValueError("Intervallo dei numeratori non valido.")
    for _ in range(600):
        denominatore = genera_denominatore(max_den, mcm_corrente, includi_interi)
        numeratore = casuale_intero(min_num, max_num, escludi_zero)
        if denominatore == 1:
            if includi_interi:
                return numero(numeratore)
            continue
        if numeratore % denominatore == 0:
            continue
        ridotto = denominatore // math.gcd(abs(numeratore), denominatore)
        if ridotto > max_den:
            continue
        if math.lcm(mcm_corrente, ridotto) > max_den:
            continue
        if abs(numeratore) // math.gcd(abs(numeratore), denominatore) > max_den:
            continue
        return frazione_nodo(numeratore, denominatore)
    raise ValueError("Nessuna frazione compatibile con i limiti richiesti.")


def genera_prodotto_frazioni(max_den: int = 60, min_num: int = -9,
                             max_num: int = 9, escludi_zero: bool = True,
                             includi_interi: bool = False,
                             mcm_corrente: int = 1) -> dict:
    """Genera il prodotto di due frazioni con denominatori controllati.

    Entrambi i fattori rispettano ``max_den``. Il prodotto viene calcolato in
    modo esatto con ``Fraction`` e accettato solo se il denominatore ridotto
    del risultato e l'MCM complessivo restano entro ``max_den``. Inoltre il
    risultato non deve diventare un intero, salvo richiesta esplicita. Se i
    limiti non consentono due fattori frazionari non interi, uno dei fattori
    può essere un intero, così il prodotto resta comunque rappresentabile.

    Il controllo usa il denominatore ridotto del prodotto, non quelli grezzi
    dei due fattori: una semplificazione incrociata non deve essere scartata e
    l'MCM restituito al chiamante coincide sempre con quello che comparirà
    nello svolgimento.

    Parametri:
        max_den: int - Limite per i denominatori dei fattori e del prodotto.
        min_num: int - Numeratore minimo dei fattori.
        max_num: int - Numeratore massimo dei fattori.
        escludi_zero: bool - Se vero, evita fattori e prodotti nulli.
        includi_interi: bool - Se vero, ammette un prodotto intero.
        mcm_corrente: int - MCM già raggiunto dall'espressione.

    Restituisce:
        dict - Nodo ``prodotto`` con due fattori numerici compatibili.

    Esempio:
        genera_prodotto_frazioni(max_den=20) restituisce un nodo ``prodotto``.
    """
    if isinstance(mcm_corrente, bool) or not isinstance(mcm_corrente, int) or mcm_corrente <= 0:
        raise ValueError("mcm_corrente deve essere un intero positivo.")
    if isinstance(max_den, bool) or not isinstance(max_den, int) or max_den <= 0:
        raise ValueError("max_den deve essere un intero positivo.")
    if mcm_corrente > max_den:
        raise ValueError(
            "Nessun prodotto compatibile: l'MCM corrente supera max_den."
        )
    candidati = denominatori_ammessi(max_den) if max_den > 1 else []
    denominatore_utile = any(
        math.lcm(mcm_corrente, denominatore) <= max_den
        for denominatore in candidati
        if denominatore > 1
    )
    if not denominatore_utile and not includi_interi:
        raise ValueError(
            "Nessun prodotto frazionario compatibile con max_den e l'MCM corrente."
        )
    # Con max_den=2 ogni frazione ha denominatore 2 e numeratore dispari, quindi
    # due fattori frazionari darebbero denominatore 4: serve subito un intero.
    if max_den == 2 or not denominatore_utile:
        passate = ((600, True),)
    else:
        passate = ((3000, False), (600, True))
    for tentativi, fattori_interi in passate:
        for _ in range(tentativi):
            primo = genera_frazione(
                max_den=max_den,
                min_num=min_num,
                max_num=max_num,
                escludi_zero=escludi_zero,
                includi_interi=fattori_interi,
            )
            secondo = genera_frazione(
                max_den=max_den,
                min_num=min_num,
                max_num=max_num,
                escludi_zero=escludi_zero,
                includi_interi=fattori_interi,
            )
            valore = Fraction(valore_elemento(primo)) * Fraction(valore_elemento(secondo))
            if escludi_zero and valore == 0:
                continue
            if valore.denominator == 1 and not includi_interi:
                continue
            if valore.denominator > max_den:
                continue
            if math.lcm(mcm_corrente, valore.denominator) > max_den:
                continue
            return prodotto(primo, secondo)
    raise ValueError(
        "Nessun prodotto di frazioni con denominatore controllato rispetta i limiti."
    )


def casuale_intero(minimo: int = -10, massimo: int = 10,
                   escludi_zero: bool = True) -> int:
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
        if not candidati:
            raise ValueError("Nessun intero disponibile nell'intervallo richiesto.")
        return random.choice(candidati)
    return random.randint(minimo, massimo)


def genera_intero(minimo: int = -10, massimo: int = 10,
                  escludi_zero: bool = True) -> dict:
    """Genera un nodo numero intero casuale.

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
                           escludi_zero: bool = True) -> dict:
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


def _genera_coppia_opposti(nmin: int, nmax: int, tipo_numero: str,
                           max_den: int,
                           mcm_corrente: int = 1) -> tuple[list[dict], int]:
    """Genera due termini opposti (+x e -x) per lo stesso livello di somma.

    La coppia riusa la stessa rappresentazione del termine ``x`` e ne inverte
    soltanto il segno, così il valore esatto resta ``x + (-x) = 0`` sia per gli
    interi sia per le frazioni. La coppia non è mai nulla, quindi non può
    produrre ``0`` e ``-0``. In modalità frazioni il denominatore ridotto di
    ``x`` viene scelto compatibilmente con ``max_den`` e con l'MCM corrente,
    così la barratura resta possibile anche con limiti stretti.

    Parametri:
        nmin: int - Limite inferiore dei termini casuali.
        nmax: int - Limite superiore dei termini casuali.
        tipo_numero: str - Tipo dei termini: ``interi`` oppure ``frazioni``.
        max_den: int - Denominatore massimo per la modalità frazioni.
        mcm_corrente: int - MCM già raggiunto dall'espressione.

    Restituisce:
        tuple[list[dict], int] - I due nodi opposti e l'MCM aggiornato.

    Esempio:
        _genera_coppia_opposti(-9, 9, "frazioni", 60)
    """
    if nmin == 0 and nmax == 0:
        raise ValueError(
            "La coppia di termini opposti richiede almeno un valore non nullo."
        )
    if tipo_numero == "interi":
        valore = casuale_intero(nmin, nmax, True)
        return [numero(valore), numero(-valore)], mcm_corrente
    if tipo_numero != "frazioni":
        raise ValueError("Il tipo di numero deve essere 'interi' o 'frazioni'.")
    nodo = genera_frazione(
        max_den=max_den,
        min_num=nmin,
        max_num=nmax,
        escludi_zero=True,
        mcm_corrente=mcm_corrente,
    )
    valore = Fraction(valore_elemento(nodo))
    if valore == 0:
        raise ValueError("La coppia di termini opposti non può essere nulla.")
    nuovo_mcm = math.lcm(mcm_corrente, valore.denominator)
    if valore.denominator > max_den or nuovo_mcm > max_den:
        raise ValueError(
            "La coppia di termini opposti non rispetta max_den o l'MCM corrente."
        )
    opposto = _copia_elemento(nodo)
    if opposto.get("tipo") == "numero":
        opposto["valore"] = -opposto["valore"]
    elif opposto.get("tipo") == "frac":
        opposto["segno"] = -int(opposto.get("segno", 1))
    else:
        raise ValueError("Nodo non valido per una coppia di termini opposti.")
    return [nodo, opposto], nuovo_mcm


def _genera_espressione_frazioni(nmin: int, nmax: int, numero_numeri: int,
                                 numeri_moltiplicati: int, escludi_zero: bool,
                                 max_den: int,
                                 risultato: int | Fraction | None,
                                 coppia_opposti: bool = False) -> list[dict]:
    """Costruisce un'espressione di frazioni senza il termine mancante intero.

    Con ``coppia_opposti`` riserva due posti della somma a una coppia ``+x`` e
    ``-x`` con lo stesso denominatore. La coppia vale zero, quindi il termine
    mancante e il risultato finale restano invariati, mentre l'MCM continua a
    rispettare ``max_den``.

    Tutti i conteggi usano i denominatori ridotti: un termine non ridotto come
    ``6/4`` vale già ``3/2`` per l'MCM e non deve allargare la scala. Il
    numeratore del termine mancante viene ricavato con ``Fraction`` e accettato
    solo se il suo numeratore ridotto rispetta sia l'intervallo dei numeratori
    sia ``max_den``; il risultato finale viene ricontrollato con ``_mcm_reale``
    prima della restituzione. I tentativi sono limitati, quindi con ``max_den``
    molto piccolo si ottiene ``ValueError`` invece di un ciclo infinito.

    Parametri:
        nmin: int - Limite inferiore dei numeratori (limitato all'intervallo
            didattico ``-9..9`` insieme a ``nmax``).
        nmax: int - Limite superiore dei numeratori.
        numero_numeri: int - Numero complessivo dei termini.
        numeri_moltiplicati: int - Numero dei prodotti nell'espressione.
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        max_den: int - Denominatore massimo consentito.
        risultato: int | Fraction | None - Risultato desiderato, se impostato.
        coppia_opposti: bool - Se vero, aggiunge due termini opposti allo
            stesso livello di somma.

    Restituisce:
        list[dict] - Elenco di nodi che forma l'espressione frazionaria.

    Esempio:
        _genera_espressione_frazioni(-9, 9, 4, 1, True, 60, None, True)
    """
    minimo = max(-9, min(9, nmin))
    massimo = min(9, max(-9, nmax))
    if minimo > massimo:
        minimo, massimo = -9, 9
    quantita_numeri = numero_numeri - numeri_moltiplicati
    if risultato is not None:
        quantita_numeri -= 1
    if coppia_opposti:
        quantita_numeri -= 2
    if quantita_numeri < 0:
        raise ValueError(
            "Numero di termini insufficiente per la coppia di opposti "
            "e il risultato richiesto."
        )
    if max_den < 2:
        raise ValueError(
            "max_den è troppo piccolo per generare un'espressione frazionaria."
        )
    if risultato is not None:
        residuo = Fraction(risultato).denominator
        for primo in PRIMI_DENOMINATORI:
            while residuo % primo == 0:
                residuo //= primo
        if residuo != 1:
            raise ValueError(
                "Il risultato richiesto non è realizzabile con i denominatori ammessi."
            )
    candidati = denominatori_ammessi(max_den)
    for _ in range(3000):
        termini: list[dict] = []
        mcm_corrente = 1
        valido = True
        for _ in range(numeri_moltiplicati):
            if not any(
                math.lcm(mcm_corrente, d) <= max_den for d in candidati
            ):
                valido = False
                break
            termine = genera_prodotto_frazioni(
                max_den=max_den,
                min_num=minimo,
                max_num=massimo,
                escludi_zero=escludi_zero,
                mcm_corrente=mcm_corrente,
            )
            termini.append(termine)
            mcm_corrente = math.lcm(
                mcm_corrente,
                Fraction(valore_elemento(termine)).denominator,
            )
        if not valido:
            continue
        for _ in range(quantita_numeri):
            if not any(
                math.lcm(mcm_corrente, d) <= max_den for d in candidati
            ):
                valido = False
                break
            termine = genera_frazione(
                max_den=max_den,
                min_num=minimo,
                max_num=massimo,
                escludi_zero=escludi_zero,
                mcm_corrente=mcm_corrente,
            )
            termini.append(termine)
            mcm_corrente = math.lcm(
                mcm_corrente,
                Fraction(valore_elemento(termine)).denominator,
            )
        if not valido:
            continue
        parziale = Fraction(calcolo_totale(termini))
        if risultato is None:
            if escludi_zero and parziale == 0:
                continue
        else:
            mancante = Fraction(risultato) - parziale
            if mancante == 0 and escludi_zero:
                continue
            if mancante.denominator > max_den:
                continue
            if abs(mancante.numerator) > max_den:
                continue
            if math.lcm(mcm_corrente, mancante.denominator) > max_den:
                continue
            if not (minimo <= mancante.numerator <= massimo):
                continue
            termini.append(numero(mancante))
            mcm_corrente = math.lcm(mcm_corrente, mancante.denominator)
        if coppia_opposti:
            try:
                coppia, mcm_corrente = _genera_coppia_opposti(
                    nmin=minimo,
                    nmax=massimo,
                    tipo_numero="frazioni",
                    max_den=max_den,
                    mcm_corrente=mcm_corrente,
                )
            except ValueError:
                continue
            termini.extend(coppia)
        if _mcm_reale(termini) > max_den:
            continue
        random.shuffle(termini)
        return termini
    raise ValueError("Nessuna espressione frazionaria valida per i limiti richiesti.")


def genera_espressione(rmin: int = -20, rmax: int = 20,
                       nmin: int = -10, nmax: int = 10,
                       numero_numeri: int = 4,
                       numeri_moltiplicati: int = 1,
                       escludi_zero: bool = True,
                       risultato: int | Fraction | None = None,
                       tipo_numero: str = "interi",
                       max_den: int = 60,
                       coppia_opposti: bool = False) -> list[dict]:
    """Genera una somma di interi o frazioni con risultati controllati.

    Con ``tipo_numero="interi"`` conserva il generatore storico basato sul
    termine mancante. Con ``tipo_numero="frazioni"`` usa ``genera_frazione`` e
    ``genera_prodotto_frazioni`` per i termini casuali; l'eventuale termine di
    chiusura richiesto da ``risultato`` è calcolato con ``Fraction``. Ogni
    denominatore rispetta ``max_den`` e l'MCM dell'espressione resta entro il
    limite.

    Con ``coppia_opposti=True`` due dei ``numero_numeri`` termini richiesti
    diventano ``+x`` e ``-x`` allo stesso livello di somma. La coppia è sempre
    non nulla e si annulla esattamente (``x + (-x) = 0``), quindi non altera il
    ``risultato`` finale e funziona allo stesso modo per interi e frazioni. Se i
    termini disponibili non bastano per la coppia e l'eventuale termine di
    chiusura, viene sollevato ``ValueError``.

    Parametri:
        rmin: int - Limite inferiore del risultato obiettivo intero.
        rmax: int - Limite superiore del risultato obiettivo intero.
        nmin: int - Limite inferiore dei termini casuali.
        nmax: int - Limite superiore dei termini casuali.
        numero_numeri: int - Numero complessivo dei termini.
        numeri_moltiplicati: int - Numero dei prodotti nell'espressione.
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        risultato: int | Fraction | None - Risultato desiderato, se impostato.
        tipo_numero: str - Tipo dei termini: ``interi`` oppure ``frazioni``.
        max_den: int - Denominatore massimo per la modalità frazioni.
        coppia_opposti: bool - Se vero, inserisce due termini opposti nello
            stesso livello di somma, senza modificarne il conteggio totale.

    Restituisce:
        list[dict] - Elenco di nodi che forma l'espressione.

    Esempio:
        genera_espressione(numero_numeri=4, numeri_moltiplicati=1,
                           coppia_opposti=True)
    """
    valori = (rmin, rmax, nmin, nmax, numero_numeri, numeri_moltiplicati)
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in valori):
        raise ValueError("I parametri della generazione devono essere interi.")
    if rmin > rmax or nmin > nmax:
        raise ValueError("Intervalli non validi.")
    if numero_numeri < 2 or numeri_moltiplicati < 0 or numeri_moltiplicati >= numero_numeri:
        raise ValueError("Numero di termini o di prodotti non valido.")
    if tipo_numero not in ("interi", "frazioni"):
        raise ValueError("Il tipo di numero deve essere 'interi' o 'frazioni'.")
    if isinstance(max_den, bool) or not isinstance(max_den, int) or max_den <= 0:
        raise ValueError("max_den deve essere un intero positivo.")
    if not isinstance(coppia_opposti, bool):
        raise ValueError("coppia_opposti deve essere un booleano.")
    if coppia_opposti and nmin == 0 and nmax == 0:
        raise ValueError(
            "La coppia di termini opposti richiede almeno un valore non nullo."
        )
    if risultato is not None:
        if isinstance(risultato, bool) or not isinstance(risultato, (int, Fraction)):
            raise ValueError("Il risultato deve essere un intero o una Fraction.")
        risultato_esatto = Fraction(risultato)
        if tipo_numero == "interi" and risultato_esatto.denominator != 1:
            raise ValueError("In modalità interi il risultato deve essere intero.")
        if tipo_numero == "frazioni" and risultato_esatto.denominator > max_den:
            raise ValueError("Il risultato richiesto supera max_den.")
    if tipo_numero == "frazioni":
        return _genera_espressione_frazioni(
            nmin=nmin,
            nmax=nmax,
            numero_numeri=numero_numeri,
            numeri_moltiplicati=numeri_moltiplicati,
            escludi_zero=escludi_zero,
            max_den=max_den,
            risultato=risultato,
            coppia_opposti=coppia_opposti,
        )
    obiettivo = (
        casuale_intero(rmin, rmax, escludi_zero)
        if risultato is None
        else int(risultato)
    )
    quantita_numeri = numero_numeri - numeri_moltiplicati - 1
    if coppia_opposti:
        quantita_numeri -= 2
    if quantita_numeri < 0:
        raise ValueError(
            "Numero di termini insufficiente per la coppia di opposti."
        )
    for _ in range(6000):
        termini = []
        parziale = 0
        for _ in range(numeri_moltiplicati):
            p = genera_prodotto_interi(nmin, nmax, escludi_zero)
            termini.append(p)
            parziale += valore_elemento(p)
        for _ in range(quantita_numeri):
            n = genera_intero(nmin, nmax, escludi_zero)
            termini.append(n)
            parziale += n["valore"]
        if coppia_opposti:
            coppia, _ = _genera_coppia_opposti(
                nmin=nmin,
                nmax=nmax,
                tipo_numero="interi",
                max_den=max_den,
            )
            termini.extend(coppia)
        mancante = obiettivo - parziale
        if (
            (not escludi_zero or mancante != 0)
            and nmin <= mancante <= nmax
        ):
            termini.append(numero(mancante))
            random.shuffle(termini)
            return termini
    raise ValueError("Nessuna combinazione valida per il risultato richiesto.")


def genera_annidata(escludi_zero: bool = True, tipo_numero: str = "interi",
                    max_den: int = 60) -> list[dict]:
    """Genera un'espressione con una parentesi interna valida.

    In modalità frazioni la parentesi contiene una nuova espressione
    frazionaria casuale, sempre con denominatori entro ``max_den``. Dopo
    l'inserimento del gruppo vengono controllati sia il denominatore del
    valore totale sia l'MCM ridotto dell'intera espressione: una parentesi
    interna non può quindi alzare la scala oltre il limite.

    Parametri:
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        tipo_numero: str - Tipo dei termini: ``interi`` oppure ``frazioni``.
        max_den: int - Denominatore massimo per la modalità frazioni.

    Restituisce:
        list[dict] - Espressione annidata pronta per lo svolgimento.

    Esempio:
        genera_annidata()
    """
    if tipo_numero not in ("interi", "frazioni"):
        raise ValueError("Il tipo di numero deve essere 'interi' o 'frazioni'.")
    if tipo_numero == "frazioni":
        for _ in range(120):
            esterna = genera_espressione(
                tipo_numero="frazioni",
                max_den=max_den,
                escludi_zero=escludi_zero,
            )
            indici = [
                i for i, x in enumerate(esterna)
                if x.get("tipo") in ("numero", "frac")
            ]
            random.shuffle(indici)
            for indice in indici:
                try:
                    interna = genera_espressione(
                        nmin=-9,
                        nmax=9,
                        numero_numeri=3,
                        numeri_moltiplicati=1,
                        escludi_zero=escludi_zero,
                        tipo_numero="frazioni",
                        max_den=max_den,
                    )
                except ValueError:
                    continue
                valore_interno = calcolo_totale(interna)
                if escludi_zero and valore_interno == 0:
                    continue
                termine_originale = esterna[indice]
                esterna[indice] = gruppo(interna)
                valore_totale = Fraction(calcolo_totale(esterna))
                if (
                    valore_totale.denominator <= max_den
                    and _mcm_reale(esterna) <= max_den
                    and (not escludi_zero or valore_totale != 0)
                ):
                    return esterna
                esterna[indice] = termine_originale
        raise ValueError("Non è stato possibile generare una parentesi frazionaria valida.")
    for _ in range(120):
        esterna = genera_espressione(escludi_zero=escludi_zero)
        indici = [i for i, x in enumerate(esterna) if x["tipo"] == "numero"]
        random.shuffle(indici)
        for i in indici:
            obiettivo = esterna[i]["valore"]
            try:
                interna = genera_espressione(
                    nmin=-10, nmax=10,
                    numero_numeri=3, numeri_moltiplicati=1,
                    escludi_zero=escludi_zero,
                    risultato=obiettivo,
                )
            except ValueError:
                continue
            esterna[i] = gruppo(interna)
            return esterna
    raise ValueError("Non è stato possibile generare una parentesi valida.")


def shuffle_espressione(vettore: list[dict], ricorsivo: bool = True,
                        mescola_prodotti: bool = True) -> list[dict]:
    """Restituisce una copia dell'espressione con ordine casuale dei termini.

    I termini principali vengono mescolati, così come gli elementi dei nodi
    ``gruppo`` e, se richiesto, i fattori dei nodi ``prodotto``. Ogni nodo
    viene copiato per non modificare l'originale.

    Parametri:
        vettore: list[dict] - Sequenza di nodi da mescolare.
        ricorsivo: bool - Se vero, mescola anche i nodi annidati.
        mescola_prodotti: bool - Se vero, mescola i fattori dei prodotti.

    Restituisce:
        list[dict] - Nuova sequenza con gli stessi valori ma ordine casuale.

    Esempio:
        shuffle_espressione([numero(2), numero(3)], ricorsivo=False)
    """

    def _mescola_nodo(elemento: dict) -> dict:
        copia = _copia_elemento(elemento)
        if copia["tipo"] == "gruppo":
            if ricorsivo:
                copia["elementi"] = [
                    _mescola_nodo(figlio) for figlio in copia["elementi"]
                ]
            random.shuffle(copia["elementi"])
        elif copia["tipo"] == "prodotto" and mescola_prodotti:
            if ricorsivo:
                copia["fattori"] = [
                    _mescola_nodo(figlio) for figlio in copia["fattori"]
                ]
            random.shuffle(copia["fattori"])
        return copia

    nodi = [_mescola_nodo(elemento) for elemento in vettore]
    random.shuffle(nodi)
    return nodi


def crea_esercizio(annidata: bool = False, modalita: str = "totale",
                   tipo_numero: str = "interi", mescola: bool = False,
                   max_den: int = 60) -> list[str]:
    """Crea testo, svolgimento e risultato per un esercizio.

    Parametri:
        annidata: bool - Se vero genera un'espressione con parentesi.
        modalita: str - Una tra ``totale``, ``livelli`` o ``passo``.
        tipo_numero: str - Tipo dei termini: ``interi`` oppure ``frazioni``.
        mescola: bool - Se vero mescola ricorsivamente i termini generati.
        max_den: int - Denominatore massimo per la modalità frazioni.

    Restituisce:
        list[str] - Lista con testo, soluzione e risultato testuale.

    Esempio:
        crea_esercizio(False, "totale")
    """
    if modalita not in ("totale", "livelli", "passo"):
        raise ValueError("Modalità di svolgimento non riconosciuta.")
    if tipo_numero not in ("interi", "frazioni"):
        raise ValueError("Il tipo di numero deve essere 'interi' o 'frazioni'.")
    from .svolgimento import _soluzione_passaggi
    vettore = (
        genera_annidata(
            tipo_numero=tipo_numero,
            max_den=max_den,
        )
        if annidata
        else genera_espressione(
            tipo_numero=tipo_numero,
            max_den=max_den,
        )
    )
    if mescola:
        vettore = shuffle_espressione(vettore)
    risultato = calcolo_totale(vettore)
    testo = "<p>Calcola: " + mostra_espressione(vettore) + "</p>"
    if modalita == "totale":
        soluzione = "<p>Risultato: " + mat(riga(mn(risultato))) + "</p>"
    else:
        soluzione = _soluzione_passaggi(vettore, modalita)
        soluzione += "<p>Risultato: " + mat(riga(mn(risultato))) + "</p>"
    return [testo, soluzione, str(risultato)]
