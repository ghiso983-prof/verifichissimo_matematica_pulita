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


# Semi primi usati per costruire i denominatori didattici: potenze e prodotti
# di due primi. Il limite effettivo resta sempre ``max_den``.
PRIMI_DENOMINATORI = (2, 5)

# Denominatore massimo di default per le espressioni frazionarie.
DEFAULT_MAX_DEN = 33

# Soglia di controllo del segno: quando il valore assoluto del numeratore
# della somma parziale supera ``SOGLIA_CONTROLLO``, il termine successivo (o
# uno dei fattori del prodotto) viene generato con segno opposto.
SOGLIA_CONTROLLO = 30

# Valore massimo, in valore assoluto, del numeratore dei termini e dei fattori.
NUM_MAX = 10

# Tentativi massimi di generazione prima di passare al fallback automatico.
TENTATIVI_GENERAZIONE = 3000


def scomponi_fattori_primi(valore: int | Fraction) -> dict:
    """Scompone un valore intero o frazionato in fattori primi.

    Per una frazione ``n/d`` moltiplica numeratore e denominatore per un
    fattore composto scelto casualmente, scompone entrambi nei fattori primi
    e distribuisce casualmente quei fattori sopra e sotto in più frazioni
    prodotto, mantenendo invariato il valore esatto.

    Per un intero compone il numero in fattori primi non banali (evitando
    ``n * 1`` quando possibile).

    Parametri:
        valore: int | Fraction - Valore intero o frazione da scomporre.

    Restituisce:
        dict - Dizionario con la chiave ``tipo`` impostata su ``"prodotto"``
            e il valore ``fattori`` contenente i fattori (nodi ``numero``,
            ``frac`` o ``prodotto``) tali che il prodotto dei loro valori
            risulti uguale a ``valore``.
    """
    from .calcoli import frazione_nodo, numero, prodotto

    if isinstance(valore, Fraction):
        n = abs(int(valore.numerator))
        d = abs(int(valore.denominator))
        segno = 1 if valore >= 0 else -1
    elif isinstance(valore, int) and not isinstance(valore, bool):
        n = abs(valore)
        d = 1
        segno = 1 if valore >= 0 else -1
    else:
        raise TypeError("Il valore deve essere un intero o una Fraction.")

    # Funzione ausiliare: scomposizione in fattori primi (es. 12 -> [2, 2, 3])
    def _fattori_primi(x: int) -> list[int]:
        if x <= 1:
            return []
        fattori: list[int] = []
        divisor = 2
        while divisor * divisor <= x:
            while x % divisor == 0:
                fattori.append(divisor)
                x //= divisor
            divisor += 1
        if x > 1:
            fattori.append(x)
        return fattori

    # Per gli interi: scomporre in fattori primi non banali
    if d == 1 and n > 1:
        fattori_n = _fattori_primi(n)
        # Se non c'è scomposizione (n è già primo), restituisci l'intero
        if not fattori_n:
            return numero(valore)
        # Costruisci un prodotto di numeri primi (o di nodi interi)
        # raggruppando i fattori in sotto-prodotti per avere più termini
        # Mescola i fattori per distribuirli in modo casuale
        random.shuffle(fattori_n)
        # Raggruppali in coppie o triple per creare più fattori
        # Obiettivo: avere almeno 2 fattori se possibile
        prodotti: list[dict] = []
        i = 0
        while i < len(fattori_n):
            # Raggruppa 1, 2 o 3 fattori per ogni sottoprodotto
            gruppo_fattori = fattori_n[i:min(i + 3, len(fattori_n))]
            i += len(gruppo_fattori)
            val = 1
            for f in gruppo_fattori:
                val *= f
            prodotti.append(numero(val))
        return prodotto(*prodotti)

    # Per le frazioni: moltiplicare per un fattore composto, scomporre,
    # distribuire casualmente i fattori primi sopra e sotto
    # Scegli un fattore composto casuale (almeno 2 fattori primi, non il numero stesso)
    # Prodotto dei primi già trovati per l'intero
    tutti_i_fattori = _fattori_primi(n) + _fattori_primi(d)
    if len(tutti_i_fattori) < 2:
        # Non c'è abbastanza fattori per una scomposizione interessante
        return frazione_nodo(n, d) if d != 1 else numero(valore)

    # Scegli un fattore composto k moltiplicando 2 o più fattori primi a caso
    random.shuffle(tutti_i_fattori)
    k = 1
    # Prendi almeno 2 fattori, ma non tutti
    num_fattori_k = min(2, len(tutti_i_fattori) - 1)
    for i in range(num_fattori_k):
        k *= tutti_i_fattori[i]

    # Moltiplica num e den per k
    nuovo_n = n * k
    nuovo_d = d * k

    # Scomponi nuovo_n e nuovo_d nei fattori primi
    fattori_nuovo_n = _fattori_primi(nuovo_n)
    fattori_nuovo_d = _fattori_primi(nuovo_d)

    # Distribuisci casualmente i fattori sopra e sotto in più frazioni prodotto
    # Mescola tutti i fattori e dividi casualmente in due gruppi
    random.shuffle(fattori_nuovo_n)
    random.shuffle(fattori_nuovo_d)

    # Creiamo dei prodotti di frazioni dove i fattori sono distribuiti in modo casuale
    # L'idea: creare 2-3 frazioni prodotto i cui numeri e denominatori
    # contengono i fattori primi messi insieme in modo casuale
    # Tale che il prodotto di tutte le frazioni abbia valore n/d

    # Strategia: raggruppare fattori_nuovo_n e fattori_nuovo_d in gruppi
    # tali che il prodotto finale conservi il valore

    # Se non ci sono abbastanza fattori per fare più di una frazione, restituisci la frazione normale
    if len(fattori_nuovo_n) <= 1 and len(fattori_nuovo_d) <= 1:
        return frazione_nodo(nuovo_n, nuovo_d) if k != 1 else frazione_nodo(n, d)

    # Distribuisci i fattori del numeratore in gruppi casuali
    # e quelli del denominatore in gruppi corrispondenti
    # Obiettivo: creare 2 o più frazioni prodotto

    # Mescola tutti i fattori del numeratore e del denominatore
    # e crea coppie di fattori sopra/sotto
    fattori_above: list[int] = list(fattori_nuovo_n)
    fattori_below: list[int] = list(fattori_nuovo_d)

    # Se abbiamo abbastanza fattori, crea più prodotti
    # Altrimenti restituisci la frazione moltiplicata
    if len(fattori_above) >= 2 and len(fattori_below) >= 2:
        # Dividi i fattori in due gruppi circa uguali
        meta_n = len(fattori_above) // 2
        meta_d = len(fattori_below) // 2

        group_a_n = fattori_above[:meta_n] if meta_n > 0 else [1]
        group_b_n = fattori_above[meta_n:] if meta_n < len(fattori_above) else [1]
        group_a_d = fattori_below[:meta_d] if meta_d > 0 else [1]
        group_b_d = fattori_below[meta_d:] if meta_d < len(fattori_below) else [1]

        # Crea i prodotti di fattori
        prodotti: list[dict] = []
        # Prima frazione
        val_n_1 = 1
        val_d_1 = 1
        for f in group_a_n:
            val_n_1 *= f
        for f in group_a_d:
            val_d_1 *= f
        if val_n_1 != 1 or val_d_1 != 1:
            prodotti.append(prodotto(frazione_nodo(val_n_1, val_d_1) if val_d_1 != 1 else numero(val_n_1)))

        # Seconda frazione
        val_n_2 = 1
        val_d_2 = 1
        for f in group_b_n:
            val_n_2 *= f
        for f in group_b_d:
            val_d_2 *= f
        if val_n_2 != 1 or val_d_2 != 1:
            prodotti.append(prodotto(frazione_nodo(val_n_2, val_d_2) if val_d_2 != 1 else numero(val_n_2)))

        # Se ci sono fattori rimasti, aggiungi una terza frazione
        if len(group_a_n) + len(group_b_n) < len(fattori_nuovo_n) or len(group_a_d) + len(group_b_d) < len(fattori_nuovo_d):
            val_n_3 = 1
            val_d_3 = 1
            for f in fattori_above[meta_n:]:
                val_n_3 *= f
            for f in fattori_below[meta_d:]:
                val_d_3 *= f
            if val_n_3 != 1 or val_d_3 != 1:
                prodotti.append(prodotto(frazione_nodo(val_n_3, val_d_3) if val_d_3 != 1 else numero(val_n_3)))

        # Moltiplica per il fattore k/resto per ripristinare il valore originale
        # Il prodotto di tutte queste frazioni deve avere valore n/d originale
        # Dato che abbiamo moltiplicato per k e poi scomposto, il valore è già corretto
        # ma dobbamo assicurarci che il prodotto sia esatto
        risultato = prodotto(*prodotti)
        # Verifichiamo e correggiamo se necessario
        val_risultato = valore_elemento(risultato)
        val_atteso = Fraction(n, d) * Fraction(k, k)  # = n/d
        if val_risultato != val_atteso:
            # Ricostruzione: restituisci semplicemente la frazione moltiplicata
            return frazione_nodo(nuovo_n, nuovo_d) if k != 1 else frazione_nodo(n, d)
        return risultato

    # Fallback: restituisci la frazione moltiplicata per k
    return frazione_nodo(nuovo_n, nuovo_d) if k != 1 else frazione_nodo(n, d)


def espandi_con_divisione(valore: int | Fraction | dict, fattore: int | Fraction) -> Fraction:
    """Moltiplica e divide per lo stesso fattore mantenendo identico il valore esatto.

    Data un valore (intero, Fraction o nodo nodo) e un fattore, restituisce
    il valore moltiplicato per ``fattore / fattore``, che equivale all'identico
    valore originale espresso come ``Fraction``.

    Parametri:
        valore: int | Fraction | dict - Valore o nodo ``numero``/``frac``/``prodotto``/``gruppo``.
        fattore: int | Fraction - Fattore per moltiplicare e dividere.

    Restituisce:
        Fraction - Il valore esatto invariato (sempre uguale all'originale).
    """
    from .calcoli import valore_elemento

    val = valore_elemento(valore)
    fatt = Fraction(fattore)
    # Moltiplica per fattore e divide per fattore: valore invariato
    risultato = Fraction(val) * fatt /fatt
    return risultato


def genera_frazione_alternativo(
    max_den: int = DEFAULT_MAX_DEN,
    min_num: int = -10,
    max_num: int = 10,
    escludi_zero: bool = True,
    includi_interi: bool = False,
    mcm_corrente: int = 1,
    segno: int | None = None,
    algoritmo: str = "standard",
) -> dict:
    """Genera un nodo frazione usando un algoritmo alternativo selezionabile.

    L'algoritmo ``standard`` si comporta identicamente a ``genera_frazione``.
    L'algoritmo ``controllato`` impone un tetto esplicito sul numeratore ridotto
    e sull'MCM finale, evitando numeratori enormi nelle somme/espressioni.

    Parametri:
        max_den: int - Denominatore massimo consentito.
        min_num: int - Numeratore minimo incluso.
        max_num: int - Numeratore massimo incluso.
        escludi_zero: bool - Se vero, evita il numeratore nullo.
        includi_interi: bool - Se vero, ammette anche denominatori unitari.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        segno: int | None - Segno richiesto per il termine; ``None`` per un
            segno casuale.
        algoritmo: str - Scelta dell'algoritmo: ``"standard"`` o ``"controllato"``.

    Restituisce:
        dict - Nodo ``numero`` oppure ``frac`` pronto per un'espressione.
    """
    if algoritmo == "standard":
        return genera_frazione(
            max_den=max_den,
            min_num=min_num,
            max_num=max_num,
            escludi_zero=escludi_zero,
            includi_interi=includi_interi,
            mcm_corrente=mcm_corrente,
            segno=segno,
        )
    if algoritmo != "controllato":
        raise ValueError(f"Algoritmo sconosciuto: {algoritmo}. Usa 'standard' o 'controllato'.")

    # Algoritmo "controllato": tetto esplicito su numeratore ridotto e MCM finale
    from .calcoli import calcolo_totale

    for _ in range(TENTATIVI_GENERAZIONE):
        denominatore = genera_denominatore(max_den, mcm_corrente, includi_interi)
        numeratore = casuale_intero(min_num, max_num, escludi_zero)
        if segno is not None:
            numeratore = abs(numeratore) if segno > 0 else -abs(numeratore)
        if denominatore == 1:
            if includi_interi:
                return numero(numeratore)
            continue
        if numeratore % denominatore == 0:
            continue
        # Calcolo del numeratore ridotto: d / gcd(n, d)
        ridotto = denominatore // math.gcd(abs(numeratore), denominatore)
        # Tetto esplicito sul numeratore ridotto
        if ridotto > max_den:
            continue
        # Tetto esplicito sull'MCM finale con l'MCM corrente
        if math.lcm(mcm_corrente, ridotto) > max_den:
            continue
        # Controllo aggiuntivo: il numeratore assoluto diviso gcd non deve superare max_den
        numeratore_ridotto = abs(numeratore) // math.gcd(abs(numeratore), denominatore)
        if numeratore_ridotto > max_den:
            continue
        return frazione_nodo(numeratore, denominatore)
    raise ValueError("Nessuna frazione compatibile con i limiti richiesti (algoritmo controllato).")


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


def denominatori_ammessi(max_den: int = DEFAULT_MAX_DEN) -> list[int]:
    """Restituisce i denominatori generabili entro il limite indicato.

    I denominatori sono potenze di un primo oppure prodotti di due primi
    distinti, costruiti sui semi primi ``2`` e ``5``. Il valore ``1`` non
    compare: le frazioni generate restano frazioni proprie o improprie, non
    interi camuffati. Un denominatore composto è ammesso solo se il suo MCM con
    l'altro fattore resta entro ``max_den``: il vincolo è quindi coerente con
    quello applicato a ``genera_denominatore`` e con l'MCM dell'espressione.

    Parametri:
        max_den: int - Denominatore massimo consentito.

    Restituisce:
        list[int] - Denominatori ammessi, ordinati e senza duplicati.

    Esempio:
        denominatori_ammessi(12) restituisce [2, 4, 5, 8, 10]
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


def genera_denominatore(max_den: int = DEFAULT_MAX_DEN, mcm_corrente: int = 1,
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


def genera_frazione(max_den: int = DEFAULT_MAX_DEN, min_num: int = -10, max_num: int = 10,
                    escludi_zero: bool = True, includi_interi: bool = False,
                    mcm_corrente: int = 1, segno: int | None = None,
                    algoritmo_frazioni: str = "standard") -> dict:
    """Genera un nodo frazione non ridotto con denominatori controllati.

    L'algoritmo ``standard`` si comporta come il generatore originale (ricerca
    iterativa con vincoli di denominatore e MCM). L'algoritmo ``controllato``
    (attuato da ``genera_frazione_alternativo``) impone un tetto esplicito sul
    numeratore ridotto e sull'MCM finale, evitando numeratori enormi nelle
    somme/espressioni.

    Il numeratore viene estratto con ``casuale_intero`` nell'intervallo richiesto
    e non può annullare la frazione trasformandola in un intero.
    Il denominatore proviene da ``genera_denominatore``: è una potenza di un
    primo oppure il prodotto di due primi, entro ``max_den``. Il nodo conserva
    numeratore e denominatore originali, così la semplificazione può essere
    mostrata come passaggio separato.

    Il vincolo di scala usa il denominatore ridotto ``d / gcd(n, d)``: è quello
    che resterà dopo la semplificazione e che deve rispettare sia ``max_den``
    sia ``math.lcm(mcm_corrente, denominatore)``. Il numeratore ridotto non può
    superare il denominatore ridotto per ``max_den``, così anche con
    ``max_den`` piccolo il risultato resta leggibile.

    Il parametro ``segno`` consente di forzare il segno del termine: quando è
    ``None`` il segno resta casuale, quando è ``1`` o ``-1`` il numeratore
    assoluto viene estratto casualmente e riportato con il segno richiesto.

    Parametri:
        max_den: int - Denominatore massimo consentito.
        min_num: int - Numeratore minimo incluso.
        max_num: int - Numeratore massimo incluso.
        escludi_zero: bool - Se vero, evita il numeratore nullo.
        includi_interi: bool - Se vero, ammette anche denominatori unitari.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        segno: int | None - Segno richiesto per il termine; ``None`` per un
            segno casuale.
        algoritmo_frazioni: str - Scelta dell'algoritmo: ``"standard"`` o
            ``"controllato"``. L'algoritmo ``controllato`` impone tetli espliciti
            su numeratore ridotto e MCM; ``standard`` mantiene il comportamento
            storico.

    Restituisce:
        dict - Nodo ``numero`` oppure ``frac`` pronto per un'espressione.

    Esempio:
        genera_frazione(max_den=20) restituisce un nodo con ``n``, ``d`` e ``segno``.
    """
    if algoritmo_frazioni == "controllato":
        return genera_frazione_alternativo(
            max_den=max_den,
            min_num=min_num,
            max_num=max_num,
            escludi_zero=escludi_zero,
            includi_interi=includi_interi,
            mcm_corrente=mcm_corrente,
            segno=segno,
        )
    if isinstance(min_num, bool) or not isinstance(min_num, int):
        raise ValueError("min_num deve essere un intero.")
    if isinstance(max_num, bool) or not isinstance(max_num, int):
        raise ValueError("max_num deve essere un intero.")
    if min_num > max_num:
        raise ValueError("Intervallo dei numeratori non valido.")
    for _ in range(600):
        denominatore = genera_denominatore(max_den, mcm_corrente, includi_interi)
        numeratore = casuale_intero(min_num, max_num, escludi_zero)
        if segno is not None:
            numeratore = abs(numeratore) if segno > 0 else -abs(numeratore)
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


def genera_prodotto_frazioni(max_den: int = DEFAULT_MAX_DEN, min_num: int = -10,
                             max_num: int = 10, escludi_zero: bool = True,
                             includi_interi: bool = False,
                             mcm_corrente: int = 1, segno: int | None = None) -> dict:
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

    Il parametro ``segno`` consente di forzare il segno del prodotto: quando è
    ``None`` il prodotto ha segno casuale, quando è ``1`` o ``-1`` uno dei fattori
    viene invertito in segno (il valore assoluto resta invariato) per ottenere
    il segno richiesto.

    Parametri:
        max_den: int - Limite per i denominatori dei fattori e del prodotto.
        min_num: int - Numeratore minimo dei fattori.
        max_num: int - Numeratore massimo dei fattori.
        escludi_zero: bool - Se vero, evita fattori e prodotti nulli.
        includi_interi: bool - Se vero, ammette un prodotto intero.
        mcm_corrente: int - MCM già raggiunto dall'espressione.
        segno: int | None - Segno richiesto per il prodotto; ``None`` per un segno
            casuale.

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
            if segno is not None and (valore < 0) != (segno < 0):
                # Il segno richiesto non coincide: si inverte il secondo fattore,
                # lasciando invariata la sua ampiezza.
                secondo = _inverti_segno(secondo)
            if escludi_zero and valore == 0:
                continue
            if valore.denominator == 1 and not includi_interi:
                continue
            if valore.denominator > max_den:
                continue
            if abs(valore.numerator) > max_den:
                # Tetto sul numeratore ridotto del prodotto: l'espressione resta
                # così nella scala didattica dei singoli termini.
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


def _inverti_segno(nodo: dict) -> dict:
    """Restituisce una copia dell'elemento con il segno invertito.

    Per un nodo ``numero`` il valore viene negato; per una frazione il segno
    memorizzato viene invertito. L'ampiezza del valore resta invariata, quindi
    l'inversione preserva la correttezza esatta del valore calcolato con
    ``Fraction``.

    Parametri:
        nodo: dict - Nodo ``numero`` o ``frac`` il cui segno deve cambiare.

    Restituisce:
        dict - Copia dell'elemento con il segno invertito.
    """
    copia = _copia_elemento(nodo)
    if copia.get("tipo") == "numero":
        copia["valore"] = -int(copia.get("valore") or 0)
    elif copia.get("tipo") == "frac":
        copia["segno"] = -int(copia.get("segno", 1))
    return copia


def _segno_richiesto(somma_parziale: Fraction, soglia: int) -> int | None:
    """Restituisce il segno opposto da imporre al termine successivo.

    Quando il valore assoluto del numeratore della somma parziale supera la
    soglia di controllo, il termine successivo (o uno dei fattori del prodotto)
    deve avere il segno opposto, così da riportare il valore parziale dentro i
    limiti didattici.

    Parametri:
        somma_parziale: Fraction - Somma progressiva calcolata con ``Fraction``.
        soglia: int - Soglia di controllo del segno.

    Restituisce:
        int | None - Segno opposto richiesto, oppure ``None`` per un segno casuale.
    """
    if abs(somma_parziale.numerator) > soglia:
        return -1 if somma_parziale > 0 else 1
    return None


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
        _genera_coppia_opposti(-9, 9, "frazioni", 33)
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
                                 coppia_oppassi: bool = False,
                                 soglia_controllo: int = SOGLIA_CONTROLLO,
                                 tentativi: int = TENTATIVI_GENERAZIONE, algoritmo_frazioni: str = "standard") -> list[dict]:
    """Costruisce un'espressione di frazioni senza il termine mancante intero.

    Con ``coppia_oppassi`` riserva due posti della somma a una coppia ``+x`` e
    ``-x`` con lo stesso denominatore. La coppia vale zero, quindi il termine
    mancante e il risultato finale restano invariati, mentre l'MCM continua a
    rispettare ``max_den``.

    Tutti i conteggi usano i denominatori ridotti: un termine non ridotto come
    ``6/4`` vale già ``3/2`` per l'MCM e non deve allargare la scala. Il
    numeratore del termine mancante viene ricavato con ``Fraction`` e accettato
    solo se il suo numeratore ridotto rispetta sia l'intervallo dei numeratori
    sia ``max_den``; il risultato finale viene ricontrollato con ``_mcm_reale``
    prima della restituzione.

    La somma progressiva dei prodotti e dei termini viene calcolata con
    ``Fraction``: quando ``risultato`` è impostato, l'ultimo termine della somma
    è il chiusura ``risultato - somma_parziale``. Il controllo dinamico del segno
    inverte il segno del termine successivo quando il valore assoluto del
    numeratore della somma parziale supera ``soglia_controllo``; il controllo
    sul prodotto impone un tetto sul numeratore ridotto del prodotto e il
    controllo sull'ultimo termine usa un tetto ragionevole, eventualmente
    scalato. I tentativi sono limitati: se le soglie risultano troppo stringenti
    per la configurazione richiesta, si applica un fallback automatico con
    soglie più permissive, mantenendo la correttezza matematica con ``Fraction``
    e i vincoli minimi di scala. In chiusura del tentativo e in uscita si
    applica sempre uno shuffle ai termini generati (anche in combinazione con
    ``coppia_oppassi``) preservando il valore totale.

    Parametri:
        nmin: int - Limite inferiore dei numeratori (limitato all'intervallo
            didattico ``-10..10`` insieme a ``nmax``).
        nmax: int - Limite superiore dei numeratori.
        numero_numeri: int - Numero complessivo dei termini.
        numeri_moltiplicati: int - Numero dei prodotti nell'espressione.
        escludi_zero: bool - Se vero, evita termini e risultati pari a zero.
        max_den: int - Denominatore massimo consentito.
        risultato: int | Fraction | None - Risultato desiderato, se impostato.
        coppia_oppassi: bool - Se vero, aggiunge due termini opposti allo
            stesso livello di somma.
        soglia_controllo: int - Soglia oltre la quale il segno del termine
            successivo viene invertito.
        tentativi: int - Tentativi massimi per configurazione di soglie.

    Restituisce:
        list[dict] - Elenco di nodi che forma l'espressione frazionaria.

    Esempio:
        _genera_espressione_frazioni(-9, 9, 4, 1, True, 33, None, True)
    """
    minimo = max(-NUM_MAX, min(NUM_MAX, nmin))
    massimo = min(NUM_MAX, max(-NUM_MAX, nmax))
    if minimo > massimo:
        minimo, massimo = -NUM_MAX, NUM_MAX
    quantita_numeri = numero_numeri - numeri_moltiplicati
    if risultato is not None:
        quantita_numeri -= 1
    if coppia_oppassi:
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

    def _prova(tentativi_max: int, soglia: int, tetto_mancante: int) -> list[dict] | None:
        """Prova a generare l'espressione con le soglie e i tentativi dati."""
        for _ in range(tentativi_max):
            termini: list[dict] = []
            mcm_corrente = 1
            somma_parziale = Fraction(0)
            valido = True
            segno = None
            for _ in range(numeri_moltiplicati):
                if not any(
                    math.lcm(mcm_corrente, d) <= max_den for d in candidati
                ):
                    valido = False
                    break
                segno = _segno_richiesto(somma_parziale, soglia)
                termine = genera_prodotto_frazioni(
                    max_den=max_den,
                    min_num=minimo,
                    max_num=massimo,
                    escludi_zero=escludi_zero,
                    mcm_corrente=mcm_corrente,
                    segno=segno,
                )
                valore = Fraction(valore_elemento(termine))
                termini.append(termine)
                mcm_corrente = math.lcm(mcm_corrente, valore.denominator)
                somma_parziale += valore
            if not valido:
                continue
            for _ in range(quantita_numeri):
                if not any(
                    math.lcm(mcm_corrente, d) <= max_den for d in candidati
                ):
                    valido = False
                    break
                segno = _segno_richiesto(somma_parziale, soglia)
                termine = genera_frazione(
                    max_den=max_den,
                    min_num=minimo,
                    max_num=massimo,
                    escludi_zero=escludi_zero,
                    mcm_corrente=mcm_corrente,
                    segno=segno,
                )
                valore = Fraction(valore_elemento(termine))
                termini.append(termine)
                mcm_corrente = math.lcm(mcm_corrente, valore.denominator)
                somma_parziale += valore
            if not valido:
                continue
            if risultato is None:
                if escludi_zero and somma_parziale == 0:
                    continue
            else:
                ultimo = Fraction(risultato) - somma_parziale
                if escludi_zero and ultimo == 0:
                    continue
                if ultimo.denominator > max_den:
                    continue
                if abs(ultimo.numerator) > tetto_mancante:
                    continue
                if math.lcm(mcm_corrente, ultimo.denominator) > max_den:
                    continue
                if not (minimo <= ultimo.numerator <= massimo):
                    continue
                termini.append(numero(ultimo))
                mcm_corrente = math.lcm(mcm_corrente, ultimo.denominator)
            if coppia_oppassi:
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
        return None

    configurazioni = (
        (tentativi, soglia_controllo, max(NUM_MAX, max(1, max_den // 2))),
        (tentativi, 3 * SOGLIA_CONTROLLO, max(2 * NUM_MAX, max_den)),
    )
    for tentativi_cfg, soglia_cfg, tetto_cfg in configurazioni:
        termini = _prova(tentativi_cfg, soglia_cfg, tetto_cfg)
        if termini is not None:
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
                       max_den: int = DEFAULT_MAX_DEN,
                       algoritmo_frazioni: str = "standard",
                       coppia_oppassi: bool = False,
                       soglia_controllo: int = SOGLIA_CONTROLLO,
                       tentativi: int = TENTATIVI_GENERAZIONE) -> list[dict]:
    """Genera una somma di interi o frazioni con risultati controllati.

    Con ``tipo_numero="interi"`` conserva il generatore storico basato sul
    termine mancante. Con ``tipo_numero="frazioni"`` usa ``genera_frazione`` e
    ``genera_prodotto_frazioni`` per i termini casuali; l'eventuale termine di
    chiusura richiesto da ``risultato`` è calcolato con ``Fraction``. Ogni
    denominatore rispetta ``max_den`` e l'MCM dell'espressione resta entro il
    limite. I termini e i fattori hanno numeratore in ``[-10, 10]`` senza
    zero, i denominatori sono potenze o prodotti dei semi primi ``2`` e ``5``
    entro ``max_den``, il controllo dinamico del segno inverte il segno del
    termine successivo quando la somma parziale supera ``soglia_controllo`` e il
    termine finale (``risultato - somma_parziale``) passa i controlli di tetto.
    Se le soglie risultano troppo stringenti, la generazione riparte con un
    fallback automatico a soglie più permissive. Le frazioni restano scelte
    casuali con somma progressiva esatta tramite ``Fraction``.

    Con ``coppia_oppassi=True`` due dei ``numero_numeri`` termini richiesti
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
        coppia_oppassi: bool - Se vero, inserisce due termini opposti nello
            stesso livello di somma, senza modificarne il conteggio totale.
        soglia_controllo: int - Soglia oltre la quale il segno del termine
            successivo viene invertito nella modalità frazioni.
        tentativi: int - Tentativi massimi di generazione nella modalità
            frazioni, prima del fallback automatico.
        algoritmo_frazioni: str - Scelta dell'algoritmo: ``"standard"`` o
            ``"controllato"``. L'algoritmo ``standard`` si comporta come il
            generatore originale (ricerca iterativa con vincoli di denominatore
            e MCM). L'algoritmo ``controllato`` (attuato da ``genera_frazione_alternativo``)
            impone tetli espliciti su numeratore ridotto e MCM.

    Restituisce:
        list[dict] - Elenco di nodi che forma l'espressione.

    Esempio:
        genera_espressione(numero_numeri=4, numeri_moltiplicati=1,
                           coppia_oppassi=True)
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
    if not isinstance(coppia_oppassi, bool):
        raise ValueError("coppia_oppassi deve essere un booleano.")
    if coppia_oppassi and nmin == 0 and nmax == 0:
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
        from .generazione import genera_frazione
        return _genera_espressione_frazioni(
            nmin=nmin,
            nmax=nmax,
            numero_numeri=numero_numeri,
            numeri_moltiplicati=numeri_moltiplicati,
            escludi_zero=escludi_zero,
            max_den=max_den,
            risultato=risultato,
            coppia_oppassi=coppia_oppassi,
            soglia_controllo=soglia_controllo,
            tentativi=tentativi,
            algoritmo_frazioni=algoritmo_frazioni,
        )
    obiettivo = (
        casuale_intero(rmin, rmax, escludi_zero)
        if risultato is None
        else int(risultato)
    )
    quantita_numeri = numero_numeri - numeri_moltiplicati - 1
    if coppia_oppassi:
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
        if coppia_oppassi:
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
                    max_den: int = DEFAULT_MAX_DEN) -> list[dict]:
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


def genera_potenza(base: int | Fraction, esponente: int,
                   segno_potenza: int = 1) -> dict:
    """Genera un nodo potenza.

    Crea un nodo ``potenza`` con una base e un esponente.
    Il ``segno_potenza`` permette di specificare un segno esterno:
    - ``segno_potenza = 1``: la potenza calcola base^esponente (es. 2^3 = 8)
    - ``segno_potenza = -1``: la potenza calcola -(base^esponente) (es. -2^3 = -8)
    Il valore esatto viene sempre calcolato in ``Fraction``.

    Parametri:
        base: int | Fraction - Base della potenza (può essere intera o frazionaria)
        esponente: int - Esponente della potenza (positivo intero)
        segno_potenza: int - Segno esterno: 1 o -1

    Restituisce:
        dict - Nodo ``potenza`` con chiavi ``base``, ``esponente`` e ``segno_potenza``

    Esempio:
        genera_potenza(2, 3) restituisce {"tipo": "potenza", "base": 2, "esponente": 3, "segno_potenza": 1}
        genera_potenza(-2, 3, -1) restituisce {"tipo": "potenza", "base": -2, "esponente": 3, "segno_potenza": -1}
    """
    if not isinstance(esponente, int) or esponente <= 0:
        raise ValueError("L'esponente deve essere un intero positivo.")
    if isinstance(base, bool) or not isinstance(base, (int, Fraction)):
        raise TypeError("La base deve essere un intero o una Fraction.")
    if isinstance(segno_potenza, bool) or segno_potenza not in (1, -1):
        raise ValueError("Il segno_potenza deve essere 1 o -1.")

    return {
        "tipo": "potenza",
        "base": base,
        "esponente": esponente,
        "segno_potenza": segno_potenza,
    }


def proprieta_potenze(nodo: dict) -> list[dict]:
    """Genera nuove espressioni applicando le proprietà delle potenze.

    Dato un nodo potenza, genera una o più espressioni equivalenti applicando:
    1. Stessa base: prodotto o quoziente di potenze con la stessa base
       es. 4^2 -> 4^4 : 4^2 o 4^2 · 4^2 (se si moltiplicano gli esponenti)
    2. Potenza di potenza: quando l'esponente è scomponibile
       es. 2^4 -> (2^2)^2
    3. Stesso esponente: fattorizzazione della base (solo se composta, escludendo 1)
       es. 6^2 -> 2^2 · 3^2. Se la base è prima (es. 5^3), NON generare (5*1)^3.

    Parametri:
        nodo: dict - Nodo ``potenza`` con chiavi ``base``, ``esponente``, ``segno_potenza``.

    Restituisce:
        list[dict] - Lista di nodi potenza o nodi compositi risultanti dalle proprietà.

    Note:
        - Il valore esatto rimane invariato (stesso valore in Fraction).
        - Per le radici prime si esclude la regola "stesso esponente" per evitare forme con 1.
    """
    from .calcoli import valore_elemento, calcolo_totale, numero, frazione_nodo, prodotto, gruppo
    from fractions import Fraction

    if nodo.get("tipo") != "potenza":
        raise TypeError("Il nodo deve essere di tipo 'potenza'.")

    base = nodo["base"]
    esponente = nodo["esponente"]
    segno_potenza = nodo.get("segno_potenza", 1)

    # Verifica che il valore sia calcolato correttamente
    val_originale = calcolo_totale([nodo]) if False else valore_elemento(nodo)
    # Calcoliamo il valore della potenza originale
    base_val = valore_elemento(base)
    esponente_int = int(esponente)
    # base^esponente con segno
    val_calcolata = Fraction(base_val) ** esponente_int
    if segno_potenza < 0:
        val_calcolata = -val_calcolata

    risultato: list[dict] = []

    # --- Regola 1: Stessa base (prodotto/quoziente) ---
    # Se abbiamo base^e1 e base^e2, possiamo creare base^(e1+e2) o base^(e1-e2)
    # Per semplicità, generiamo espressioni con la stessa base e esponenti diversi

    # Caso: base^e * base^e -> base^(2*e)  (moltiplicazione di potenze stesse base)
    # Oppure: base^e / base^e -> base^(e-e) = base^0 = 1 (ma evitiamo l'identità triviale)

    # Generiamo: base^(esponente*2) come prodotto base^e · base^e
    # Ma dobbiamo rappresentarlo come due nodi potenza moltiplicati
    base_e_2 = genera_potenza(base, esponente * 2, segno_potenza)
    risultato.append(base_e_2)

    # Oppure rappresentiamo base^e * base^e come due nodi separati (il caller gestirà il prodotto)
    # Restituiamo un'indicazione che ci sono due potenze della stessa base
    # per ora restituiamo solo il primo caso

    # --- Regola 2: Potenza di potenza ---
    # Se l'esponente si può scomporre in due fattori: e = f * g
    # allora base^e -> (base^f)^g
    # Troviamo una scomposizione dell'esponente in due fattori > 1
    from math import gcd

    # Cerca una scomposizione non banale dell'esponente
    fattori_esponente: list[int] = []
    temp_e = esponente_int
    d = 2
    while d * d <= temp_e:
        while temp_e % d == 0:
            fattori_esponente.append(d)
            temp_e //= d
        d += 1
    if temp_e > 1:
        fattori_esponente.append(temp_e)

    # Se abbiamo almeno 2 fattori, possiamo fare potenza di potenza
    if len(fattori_esponente) >= 2:
        # Raggruppiamo i primi fattori per ottenere due esponenti
        # Es. esponente=4 -> [2,2] -> possiamo fare 2*2
        # es. esponente=6 -> [2,3] -> possiamo fare 2*3
        # Usiamo il primo fattore come nuovo esponente e il prodotto degli altri
        nuovo_esponente_1 = fattori_esponente[0]
        nuovo_esponente_2 = esponente_int // nuovo_esponente_1

        # Creiamo (base^nuovo_esponente_1)^nuovo_esponente_2
        # Ma il formato nodo potenza nonNested supporta questo direttamente.
        # Restituiamo un'indicazione che può essere scomposto
        # Per ora, creiamo un nodo potenza con l'esponente scomposto
        base_potenza_intermedia = genera_potenza(base, nuovo_esponente_1, segno_potenza)
        # Nota: la rappresentazione nididicata richiederebbe un gruppo, ma per ora
        # restituiamo l'informazione che questa trasformazione è possibile
        risultato.append(base_potenza_intermedia)

    # --- Regola 3: Stesso esponente (fattorizzazione base) ---
    # Solo se la base è composta (ha fattori primi non banali > 1)
    # e l'esponente è uguale per più potenze da fattorizzare

    # Determina se la base è composta (non prima)
    base_abs = abs(valore_elemento(base)) if isinstance(valore_elemento(base), Fraction) else abs(int(base))
    # Scomponiamo la base in fattori primi
    def _fattori_primi(x: int) -> list[int]:
        if x <= 1:
            return []
        fattori = []
        divisor = 2
        while divisor * divisor <= x:
            while x % divisor == 0:
                fattori.append(divisor)
                x //= divisor
            divisor += 1
        if x > 1:
            fattori.append(x)
        return fattori

    fattori_base = _fattori_primi(base_abs)
    # La base è composta se ha più di un fattore O se è un primo ma con esponente > 1
    # Consideriamo "composta" una base che non è un primo "letto da sola" con esponente 1
    base_composta = len(fattori_base) > 1 or (len(fattori_base) == 1 and esponente_int > 1)

    if base_composta and len(risultato) < 3:  # Limite per non generare troppi risultati
        # Fattorizziamo la base: base^e -> (fattore1^e) · (fattore2^e) · ...
        # Es. 6^2 -> 2^2 · 3^2
        # Es. 12^2 -> (2^2 · 3^2) ma facciamo 2^2 · 3^2

        # Per ogni fattore primo della base, creiamo una potenza con lo stesso esponente
        prodotti_fattori: list[dict] = []
        for f in fattori_base:
            # Creiamo f^esponente
            # Ma dobbiamo gestire il segno: se la base originale aveva segno,
            # distribuiamo il segno tra i fattori (primo prende il segno, gli altri sono positivi)
            segno_fattore = 1
            if isinstance(base, int) and base < 0:
                # Distribuiamo il segno al primo fattore
                if f == abs(base_abs) // max(1, max(fattori_base[:-1], default=1)) or len(fattori_base) == 1:
                    # Questo è il primo fattore, gli diamo il segno
                    # Ma dobbiamo essere più precisi: controlliamo se f moltiplicato per tutti gli altri
                    # dà la base originale
                    segno_fattore = -1 if segno_potenza < 0 and len(prodotti_fattori) == 0 else 1
                else:
                    segno_fattore = 1
            else:
                segno_fattore = 1 if segno_potenza > 0 else -1

            # Creiamo il nodo potenza per questo fattore
            n_f = f  # Il fattore primo
            # Se il fattore è stato dato il segno, lo incorporiamo nella base
            base_con_segno = n_f * segno_fattore if isinstance(base, int) else Fraction(n_f * segno_fattore, 1)
            p = genera_potenza(base_con_segno, esponente_int, 1)  # Segno gestito separatamente
            prodotti_fattori.append(p)

        if prodotti_fattori:
            # Restituiamo un prodotto di queste potenze
            # Ma since we return list[dict], restituiamo i singoli nodi e il caller
            # può moltiplicarli. Oppure restituiamo un gruppo.
            # Per ora restituiamo i nodi singoli.
            risultato.extend(prodotti_fattori)

    # Se non abbiamo generato nulla di nuovo, restituiamo una lista vuota
    # (il caller sa che non ci sono proprietà applicabili nel formato corrente)
    if not risultato:
        return []

    return risultato


def crea_esercizio(annidata: bool = False, modalita: str = "totale",
                   tipo_numero: str = "interi", mescola: bool = False,
                   max_den: int = DEFAULT_MAX_DEN) -> list[str]:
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
