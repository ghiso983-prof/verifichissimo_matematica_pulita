"""Collaudo completo delle librerie VLB sulle frazioni ``somme_prodotti_frazioni``.

Esegue, per ogni esercizio di entrambe le librerie collaudo, ``SEMI_PER_ESERCIZIO``
generazioni con semi deterministici e verifica:

* che il generatore restituisca una tripla ``[testo, soluzione, risultato]`` valida;
* che il risultato sia un valore numerico esatto e diverso da zero;
* che i denominatori dell'espressione e del risultato siano controllati;
* che i passaggi intermedi (modalità ``livelli``/``passo``) siano coerenti.

Eseguibile con::

    python tests/collaudo_vlib_frazioni.py
"""

from __future__ import annotations

import random
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Configurazione.librerie_vlib import analizza_file
from metodi import (
    calcolo_totale,
    genera_annidata,
    genera_espressione,
    mat,
    mn,
    mostra_espressione,
    riga,
    shuffle_espressione,
)
from metodi.svolgimento import _soluzione_passaggi
from metodi.visualizzazione import normalizza_matematica_html
from services.services import V2Services

NOMI_LIBRERIE = (
    "somme_prodotti_frazioni",
    "somme_prodotti_frazioni_shuffle",
)
SEMI_PER_ESERCIZIO = 20
MCM_CONTROLLATO = 60


ERRORI: list[str] = []
CONTROLLI = 0


def controlla(condizione: bool, messaggio: str) -> bool:
    global CONTROLLI
    CONTROLLI += 1
    if not condizione:
        ERRORI.append(messaggio)
    return bool(condizione)


def _fogliame(x) -> list[tuple[Fraction, int]]:
    """Restituisce (valore, denominatore) per ogni numero terminale dell'espressione."""
    if isinstance(x, dict):
        tipo = x.get("tipo")
        if tipo == "numero":
            return [(Fraction(int(x.get("valore") or 0), 1), 1)]
        if tipo == "frac":
            denominatore = int(x.get("d") or 1)
            valore = Fraction(int(x.get("segno", 1)) * int(x.get("n") or 0), denominatore)
            return [(valore, denominatore)]
        if tipo == "prodotto":
            fogliame: list[tuple[Fraction, int]] = []
            for fattore in x.get("fattori") or []:
                fogliame.extend(_fogliame(fattore))
            valore = Fraction(1)
            for valore_nodo, _ in fogliame:
                valore = valore * valore_nodo
            denominatore = fogliame[0][1] if fogliame else 1
            return [(valore, denominatore)]
        if tipo == "gruppo":
            fogliame = []
            for elemento in x.get("elementi") or []:
                fogliame.extend(_fogliame(elemento))
            if not fogliame:
                return [(Fraction(0), 1)]
            valore = fogliame[0][0]
            denominatore = fogliame[0][1]
            for valore_nodo, denominatore_nodo in fogliame[1:]:
                valore = valore + valore_nodo
                denominatore = max(denominatore, denominatore_nodo)
            segno = -1 if int(x.get("segno", 1)) < 0 else 1
            return [(segno * valore, denominatore)]
        return []
    if isinstance(x, Fraction):
        return [(x, x.denominator)]
    if isinstance(x, int) and not isinstance(x, bool):
        return [(Fraction(x, 1), 1)]
    return [(Fraction(0), 1)]


def verifica_valori(vettore: list, contesto: str) -> None:
    """Verifica assenza di zeri e denominatori controllati sui nodi terminali."""
    fogli = []
    for elemento in vettore:
        fogli.extend(_fogliame(elemento))
    for valore, denominatore in fogli:
        controlla(
            denominatore > 0 and denominatore <= MCM_CONTROLLATO,
            f"{contesto}: denominatore non controllato: {denominatore}",
        )
        controlla(
            valore != 0,
            f"{contesto}: zero indesiderato rilevato (valore {valore}).",
        )


def costruisci_vettore(dati: dict, mescola: bool) -> list:
    """Ricostruisce l'espressione coerente con i dati della libreria."""
    tipo = str(dati.get("tipo_numero") or "frazioni")
    vettore = (
        genera_annidata(tipo_numero=tipo)
        if dati.get("annidata")
        else genera_espressione(tipo_numero=tipo)
    )
    if mescola:
        vettore = shuffle_espressione(vettore)
    return vettore


def esegui_esercizio(
    nome_libreria: str,
    esercizio,
    info,
    seed: int,
) -> str | None:
    """Genera un esercizio con un seme; restituisce None oppure il messaggio di errore."""
    contesto = f"{nome_libreria} - {esercizio.nome} (sem {seed})"
    dati = dict(esercizio.dati)
    mescola = bool(dati.get("mescola")) or nome_libreria.endswith("_shuffle")
    modalita = str(dati.get("modalita") or "totale")

    random.seed(seed)
    try:
        output = info.funzione()
    except Exception as exc:
        return f"eccezione durante la generazione: {exc!r}"

    if not isinstance(output, (list, tuple)) or len(output) != 3:
        return f"attesa la tripla [testo, soluzione, risultato], ricevuta {type(output).__name__}"

    testo = str(output[0])
    soluzione = str(output[1])
    risultato = str(output[2])
    testo_pulito = normalizza_matematica_html(testo).strip()
    soluzione_pulita = normalizza_matematica_html(soluzione).strip()
    if not testo_pulito:
        return "testo vuoto."
    if not soluzione_pulita:
        return "soluzione vuota."

    try:
        valore = Fraction(risultato)
    except (ValueError, ZeroDivisionError):
        return f"risultato non numerico: {risultato!r}"
    if valore.denominator > MCM_CONTROLLATO:
        return f"denominatore del risultato non controllato: {valore.denominator}"
    if valore == 0:
        return f"zero indesiderato nel risultato {risultato}."

    vettore = costruisci_vettore(dati, mescola)
    verifica_valori(vettore, contesto)
    risultato_atteso = calcolo_totale(vettore)
    if Fraction(str(risultato)) != Fraction(str(risultato_atteso)):
        return f"risultato incoerente con l'espressione: {risultato} vs {risultato_atteso}"

    atteso_risultato = "<p>Risultato: " + mat(riga(mn(risultato_atteso))) + "</p>"
    if modalita == "totale":
        if soluzione_pulita != atteso_risultato:
            return f"in modalità totale la soluzione deve essere solo il risultato: {soluzione_pulita!r}"
    else:
        try:
            soluzione_attesa = _soluzione_passaggi(vettore, modalita) + atteso_risultato
        except Exception as exc:
            return f"passaggi non coerenti: {exc!r}"
        if soluzione_pulita != soluzione_attesa:
            return f"passaggi incoerenti con la ricostruzione: {soluzione_pulita!r}"

    return None


def main() -> int:
    servizi = V2Services()
    for avviso in servizi.avvisi:
        print("AVVISO: " + avviso)

    trovate: dict[str, object] = {
        Path(lib.percorso).stem: lib for lib in servizi.gestore.librerie
    }
    errori_caricamento = [
        f"{e['libreria']}: {e['errore']}"
        for e in servizi.gestore.errori_caricamento
    ]
    for nome in NOMI_LIBRERIE:
        if nome not in trovate:
            errori_caricamento.append("Libreria non caricata: " + nome)
    ERRORI.extend(errori_caricamento)

    totale_seme = 0
    uscite: list[tuple[str, str, int, str | None]] = []

    for nome in NOMI_LIBRERIE:
        lib = trovate.get(nome)
        percorso = servizi.gestore.cartella_librerie / "Matematica" / "Numeri casuali" / f"{nome}.vlib"
        if percorso is None:
            ERRORI.append(f"{nome}: file della libreria non trovato.")
            continue
        libreria = analizza_file(percorso)
        info_lib = lib
        esercizi_info = [
            es
            for livello, elenco in sorted(info_lib.livelli.items())
            for es in elenco
        ]
        print(f"LIBRERIA {nome}: {len(libreria.esercizi)} esercizi caricati")
        for indice, esercizio in enumerate(libreria.esercizi, start=1):
            info = next(
                (
                    es
                    for es in esercizi_info
                    if es.id_esercizio == f"es{indice}" and es.livello == "livellobase"
                ),
                None,
            )
            if info is None:
                ERRORI.append(f"{nome}: esercizio {indice} non collegato alla libreria caricata.")
                continue
            for seed in range(1, SEMI_PER_ESERCIZIO + 1):
                totale_seme += 1
                errore = esegui_esercizio(nome, esercizio, info, seed)
                uscite.append((nome, esercizio.nome, seed, errore))
                if errore:
                    ERRORI.append(f"{nome} - {esercizio.nome} (sem {seed}): {errore}")

    fallita = bool(ERRORI)
    print(f"COLLAUDO_VLIB_FRAZIONI: {'FALLITA' if fallita else 'OK'}")
    print(f"Controlli eseguiti: {CONTROLLI}")
    print(f"Generazioni collaudate: {totale_seme} ({SEMI_PER_ESERCIZIO} per ogni esercizio)")
    if fallita:
        per_libreria: dict[str, int] = {}
        for nome, _esercizio, _seed, errore in uscite:
            if errore:
                per_libreria[nome] = per_libreria.get(nome, 0) + 1
        for nome, numero in sorted(per_libreria.items()):
            print(f"ERRORI {nome}: {numero}")
        for errore in ERRORI[:80]:
            print("- " + errore)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
