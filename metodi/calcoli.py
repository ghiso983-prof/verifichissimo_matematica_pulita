"""Costruttori di nodi e valutazione esatta di espressioni intere e frazionarie."""

from __future__ import annotations

from fractions import Fraction


def numero(valore: int | Fraction) -> dict:
    """Crea un nodo numerico intero oppure un nodo frazionario esatto.

    Quando il valore e' una ``Fraction`` con denominatore diverso da uno, il
    nodo conserva numeratore, denominatore e segno in forma non ridotta, cosi'
    la frazione puo' essere mostrata prima della semplificazione e ridotta in
    un passaggio dedicato.

    Parametri:
        valore: int | Fraction - Numero intero oppure frazione esatta.

    Restituisce:
        dict - Nodo ``numero`` per gli interi, nodo ``frac`` per le frazioni.

    Esempio:
        numero(Fraction(6, 4)) restituisce {"tipo": "frac", "n": 6, "d": 4, "segno": 1}
    """
    if isinstance(valore, Fraction):
        if valore.denominator == 1:
            return {"tipo": "numero", "valore": int(valore.numerator)}
        segno = -1 if valore.numerator < 0 else 1
        return frazione_nodo(abs(int(valore.numerator)), int(valore.denominator), segno)
    if isinstance(valore, bool) or not isinstance(valore, int):
        raise TypeError("Il valore di un nodo numerico deve essere int o Fraction.")
    return {"tipo": "numero", "valore": int(valore)}


def _numero_esatto(valore: int | Fraction) -> dict:
    """Crea un nodo ``numero`` che conserva anche un valore frazionario.

    Serve alla compatibilità con le librerie VLB storiche che considerano
    concluso uno svolgimento solo quando il vettore contiene un nodo
    ``numero``. Il rendering continua a usare ``mfrac`` grazie al valore
    ``Fraction`` conservato nel nodo.
    """
    if isinstance(valore, Fraction):
        if valore.denominator == 1:
            return numero(int(valore))
        return {"tipo": "numero", "valore": valore}
    return numero(valore)


def frazione_nodo(numeratore: int, denominatore: int, segno: int = 1,
                  barrato: bool = False) -> dict:
    """Crea un nodo frazione senza ridurre numeratore e denominatore.

    Il nodo conserva i termini originali: la riduzione avviene soltanto nello
    svolgimento didattico. Il denominatore resta sempre positivo e il segno
    della frazione e' memorizzato separatamente.

    Parametri:
        numeratore: int - Numeratore non negativo della frazione.
        denominatore: int - Denominatore positivo della frazione.
        segno: int - Segno della frazione, positivo o negativo.
        barrato: bool - Se vero il nodo e' gia' destinato alla barratura.

    Restituisce:
        dict - Nodo del tipo ``frac`` con chiavi ``n``, ``d`` e ``segno``.

    Esempio:
        frazione_nodo(6, 8) restituisce {"tipo": "frac", "n": 6, "d": 8, "segno": 1}
    """
    if isinstance(numeratore, bool) or not isinstance(numeratore, int):
        raise TypeError("Il numeratore deve essere un intero.")
    if isinstance(denominatore, bool) or not isinstance(denominatore, int):
        raise TypeError("Il denominatore deve essere un intero.")
    if denominatore == 0:
        raise ZeroDivisionError("Il denominatore di una frazione non puo' essere zero.")
    if numeratore < 0:
        numeratore = -numeratore
        segno = -segno
    if denominatore < 0:
        denominatore = -denominatore
        segno = -segno
    nodo = {
        "tipo": "frac",
        "n": int(numeratore),
        "d": int(denominatore),
        "segno": 1 if segno >= 0 else -1,
    }
    if numeratore == 0:
        nodo["segno"] = 1
    if barrato:
        nodo["barrato"] = True
    return nodo


def prodotto(*fattori: dict) -> dict:
    """Crea un nodo prodotto a partire dai fattori.

    Parametri:
        *fattori: dict - Nodi numerici o composti da moltiplicare.

    Restituisce:
        dict - Dizionario del tipo ``prodotto``.

    Esempio:
        prodotto(numero(2), numero(-3))
    """
    return {"tipo": "prodotto", "fattori": [_copia_elemento(x) for x in fattori]}


def gruppo(elementi: list[dict], segno: int = 1) -> dict:
    """Crea un gruppo di elementi con un segno esterno.

    Parametri:
        elementi: list[dict] - Nodi contenuti nel gruppo.
        segno: int - Segno positivo o negativo del gruppo.

    Restituisce:
        dict - Dizionario del tipo ``gruppo``.

    Esempio:
        gruppo([numero(2), numero(3)], segno=-1)
    """
    return {
        "tipo": "gruppo",
        "segno": 1 if segno >= 0 else -1,
        "elementi": [_copia_elemento(x) for x in elementi],
    }


def _copia_elemento(x: dict) -> dict:
    tipo = x["tipo"]
    if tipo == "numero":
        copia = _numero_esatto(x["valore"])
    elif tipo == "frac":
        copia = frazione_nodo(
            int(x.get("n", 0)),
            int(x.get("d", 1)),
            int(x.get("segno", 1)),
            bool(x.get("barrato", False)),
        )
    elif tipo == "prodotto":
        copia = prodotto(*x["fattori"])
    elif tipo == "gruppo":
        copia = gruppo(x["elementi"], x.get("segno", 1))
    elif tipo == "potenza":
        from .generazione import genera_potenza
        copia = genera_potenza(
            x["base"], x["esponente"], x.get("segno_potenza", 1)
        )
    else:
        raise ValueError("Tipo di elemento non riconosciuto: " + str(tipo))
    if x.get("barrato"):
        copia["barrato"] = True
    return copia


def _semplifica_gruppo(gruppo_nodo: dict) -> dict:
    elementi = [_copia_elemento(x) for x in gruppo_nodo["elementi"]]
    if len(elementi) == 1:
        valore = valore_elemento(elementi[0])
        if gruppo_nodo.get("segno", 1) < 0:
            valore = -valore
        return numero(valore)
    return gruppo(elementi, gruppo_nodo.get("segno", 1))


def _semplifica_prodotto(prodotto_nodo: dict) -> dict:
    fattori = [_copia_elemento(x) for x in prodotto_nodo["fattori"]]
    if all(
        isinstance(fattore, dict) and fattore.get("tipo") in ("numero", "frac")
        for fattore in fattori
    ):
        return numero(valore_elemento(prodotto_nodo))
    return prodotto(*fattori)


def _valore_intero_elemento(x: object) -> int | Fraction:
    if isinstance(x, Fraction):
        valore = x
    elif isinstance(x, dict):
        tipo = x.get("tipo")
        if tipo == "numero":
            contenuto = x.get("valore", 0)
            valore = (
                contenuto
                if isinstance(contenuto, Fraction)
                else Fraction(int(contenuto), 1)
            )
        elif tipo == "frac":
            valore = Fraction(
                int(x.get("segno", 1)) * int(x.get("n", 0)),
                int(x.get("d", 1)),
            )
        elif tipo == "prodotto":
            valore = Fraction(1)
            for fattore in x["fattori"]:
                valore = valore * _valore_intero_elemento(fattore)
        elif tipo == "gruppo":
            valore = calcolo_totale(x["elementi"])
            if x.get("segno", 1) < 0:
                valore = -valore
        elif tipo == "potenza":
            # Potenza: (base^esponente) * segno_potenza
            # segno_potenza è un segno ESTERNO applicato DOPO l'esponente
            # Es. (-2)^3: base=-2, esponente=3, segno_potenza=1 -> -8
            # Es. -(2^3): base=2, esponente=3, segno_potenza=-1 -> -8
            # Es. -2^2: base=2, esponente=2, segno_potenza=-1 -> -4
            base = valore_elemento(x["base"])
            esponente = int(x["esponente"])
            segno_potenza = x.get("segno_potenza", 1)
            # Calcola base^esponente per primo
            val_potenza = base ** esponente
            # Applica il segno esterno DOPO l'esponenziazione
            if segno_potenza < 0:
                val_potenza = -val_potenza
            valore = val_potenza
        else:
            raise TypeError("Elemento non appartenente al generatore corrente.")
    elif isinstance(x, int) and not isinstance(x, bool):
        valore = Fraction(int(x), 1)
    elif isinstance(x, Fraction):
        valore = x
    else:
        raise TypeError("Elemento non appartenente al generatore corrente.")
    if not isinstance(valore, Fraction):
        valore = Fraction(valore)
    return int(valore) if valore.denominator == 1 else valore


def valore_elemento(elemento: int | Fraction | dict) -> int | Fraction:
    """Valuta un nodo numerico intero o frazionario in modo esatto.

    Tutte le operazioni interne usano ``fractions.Fraction``. Il risultato
    torna a essere un intero soltanto quando il denominatore finale vale uno.

    Parametri:
        elemento: int | Fraction | dict - Valore o nodo ``numero``, ``frac``,
            ``prodotto`` oppure ``gruppo``.

    Restituisce:
        int | Fraction - Valore esatto dell'elemento.

    Esempio:
        valore_elemento(frazione_nodo(3, 4)) restituisce Fraction(3, 4)
    """
    if isinstance(elemento, (dict, Fraction)):
        return _valore_intero_elemento(elemento)
    if isinstance(elemento, int) and not isinstance(elemento, bool):
        return int(elemento)
    raise TypeError("Elemento non appartenente al generatore corrente.")


def calcolo_totale(vettore: list[int | Fraction | dict]) -> int | Fraction:
    """Somma i valori esatti di una sequenza di nodi.

    Parametri:
        vettore: list[int | Fraction | dict] - Sequenza di nodi da sommare.

    Restituisce:
        int | Fraction - Somma esatta; intero se il denominatore finale e' uno.

    Esempio:
        calcolo_totale([numero(2), frazione_nodo(1, 2)]) restituisce Fraction(5, 2)
    """
    totale = Fraction(0)
    for elemento in vettore:
        totale += Fraction(valore_elemento(elemento))
    return int(totale) if totale.denominator == 1 else totale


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
    from .generazione import espandi_con_divisione, frazione_nodo, numero, prodotto
    from fractions import Fraction
    import random

    if isinstance(valore, Fraction):
        n = abs(int(valore.numerator))
        d = abs(int(valore.denominator))
    elif isinstance(valore, int) and not isinstance(valore, bool):
        n = abs(valore)
        d = 1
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
        # Costruisci un prodotto di nodi interi dai fattori primi
        random.shuffle(fattori_n)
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
    tutti_i_fattori = _fattori_primi(n) + _fattori_primi(d)
    if len(tutti_i_fattori) < 2:
        # Non c'è abbastanza fattori per una scomposizione interessante
        return numero(valore) if d == 1 else frazione_nodo(n, d)

    # Scegli un fattore composto k moltiplicando i primi a caso
    random.shuffle(tutti_i_fattori)
    k = 1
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
    random.shuffle(fattori_nuovo_n)
    random.shuffle(fattori_nuovo_d)

    # Crea i prodotti di fattori
    prodotti: list[dict] = []
    # Prima frazione
    val_n_1 = 1
    val_d_1 = 1
    meta_n = max(1, len(fattori_nuovo_n) // 2)
    meta_d = max(1, len(fattori_nuovo_d) // 2)
    for f in fattori_nuovo_n[:meta_n]:
        val_n_1 *= f
    for f in fattori_nuovo_d[:meta_d]:
        val_d_1 *= f
    if val_n_1 != 1 or val_d_1 != 1:
        prodotti.append(
            prodotto(frazione_nodo(val_n_1, val_d_1) if val_d_1 != 1 else numero(val_n_1))
        )

    # Seconda frazione con i fattori rimanenti
    val_n_2 = 1
    val_d_2 = 1
    for f in fattori_nuovo_n[meta_n:]:
        val_n_2 *= f
    for f in fattori_nuovo_d[meta_d:]:
        val_d_2 *= f
    if val_n_2 != 1 or val_d_2 != 1:
        prodotti.append(
            prodotto(frazione_nodo(val_n_2, val_d_2) if val_d_2 != 1 else numero(val_n_2))
        )

    # Verifica che il prodotto abbia il valore corretto
    val_calcolato = calcolo_totale(prodotti) if prodotti else Fraction(0)
    val_atteso = Fraction(n, d) * Fraction(k, k)
    if val_calcolato != val_atteso:
        # Fallback: restituisci semplicemente la frazione moltiplicata
        return frazione_nodo(nuovo_n, nuovo_d) if k != 1 else frazione_nodo(n, d)

    return prodotto(*prodotti)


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
    risultato = Fraction(val) *fatt /fatt
    return risultato
