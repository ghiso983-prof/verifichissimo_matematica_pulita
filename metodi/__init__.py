"""API pubbliche dei quattro moduli matematici condivisi."""

from .calcoli import numero, prodotto, gruppo, valore_elemento, calcolo_totale, frac
from .generazione import (
    casuale_intero,
    casuale_frazione,
    genera_intero,
    genera_frazione,
    genera_prodotto_interi,
    genera_prodotto_frazioni,
    genera_espressione,
    genera_annidata,
    crea_esercizio,
    shuffle_espressione,
)
from .svolgimento import svolgimento_passo_passo, svolgimento_stesso_livello
from .visualizzazione import (
    mn, mo, mat, riga, parentesi,
    normalizza_matematica_html, mostra_espressione,
    frazione, numero_semplificato, frazione_annotata,
    frac_mathml, frac_con_segno_mathml, frac_testo,
)

__all__ = [
    "numero", "prodotto", "gruppo", "valore_elemento", "calcolo_totale", "frac",
    "casuale_intero", "casuale_frazione", "genera_intero", "genera_frazione",
    "genera_prodotto_interi", "genera_prodotto_frazioni",
    "genera_espressione", "genera_annidata", "crea_esercizio", "shuffle_espressione",
    "svolgimento_passo_passo", "svolgimento_stesso_livello",
    "mn", "mo", "mat", "riga", "parentesi",
    "normalizza_matematica_html", "mostra_espressione",
    "frazione", "numero_semplificato", "frazione_annotata",
    "frac_mathml", "frac_con_segno_mathml", "frac_testo",
]
