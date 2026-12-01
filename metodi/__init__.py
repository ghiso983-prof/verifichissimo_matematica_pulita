"""API pubbliche dei quattro moduli matematici condivisi."""

from .calcoli import numero, prodotto, gruppo, valore_elemento, calcolo_totale
from .generazione import (
    casuale_intero,
    genera_intero,
    genera_prodotto_interi,
    genera_espressione,
    genera_annidata,
    crea_esercizio,
)
from .svolgimento import svolgimento_passo_passo, svolgimento_stesso_livello
from .visualizzazione import (
    mn, mo, mat, riga, parentesi,
    normalizza_matematica_html, mostra_espressione,
)

__all__ = [
    "numero", "prodotto", "gruppo", "valore_elemento", "calcolo_totale",
    "casuale_intero", "genera_intero", "genera_prodotto_interi",
    "genera_espressione", "genera_annidata", "crea_esercizio",
    "svolgimento_passo_passo", "svolgimento_stesso_livello",
    "mn", "mo", "mat", "riga", "parentesi",
    "normalizza_matematica_html", "mostra_espressione",
]
