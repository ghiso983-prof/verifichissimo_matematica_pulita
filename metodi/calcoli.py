"""Costruttori di nodi e valutazione esatta delle espressioni intere e frazioni."""

from __future__ import annotations

import math
from fractions import Fraction


def numero(valore: int | frac) -> dict:
    """Crea un nodo numerico intero o frazione.

    Parametri:
        valore: int | frac - Numero intero oppure istanza ``frac`` da conservare.

    Restituisce:
        dict - Dizionario del tipo ``numero`` o ``frac``.

    Esempio:
        numero(3) restituisce {"tipo": "numero", "valore": 3}
    """
    if isinstance(valore, frac):
        return {
            "tipo": "frac",
            "n": int(valore.n),
            "d": int(valore.d),
            "segno": int(valore.segno),
        }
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
        elementi: list - Nodi contenuti nel gruppo.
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


def _copia_elemento(x: object) -> object:
    if isinstance(x, frac):
        return frac(x.segno * x.n, x.d)
    tipo = x["tipo"]
    if tipo == "numero":
        return numero(x["valore"])
    if tipo == "prodotto":
        return prodotto(*x["fattori"])
    if tipo == "gruppo":
        return gruppo(x["elementi"], x.get("segno", 1))
    if tipo == "frac":
        return {
            "tipo": "frac",
            "n": int(x.get("n", 0)),
            "d": int(x.get("d", 1)),
            "segno": int(x.get("segno", 1)),
        }
    raise ValueError("Tipo di elemento non riconosciuto: " + str(tipo))


def _semplifica_gruppo(gruppo_nodo: dict) -> dict:
    elementi = [_copia_elemento(x) for x in gruppo_nodo["elementi"]]
    if (
        len(elementi) == 1
        and not isinstance(elementi[0], frac)
        and elementi[0]["tipo"] == "numero"
    ):
        valore = elementi[0]["valore"]
        if gruppo_nodo.get("segno", 1) < 0:
            valore = -valore
        return numero(valore)
    return gruppo(elementi, gruppo_nodo.get("segno", 1))


def _semplifica_prodotto(prodotto_nodo: dict) -> dict:
    fattori = [_copia_elemento(x) for x in prodotto_nodo["fattori"]]
    if all(
        isinstance(fattore, dict) and fattore.get("tipo") == "numero"
        for fattore in fattori
    ):
        valore = 1
        for fattore in fattori:
            valore *= int(fattore["valore"])
        return numero(valore)
    return prodotto(*fattori)


# ---------------------------------------------------------------------------
# Frazioni esatte
# ---------------------------------------------------------------------------


def _as_fraction(valore):
    """Converte un numero supportato in fractions.Fraction senza approssimare."""
    if isinstance(valore, frac):
        return Fraction(valore.segno * valore.n, valore.d)
    if isinstance(valore, Fraction):
        return valore
    if isinstance(valore, bool):
        return Fraction(int(valore), 1)
    if isinstance(valore, int):
        return Fraction(valore, 1)
    if isinstance(valore, float):
        return Fraction(str(valore))
    if isinstance(valore, str):
        return Fraction(valore.replace(",", "."))
    raise TypeError(f"Tipo numerico non supportato: {type(valore).__name__}")


def _interi_da_valore(valore):
    """Restituisce (numeratore, denominatore) interi senza ridurre.

    A differenza di ``_as_fraction``, questa funzione non semplifica:
    ``frac(2, 4)`` resta ``(2, 4)``. È usata solo per costruire le frazioni,
    non per i confronti numerici.
    """
    if isinstance(valore, frac):
        return valore.segno * valore.n, valore.d
    if isinstance(valore, Fraction):
        return valore.numerator, valore.denominator
    if isinstance(valore, bool):
        return int(valore), 1
    if isinstance(valore, int):
        return valore, 1
    if isinstance(valore, float):
        frazione = Fraction(str(valore))
        return frazione.numerator, frazione.denominator
    if isinstance(valore, str):
        frazione = Fraction(valore.replace(",", "."))
        return frazione.numerator, frazione.denominator
    raise TypeError(f"Tipo numerico non supportato: {type(valore).__name__}")


def _segno_n_d(valore):
    """Restituisce (segno, numeratore positivo, denominatore positivo)."""
    numeratore, denominatore = _interi_da_valore(valore)
    segno = -1 if numeratore < 0 else 1
    return segno, abs(int(numeratore)), abs(int(denominatore))


def mcd(n1, n2):
    """Massimo comune divisore non negativo di due interi."""
    n1 = int(n1)
    n2 = int(n2)
    risultato = math.gcd(n1, n2)
    return risultato if risultato != 0 else 1


class frac:
    """Frazione esatta che conserva numeratore e denominatore originali.

    ``n`` è il numeratore positivo, ``d`` il denominatore positivo e ``segno``
    vale 1 oppure -1. A differenza della versione storica, la costruzione non
    riduce la frazione: ``frac(2, 4)`` resta ``2/4``.

    Quando il numeratore risulta nullo la frazione si normalizza a ``0/1`` con
    segno positivo. ``semplifica()`` usa il massimo comune divisore, cioè lo
    stesso algoritmo prima applicato automaticamente, ma restituisce una
    **nuova** frazione e non modifica l'istanza, coerentemente con
    ``FrazioneAlgebrica.semplifica()``.

    Gli attributi ``m``, ``ms`` e ``msp`` sono frammenti MathML:

    - ``m``: valore senza segno;
    - ``ms``: valore con segno esplicito;
    - ``msp``: valore con il solo eventuale segno meno.

    La classe opera esclusivamente sui dati numerici: la costruzione dei tag
    HTML/MathML e' delegata alle funzioni di ``metodi.visualizzazione``.
    """

    __hash__ = None

    def __init__(self, n, d=1):
        numeratore_n, denominatore_n = _interi_da_valore(n)
        numeratore_d, denominatore_d = _interi_da_valore(d)

        if numeratore_d == 0 or denominatore_d == 0:
            raise ZeroDivisionError("Il denominatore di una frazione non può essere zero.")

        numeratore = numeratore_n * denominatore_d
        denominatore = denominatore_n * numeratore_d
        if denominatore < 0:
            numeratore = -numeratore
            denominatore = -denominatore

        self.n = abs(int(numeratore))
        self.d = int(denominatore)
        self.segno = -1 if numeratore < 0 else 1

        if self.n == 0:
            self.d = 1
            self.segno = 1

        self._semplificazione = None

    @property
    def m(self):
        """Frammento MathML senza segno della frazione."""
        from .visualizzazione import frac_mathml
        return frac_mathml(self)

    @property
    def ms(self):
        """Frammento MathML con segno esplicito della frazione."""
        from .visualizzazione import frac_con_segno_mathml
        return frac_con_segno_mathml(self, esplicito=True)

    @property
    def msp(self):
        """Frammento MathML con il solo eventuale segno meno della frazione."""
        from .visualizzazione import frac_con_segno_mathml
        return frac_con_segno_mathml(self, esplicito=False)

    @property
    def val(self):
        """Testo della frazione con segno, senza stile HTML."""
        from .visualizzazione import frac_testo
        return frac_testo(self, con_segno=True, html=False)

    @property
    def vale(self):
        """Testo della frazione senza segno, senza stile HTML."""
        from .visualizzazione import frac_testo
        return frac_testo(self, con_segno=False, html=False)

    @property
    def t(self):
        """Testo della frazione con segno, con stile HTML."""
        from .visualizzazione import frac_testo
        return frac_testo(self, con_segno=True, html=True)

    @property
    def ts(self):
        """Testo della frazione senza segno, con stile HTML."""
        from .visualizzazione import frac_testo
        return frac_testo(self, con_segno=False, html=True)

    def _frazione(self):
        """Restituisce il valore esatto della frazione come Fraction."""
        return Fraction(self.segno * self.n, self.d)

    @classmethod
    def _da_fraction(cls, valore):
        """Costruisce una frazione a partire da un valore esatto."""
        valore = Fraction(valore)
        return cls(valore.numerator, valore.denominator)

    def semplifica(self):
        """Restituisce una nuova frazione ridotta; non modifica ``self``.

        Usa ``mcd``, lo stesso algoritmo di riduzione impiegato
        automaticamente dalla versione storica durante la creazione.
        La nuova istanza conserva i dati della semplificazione, così le
        librerie possono produrre la rappresentazione con i termini barrati.
        """
        divisore = mcd(self.n, self.d)
        nuovo_n = self.n // divisore
        nuovo_d = self.d // divisore
        risultato = frac(self.segno * nuovo_n, nuovo_d)
        risultato._semplificazione = {
            "n": self.n,
            "d": self.d,
            "n_nuovo": nuovo_n,
            "d_nuovo": nuovo_d,
            "divisore": divisore,
            "segno": self.segno,
        }
        return risultato

    def m_semplificazione(self, lato_n="destra", lato_d="destra"):
        """MathML della frazione con i termini originari barrati.

        Disponibile solo sulle frazioni ottenute da ``semplifica()``.
        Negli apici/pedici compare il risultato della divisione, non il
        divisore. ``lato_n`` e ``lato_d`` accettano ``destra`` o ``sinistra``.
        """
        info = self._semplificazione
        if not info:
            return self.m
        from .visualizzazione import frazione_annotata
        return frazione_annotata(
            info["n"],
            info["d"],
            info["n_nuovo"],
            info["d_nuovo"],
            lato_n=lato_n,
            lato_d=lato_d,
        )

    def abs(self):
        """Restituisce la frazione senza segno."""
        return frac(self.n, self.d)

    def rad_sem(self):
        """Restituisce [fattore esterno, radicando] per la radice semplificata."""
        if self.segno < 0:
            raise ValueError("La radice quadrata reale di una frazione negativa non è definita.")
        nn = semplifica_radice(self.n)
        dd = semplifica_radice(self.d)
        return [frac(nn[0], dd[0]), frac(nn[1], dd[1])]

    def radic(self):
        """Restituisce True se la radice quadrata e' definita per la frazione."""
        return self.segno >= 0 and radicabile(self.n) and radicabile(self.d)

    def pot(self, n):
        """Elevazione per un esponente intero."""
        return self ** n

    def __add__(self, altro):
        """Somma con un numero o un'altra frazione esatta."""
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * self.n * d2 + segno2 * n2 * self.d
        return frac(numeratore, self.d * d2)

    def __radd__(self, altro):
        """Sommata inversa: ``altro + self``."""
        return self + altro

    def __sub__(self, altro):
        """Sottrazione da un numero o da un'altra frazione esatta."""
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * self.n * d2 - segno2 * n2 * self.d
        return frac(numeratore, self.d * d2)

    def __rsub__(self, altro):
        """Sottrazione inversa: ``altro - self``."""
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = segno2 * n2 * self.d - self.segno * self.n * d2
        return frac(numeratore, d2 * self.d)

    def __mul__(self, altro):
        """Moltiplicazione con un numero o un'altra frazione esatta."""
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = self.segno * segno2 * self.n * n2
        return frac(numeratore, self.d * d2)

    def __rmul__(self, altro):
        """Moltiplicazione inversa: ``altro * self``."""
        return self * altro

    def __truediv__(self, altro):
        """Divisione con un numero o un'altra frazione esatta."""
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        if n2 == 0:
            raise ZeroDivisionError("Divisione per zero.")
        numeratore = self.segno * segno2 * self.n * d2
        return frac(numeratore, self.d * n2)

    def __rtruediv__(self, altro):
        """Divisione inversa: ``altro / self``."""
        if self.n == 0:
            raise ZeroDivisionError("Divisione per zero.")
        try:
            segno2, n2, d2 = _segno_n_d(altro)
        except TypeError:
            return NotImplemented
        numeratore = segno2 * n2 * self.d
        return frac(numeratore, self.segno * self.n * d2)

    def __div__(self, altro):
        """Divisione classica, alias di ``__truediv__``."""
        return self.__truediv__(altro)

    def __neg__(self):
        """Restituisce la frazione con segno opposto."""
        return frac(-self.segno * self.n, self.d)

    def __pos__(self):
        """Restituisce la frazione senza cambiare segno."""
        return frac(self.segno * self.n, self.d)

    def __abs__(self):
        """Restituisce la frazione senza segno."""
        return self.abs()

    def __pow__(self, esponente):
        """Elevazione a un esponente intero."""
        if not isinstance(esponente, int):
            raise TypeError("L'esponente di una frazione deve essere un intero.")
        if esponente < 0 and self.n == 0:
            raise ZeroDivisionError("Zero non può essere elevato a un esponente negativo.")
        if esponente >= 0:
            return frac((self.segno * self.n) ** esponente, self.d ** esponente)
        k = -esponente
        segno = self.segno if k % 2 else 1
        return frac(segno * self.d ** k, self.n ** k)

    def __eq__(self, altro):
        """Confronta due valori esatti."""
        try:
            return self._frazione() == _as_fraction(altro)
        except (TypeError, ValueError, ZeroDivisionError):
            return False

    def __lt__(self, altro):
        """Confronta due valori esatti."""
        return self._frazione() < _as_fraction(altro)

    def __le__(self, altro):
        """Confronta due valori esatti."""
        return self._frazione() <= _as_fraction(altro)

    def __gt__(self, altro):
        """Confronta due valori esatti."""
        return self._frazione() > _as_fraction(altro)

    def __ge__(self, altro):
        """Confronta due valori esatti."""
        return self._frazione() >= _as_fraction(altro)

    def __float__(self):
        """Restituisce il valore della frazione come float."""
        return float(self._frazione())

    def __int__(self):
        """Restituisce il valore della frazione come intero."""
        return int(self._frazione())

    def __bool__(self):
        """Restituisce True se la frazione non e' zero."""
        return self.n != 0

    def __str__(self):
        """Restituisce la rappresentazione testuale della frazione."""
        if self.d == 1:
            return str(-self.n if self.segno < 0 else self.n)
        return f"{'-' if self.segno < 0 else ''}{self.n}/{self.d}"

    def __repr__(self):
        """Restituisce una rappresentazione compatibile con il costruttore."""
        return f"frac({self.segno * self.n}, {self.d})"


def radicabile(n):
    """Restituisce True se n e' un quadrato perfetto non negativo."""
    if not isinstance(n, int) or n < 0:
        return False
    radice = math.isqrt(n)
    return radice * radice == n


def semplifica_radice(n):
    """Restituisce [fattore esterno, radicando] per la radice semplificata."""
    if not isinstance(n, int) or n < 0:
        raise ValueError("Il radicando deve essere un intero non negativo.")
    if n == 0:
        return [1, 0]

    esterno = 1
    interno = n
    for candidato in range(math.isqrt(interno), 1, -1):
        quadrato = candidato * candidato
        while interno % quadrato == 0:
            esterno *= candidato
            interno //= quadrato
    return [esterno, interno]


# ---------------------------------------------------------------------------
# Valutazione esatta delle espressioni
# ---------------------------------------------------------------------------


def _valore_intero_elemento(x: object) -> object:
    """Valuta un numero, un nodo o una frazione fino al valore intero esatto.

    Parametri:
        x: object - Intero, frazione ``frac`` o nodo da valutare.

    Restituisce:
        object - Valore intero se esatto, altrimenti frazione esatta.
    """
    valore: object
    if isinstance(x, frac):
        valore = x._frazione()
    elif isinstance(x, dict):
        tipo = x.get("tipo")
        if tipo == "numero":
            valore = Fraction(int(x["valore"]), 1)
        elif tipo == "prodotto":
            valore = Fraction(1)
            for fattore in x["fattori"]:
                valore = valore * _valore_intero_elemento(fattore)
        elif tipo == "gruppo":
            valore = calcolo_totale(x["elementi"])
            valore = (-1 if x.get("segno", 1) < 0 else 1) * valore
        elif tipo == "frac":
            valore = Fraction(int(x.get("segno", 1)) * int(x.get("n", 0)), int(x.get("d", 1)))
        else:
            raise TypeError("Elemento non appartenente al generatore intero corrente.")
    elif isinstance(x, int) and not isinstance(x, bool):
        valore = Fraction(x, 1)
    else:
        raise TypeError("Elemento non appartenente al generatore intero corrente.")

    if isinstance(valore, Fraction) and valore.denominator == 1:
        return int(valore)
    return valore


def valore_elemento(elemento: int | frac | dict) -> int:
    """Valuta un nodo numerico intero o una frazione esatta.

    Parametri:
        elemento: int | frac | dict - Intero, frazione ``frac`` o nodo
            ``numero``, ``prodotto``, ``gruppo`` o ``frac``.

    Restituisce:
        int - Valore intero dell'elemento; una frazione esatta se il valore
        non e' intero.

    Esempio:
        valore_elemento(prodotto(numero(-2), numero(3))) restituisce -6
    """
    if isinstance(elemento, (frac, dict)):
        return _valore_intero_elemento(elemento)
    if isinstance(elemento, int) and not isinstance(elemento, bool):
        return int(elemento)
    raise TypeError("Elemento non appartenente al generatore intero corrente.")


def calcolo_totale(vettore: list) -> int:
    """Somma i valori interi di una sequenza di nodi.

    Parametri:
        vettore: list - Sequenza di nodi da sommare.

    Restituisce:
        int - Somma esatta dei valori; una frazione esatta se la somma non e' intera.

    Esempio:
        calcolo_totale([numero(2), numero(-5)]) restituisce -3
    """
    totale = sum(valore_elemento(x) for x in vettore)
    if isinstance(totale, Fraction) and totale.denominator == 1:
        return int(totale)
    return totale
