"""Generatori casuali atomici e costruzione delle espressioni."""

import math
import random
from fractions import Fraction

from .calcoli import (
    _copia_elemento,
    calcolo_totale,
    frac,
    gruppo,
    numero,
    prodotto,
    valore_elemento,
)
from .visualizzazione import mn, mo, mat, riga, mostra_espressione


ROSE_FAMIGLIE_DENOMINATORI = {
    "2_3": (2, 3, 4, 6, 8, 9, 12, 18),
    "2_5": (2, 4, 5, 8, 10, 20),
    "3_5": (3, 5, 9, 15, 25),
    "2_7": (2, 4, 7, 8, 14),
    "3_7": (3, 6, 7, 9, 14, 21),
}


def _scegli_rosa(rosa: tuple[int, ...] | None) -> tuple[int, ...]:
    if rosa is None:
        return random.choice(tuple(ROSE_FAMIGLIE_DENOMINATORI.values()))
    if not rosa or any(not isinstance(d, int) or isinstance(d, bool) or d <= 0
                       for d in rosa):
        raise ValueError("La rosa deve contenere denominatori interi positivi.")
    return rosa


def casuale_frazione(
    rosa: tuple[int, ...] | None = None,
    mcm_corrente: int = 1,
    max_mcm: int = 60,
    min_num: int = -9,
    max_num: int = 9,
    escludi_zero: bool = True,
    includi_interi: bool = False,
) -> frac:
    """Estrae una frazione casuale compatibile con una rosa di denominatori.

    Se la rosa non è indicata, ne seleziona casualmente una tra le famiglie
    tematiche disponibili. Il denominatore scelto mantiene il minimo comune
    multiplo entro ``max_mcm``; il numeratore rispetta l'intervallo e non è
    multiplo del denominatore quando quest'ultimo è maggiore di uno.

    Parametri:
        rosa: tuple[int, ...] | None - Denominatori ammessi, oppure rosa casuale.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        max_mcm: int - MCM massimo consentito.
        min_num: int - Numeratore minimo incluso.
        max_num: int - Numeratore massimo incluso.
        escludi_zero: bool - Se vero, esclude il numeratore nullo.
        includi_interi: bool - Se vero, ammette anche il denominatore uno.

    Restituisce:
        frac - Frazione casuale non necessariamente ridotta.

    Esempio:
        casuale_frazione((2, 3), max_mcm=12)
    """
    if min_num > max_num:
        raise ValueError("Intervallo dei numeratori non valido.")
    if mcm_corrente <= 0 or max_mcm <= 0:
        raise ValueError("I valori dell'MCM devono essere interi positivi.")
    denominatori = tuple(d for d in _scegli_rosa(rosa) if d != 1)
    if includi_interi:
        denominatori = (1,) + denominatori
    denominatori = tuple(
        d for d in denominatori if math.lcm(mcm_corrente, d) <= max_mcm
    )
    candidati = [
        (n, d)
        for d in denominatori
        for n in range(min_num, max_num + 1)
        if (not escludi_zero or n != 0) and (d == 1 or n % d != 0)
    ]
    if not candidati:
        raise ValueError("Nessuna frazione compatibile con i limiti richiesti.")
    n, d = random.choice(candidati)
    return frac(n, d)


def genera_frazione(
    rosa: tuple[int, ...] | None = None,
    mcm_corrente: int = 1,
    max_mcm: int = 60,
    min_num: int = -9,
    max_num: int = 9,
    escludi_zero: bool = True,
    includi_interi: bool = False,
) -> dict:
    """Genera un nodo numerico frazionario casuale compatibile con una rosa.

    Parametri:
        rosa: tuple[int, ...] | None - Denominatori ammessi, oppure rosa casuale.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        max_mcm: int - MCM massimo consentito.
        min_num: int - Numeratore minimo incluso.
        max_num: int - Numeratore massimo incluso.
        escludi_zero: bool - Se vero, esclude il numeratore nullo.
        includi_interi: bool - Se vero, ammette anche il denominatore uno.

    Restituisce:
        dict - Nodo ``frac`` pronto per un'espressione.

    Esempio:
        genera_frazione((2, 3), max_mcm=12)
    """
    return numero(casuale_frazione(
        rosa, mcm_corrente, max_mcm, min_num, max_num,
        escludi_zero, includi_interi,
    ))


def genera_prodotto_frazioni(
    rosa: tuple[int, ...] | None = None,
    mcm_corrente: int = 1,
    max_mcm: int = 60,
    escludi_zero: bool = True,
) -> dict:
    """Genera il prodotto di due frazioni con cancellazione incrociata.

    I fattori provengono dalla stessa rosa tematica, vengono ridotti e poi
    semplificati incrociando numeratori e denominatori. Il valore del prodotto
    resta esatto e il suo denominatore ridotto rispetta ``max_mcm``.

    Parametri:
        rosa: tuple[int, ...] | None - Denominatori ammessi, oppure rosa casuale.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        max_mcm: int - MCM massimo del risultato ridotto.
        escludi_zero: bool - Se vero, esclude fattori nulli.

    Restituisce:
        dict - Nodo ``prodotto`` con i due fattori frazionari semplificati.

    Esempio:
        genera_prodotto_frazioni((2, 5), max_mcm=20)
    """
    if mcm_corrente <= 0 or max_mcm <= 0:
        raise ValueError("I valori dell'MCM devono essere interi positivi.")
    denominatori = _scegli_rosa(rosa)
    numeratori = range(-9, 10)
    fattori = []
    for d in denominatori:
        for n in numeratori:
            if (escludi_zero and n == 0) or n % d == 0:
                continue
            fattori.append(frac(n, d).semplifica())

    combinazioni = []
    for primo in fattori:
        for secondo in fattori:
            if primo.n == 0 or secondo.n == 0:
                continue
            g1 = math.gcd(primo.n, secondo.d)
            g2 = math.gcd(secondo.n, primo.d)
            if g1 == 1 and g2 == 1:
                continue
            sinistra = frac(primo.segno * (primo.n // g1), primo.d // g2)
            destra = frac(secondo.segno * (secondo.n // g2), secondo.d // g1)
            valore = Fraction(sinistra.segno * sinistra.n, sinistra.d) * Fraction(
                destra.segno * destra.n, destra.d
            )
            if math.lcm(mcm_corrente, valore.denominator) <= max_mcm:
                combinazioni.append((sinistra, destra))
    if not combinazioni:
        raise ValueError(
            "Nessun prodotto con semplificazione incrociata rispetta max_mcm."
        )
    sinistra, destra = random.choice(combinazioni)
    return prodotto(numero(sinistra), numero(destra))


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
        return random.choice(candidati)
    return random.randint(minimo, massimo)


def genera_intero(minimo: int = -10, massimo: int = 10,
                  escludi_zero: bool = True) -> dict:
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


def genera_espressione(rmin: int = -20, rmax: int = 20,
                       nmin: int = -10, nmax: int = 10,
                       numero_numeri: int = 4,
                       numeri_moltiplicati: int = 1,
                       escludi_zero: bool = True,
                       risultato: int | frac | Fraction | None = None,
                       tipo_numero: str = "interi",
                       famiglia_den: str | None = None,
                       max_mcm: int = 60) -> list[dict]:
    """Genera una somma di numeri interi o frazioni con risultato controllato.

    Parametri:
        rmin: int - Limite inferiore del risultato obiettivo.
        rmax: int - Limite superiore del risultato obiettivo.
        nmin: int - Limite inferiore dei termini casuali.
        nmax: int - Limite superiore dei termini casuali.
        numero_numeri: int - Numero complessivo dei termini.
        numeri_moltiplicati: int - Numero dei prodotti nell'espressione.
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        risultato: int | frac | Fraction | None - Risultato desiderato, se impostato.
        tipo_numero: str - Tipo dei termini: ``interi`` o ``frazioni``.
        famiglia_den: str | None - Chiave della rosa frazionaria da usare.
        max_mcm: int - MCM massimo dei denominatori dell'espressione.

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
    if tipo_numero not in ("interi", "frazioni"):
        raise ValueError("Il tipo di numero deve essere 'interi' o 'frazioni'.")
    if max_mcm <= 0:
        raise ValueError("max_mcm deve essere positivo.")
    if famiglia_den is not None and famiglia_den not in ROSE_FAMIGLIE_DENOMINATORI:
        raise ValueError("Famiglia di denominatori non riconosciuta.")
    rosa = (
        ROSE_FAMIGLIE_DENOMINATORI[
            famiglia_den or random.choice(tuple(ROSE_FAMIGLIE_DENOMINATORI))
        ]
        if tipo_numero == "frazioni"
        else None
    )
    if risultato is None:
        obiettivo = Fraction(casuale_intero(rmin, rmax, escludi_zero))
    elif tipo_numero == "frazioni" and isinstance(risultato, frac):
        obiettivo = Fraction(risultato.segno * risultato.n, risultato.d)
    elif tipo_numero == "frazioni":
        obiettivo = Fraction(risultato)
    else:
        obiettivo = Fraction(int(risultato))
    quantita_numeri = numero_numeri - numeri_moltiplicati - 1
    for _ in range(6000):
        termini = []
        parziale = Fraction(0)
        mcm_corrente = 1
        for _ in range(numeri_moltiplicati):
            if tipo_numero == "frazioni":
                p = genera_prodotto_frazioni(
                    rosa, mcm_corrente, max_mcm, escludi_zero
                )
            else:
                p = genera_prodotto_interi(nmin, nmax)
            termini.append(p)
            parziale += valore_elemento(p)
            if tipo_numero == "frazioni":
                mcm_corrente = math.lcm(
                    mcm_corrente, Fraction(valore_elemento(p)).denominator
                )
        for _ in range(quantita_numeri):
            if tipo_numero == "frazioni":
                n = genera_frazione(
                    rosa, mcm_corrente, max_mcm, nmin, nmax, escludi_zero
                )
                mcm_corrente = math.lcm(mcm_corrente, int(n["d"]))
            else:
                n = genera_intero(nmin, nmax)
            termini.append(n)
            parziale += valore_elemento(n)
        mancante = Fraction(obiettivo) - parziale
        if (
            (
                mancante != 0
                if tipo_numero == "frazioni"
                else not (escludi_zero and mancante == 0)
            )
            and (
                tipo_numero == "frazioni"
                or nmin <= mancante.numerator <= nmax
            )
            and (
                tipo_numero == "interi"
                or math.lcm(mcm_corrente, mancante.denominator) <= max_mcm
            )
        ):
            termine_mancante = (
                numero(frac(mancante.numerator, mancante.denominator))
                if tipo_numero == "frazioni"
                else numero(int(mancante))
            )
            termini.append(termine_mancante)
            random.shuffle(termini)
            return termini
    raise ValueError("Nessuna combinazione valida per il risultato richiesto.")


def genera_annidata(
    escludi_zero: bool = True,
    tipo_numero: str = "interi",
    famiglia_den: str | None = None,
    max_mcm: int = 60,
) -> list[dict]:
    """Genera un'espressione con una parentesi interna valida.

    Parametri:
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        tipo_numero: str - Tipo dei termini: ``interi`` o ``frazioni``.
        famiglia_den: str | None - Chiave della rosa frazionaria da usare.
        max_mcm: int - MCM massimo dei denominatori dell'espressione.

    Restituisce:
        list[dict] - Espressione annidata pronta per lo svolgimento.

    Esempio:
        genera_annidata()
    """
    for _ in range(120):
        if tipo_numero == "frazioni":
            famiglia = famiglia_den or random.choice(
                tuple(ROSE_FAMIGLIE_DENOMINATORI)
            )
        else:
            famiglia = None
        esterna = genera_espressione(
            tipo_numero=tipo_numero,
            famiglia_den=famiglia,
            max_mcm=max_mcm,
        )
        indici = [i for i, x in enumerate(esterna) if x["tipo"] == "numero"]
        if tipo_numero == "frazioni":
            indici += [
                i for i, x in enumerate(esterna)
                if x["tipo"] == "frac"
            ]
        random.shuffle(indici)
        for i in indici:
            obiettivo = valore_elemento(esterna[i])
            try:
                interna = genera_espressione(
                    nmin=-10, nmax=10,
                    numero_numeri=3, numeri_moltiplicati=1,
                    escludi_zero=escludi_zero,
                    risultato=obiettivo,
                    tipo_numero=tipo_numero,
                    famiglia_den=famiglia,
                    max_mcm=max_mcm,
                )
            except ValueError:
                continue
            esterna[i] = gruppo(interna)
            return esterna
    raise ValueError("Non è stato possibile generare una parentesi valida.")


def crea_esercizio(annidata: bool = False, modalita: str = "totale",
                   tipo_numero: str = "interi", mescola: bool = False) -> list[str]:
    """Crea testo, svolgimento e risultato per un esercizio.

    Parametri:
        annidata: bool - Se vero genera un'espressione con parentesi.
        modalita: str - Una tra ``totale``, ``livelli`` o ``passo``.
        tipo_numero: str - Tipo dei termini: ``interi`` o ``frazioni``.
        mescola: bool - Se vero mescola ricorsivamente i termini generati.

    Restituisce:
        list[str] - Lista con testo, soluzione e risultato testuale.

    Esempio:
        crea_esercizio(False, "totale")
    """
    if modalita not in ("totale", "livelli", "passo"):
        raise ValueError("Modalità di svolgimento non riconosciuta.")
    from .svolgimento import _soluzione_passaggi
    vettore = (
        genera_annidata(tipo_numero=tipo_numero)
        if annidata
        else genera_espressione(tipo_numero=tipo_numero)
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
def shuffle_espressione(vettore: list[dict], ricorsivo: bool = True,
                        mescola_prodotti: bool = True) -> list[dict]:
    """Restituisce una copia dell'espressione con ordine casuale dei termini.

    I termini principali vengono mescolati, cosi come gli elementi dei nodi
    ``gruppo`` e, se richiesto, i fattori dei nodi ``prodotto``. Ogni nodo
    viene copiato con ``_copia_elemento`` per non modificare l'originale.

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
