"""Costruttori di nodi e valutazione esatta delle espressioni intere."""


def numero(valore: int) -> dict:
    """Crea un nodo numerico intero.

    Parametri:
        valore: int - Numero intero da conservare nel nodo.

    Restituisce:
        dict - Dizionario del tipo ``numero``.

    Esempio:
        numero(3) restituisce {"tipo": "numero", "valore": 3}
    """
    return {"tipo": "numero", "valore": int(valore)}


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
        return numero(x["valore"])
    if tipo == "prodotto":
        return prodotto(*x["fattori"])
    if tipo == "gruppo":
        return gruppo(x["elementi"], x.get("segno", 1))
    raise ValueError("Tipo di elemento non riconosciuto: " + str(tipo))


def _semplifica_gruppo(gruppo_nodo: dict) -> dict:
    elementi = [_copia_elemento(x) for x in gruppo_nodo["elementi"]]
    if len(elementi) == 1 and elementi[0]["tipo"] == "numero":
        valore = elementi[0]["valore"]
        if gruppo_nodo.get("segno", 1) < 0:
            valore = -valore
        return numero(valore)
    return gruppo(elementi, gruppo_nodo.get("segno", 1))


def _semplifica_prodotto(prodotto_nodo: dict) -> dict:
    fattori = [_copia_elemento(x) for x in prodotto_nodo["fattori"]]
    if all(x["tipo"] == "numero" for x in fattori):
        valore = 1
        for fattore in fattori:
            valore *= int(fattore["valore"])
        return numero(valore)
    return prodotto(*fattori)


def _valore_intero_elemento(x: dict) -> int:
    tipo = x["tipo"]
    if tipo == "numero":
        return int(x["valore"])
    if tipo == "prodotto":
        valore = 1
        for fattore in x["fattori"]:
            valore *= _valore_intero_elemento(fattore)
        return valore
    if tipo == "gruppo":
        valore = calcolo_totale(x["elementi"])
        return (-1 if x.get("segno", 1) < 0 else 1) * valore
    raise TypeError("Elemento non appartenente al generatore intero corrente.")


def valore_elemento(elemento: dict) -> int:
    """Valuta un nodo numerico intero.

    Parametri:
        elemento: dict - Nodo ``numero``, ``prodotto`` o ``gruppo``.

    Restituisce:
        int - Valore intero dell'elemento.

    Esempio:
        valore_elemento(prodotto(numero(-2), numero(3))) restituisce -6
    """
    return _valore_intero_elemento(elemento)


def calcolo_totale(vettore: list[dict]) -> int:
    """Somma i valori interi di una sequenza di nodi.

    Parametri:
        vettore: list[dict] - Sequenza di nodi da sommare.

    Restituisce:
        int - Somma esatta dei valori.

    Esempio:
        calcolo_totale([numero(2), numero(-5)]) restituisce -3
    """
    return sum(valore_elemento(x) for x in vettore)
