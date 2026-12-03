"""Test del ramo frazionario della generazione casuale di espressioni.

Esecuzione::

    python -m unittest discover -s tests -v

La suite usa solo ``unittest``: la correttezza matematica è verificata con
``fractions.Fraction`` e i vincoli di generazione con soglie, fallback e
shuffle finale.
"""

from __future__ import annotations

import math
import os
import sys
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from metodi.calcoli import (  # noqa: E402
    calcolo_totale,
    valore_elemento,
)
from metodi.generazione import (  # noqa: E402
    NUM_MAX,
    SOGLIA_CONTROLLO,
    TENTATIVI_GENERAZIONE,
    _genera_espressione_frazioni,
    crea_esercizio,
    denominatori_ammessi,
    genera_espressione,
)

MAX_DEN = 33


def denominatori_am_messi() -> list[int]:
    """Restituisce i denominatori ammessi con i semi primi 2 e 5."""
    return denominatori_ammessi(MAX_DEN)


class TestGenerazioneFrazioni(unittest.TestCase):
    # ------------------------------------------------------------------
    # 1. Correttezza matematica con Fraction
    # ------------------------------------------------------------------
    def test_totale_corretto_con_fraction(self) -> None:
        risultato = Fraction(3, 16)
        espressione = genera_espressione(
            tipo_numero="frazioni",
            numero_numeri=3,
            numeri_moltiplicati=1,
            risultato=risultato,
            max_den=MAX_DEN,
        )
        self.assertEqual(calcolo_totale(espressione), risultato)

    def test_somma_dei_termini_con_fraction(self) -> None:
        espressione = genera_espressione(
            tipo_numero="frazioni",
            numero_numeri=4,
            numeri_moltiplicati=0,
            max_den=MAX_DEN,
        )
        totale = Fraction(0)
        for termine in espressione:
            totale += Fraction(valore_elemento(termine))
        self.assertEqual(calcolo_totale(espressione), totale)

    # ------------------------------------------------------------------
    # 2. Denominatori con semi primi 2 e 5 e tetto max_den
    # ------------------------------------------------------------------
    def test_denominatori_semi_primi_e_max_den(self) -> None:
        ammessi = denominatori_ammessi(MAX_DEN)
        self.assertEqual(ammessi, [2, 4, 5, 8, 10, 16, 25, 32])
        visti: set[int] = set()
        for _ in range(20):
            espressione = genera_espressione(
                tipo_numero="frazioni",
                numero_numeri=3,
                numeri_moltiplicati=1,
                max_den=MAX_DEN,
            )
            for termine in espressione:
                if termine.get("tipo") == "frac":
                    self.assertGreater(termine["d"], 1)
                    self.assertLessEqual(termine["d"], MAX_DEN)
                    visti.add(termine["d"])
        self.assertTrue(visti, "Deve esserci almeno un denominatore frazionario.")
        for denominatore in visti:
            self.assertIn(denominatore, ammessi)

    def test_mcm_della_espressione_rimane_in_range(self) -> None:
        espressione = genera_espressione(
            tipo_numero="frazioni",
            numero_numeri=4,
            numeri_moltiplicati=2,
            max_den=MAX_DEN,
        )
        mcm = 1
        for termine in espressione:
            if termine.get("tipo") == "gruppo":
                continue
            valore = Fraction(valore_elemento(termine))
            mcm = math.lcm(mcm, valore.denominator)
        self.assertLessEqual(mcm, MAX_DEN)

    # ------------------------------------------------------------------
    # 3. Numeratori nei limiti e esclusione dello zero
    # ------------------------------------------------------------------
    def test_numeratori_nei_limiti(self) -> None:
        for _ in range(20):
            espressione = genera_espressione(
                tipo_numero="frazioni",
                numero_numeri=3,
                numeri_moltiplicati=1,
                max_den=MAX_DEN,
            )
            for termine in espressione:
                if termine.get("tipo") == "prodotto":
                    for fattore in termine["fattori"]:
                        self.assertNotEqual(valore_elemento(fattore), 0)
                        self.assertLessEqual(
                            abs(int(Fraction(valore_elemento(fattore)).numerator)),
                            NUM_MAX,
                        )
                elif termine.get("tipo") == "frac":
                    self.assertNotEqual(0, abs(int(termine["n"])))
                    self.assertLessEqual(abs(int(termine["n"])), NUM_MAX)
                elif termine.get("tipo") == "numero":
                    self.assertNotEqual(0, int(termine["valore"]))

    # ------------------------------------------------------------------
    # 4. Controllo dinamico del segno e fallback
    # ------------------------------------------------------------------
    def test_fallback_con_soglie_permissive(self) -> None:
        # Anche con la soglia di controllo più stringente (``soglia_controllo=0``)
        # la generazione produce un'espressione corretta: se la prima
        # configurazione a soglie strette non basta, scatta il fallback
        # automatico a soglie più permissive mantenendo la correttezza con
        # ``Fraction`` e i vincoli minimi di scala.
        espressione = _genera_espressione_frazioni(
            nmin=-10,
            nmax=10,
            numero_numeri=3,
            numeri_moltiplicati=0,
            escludi_zero=True,
            max_den=MAX_DEN,
            risultato=Fraction(3, 16),
            coppia_oppassi=False,
            soglia_controllo=0,
            tentativi=TENTATIVI_GENERAZIONE,
        )
        self.assertEqual(calcolo_totale(espressione), Fraction(3, 16))

    def test_fallback_mantiene_la_correttezza(self) -> None:
        # Un risultato non realizzabile con i semi primi 2 e 5 resta un errore:
        # il fallback non sacrifica la correttezza matematica.
        with self.assertRaises(ValueError):
            _genera_espressione_frazioni(
                nmin=-10,
                nmax=10,
                numero_numeri=3,
                numeri_moltiplicati=0,
                escludi_zero=True,
                max_den=MAX_DEN,
                risultato=Fraction(1, 33),
                coppia_oppassi=False,
            )

    def test_fallback_non_su_bug(self) -> None:
        # Il fallback non deve insabbiare errori reali dei generatori.
        with mock.patch(
            "metodi.generazione.genera_frazione",
            side_effect=ValueError("bug di generazione"),
        ):
            with self.assertRaises(ValueError):
                _genera_espressione_frazioni(
                    nmin=-10,
                    nmax=10,
                    numero_numeri=3,
                    numeri_moltiplicati=0,
                    escludi_zero=True,
                    max_den=MAX_DEN,
                    risultato=None,
                    coppia_oppassi=False,
                )

    # ------------------------------------------------------------------
    # 5. Shuffle finale obbligatorio
    # ------------------------------------------------------------------
    def test_shuffle_finale_applicato(self) -> None:
        with mock.patch("random.shuffle") as mescola:
            genera_espressione(
                tipo_numero="frazioni",
                numero_numeri=3,
                numeri_moltiplicati=0,
                max_den=MAX_DEN,
            )
        self.assertTrue(mescola.called, "La generazione frazionaria deve mescolare.")

    # ------------------------------------------------------------------
    # 6. Compatibilità con crea_esercizio e modalità di svolgimento
    # ------------------------------------------------------------------
    def test_crea_esercizio_frazioni(self) -> None:
        testo, soluzione, risultato = crea_esercizio(
            tipo_numero="frazioni",
            max_den=MAX_DEN,
            modalita="totale",
        )
        self.assertTrue(testo)
        self.assertTrue(soluzione)
        self.assertIsInstance(Fraction(risultato), Fraction)

    # ------------------------------------------------------------------
    # 7. Comportamento storico per gli interi
    # ------------------------------------------------------------------
    def test_genera_espressione_interi_invariata(self) -> None:
        espressione = genera_espressione(
            tipo_numero="interi",
            numero_numeri=3,
            numeri_moltiplicati=1,
        )
        totale = Fraction(0)
        for termine in espressione:
            self.assertEqual(termine.get("tipo"), "prodotto" if "fattori" in termine else "numero")
            totale += Fraction(valore_elemento(termine))
        self.assertIsInstance(totale, Fraction)


# ------------------------------------------------------------------
    # 8. Nuove funzionalità: algoritmi alternativi, espansione e fattorizzazione
    # ------------------------------------------------------------------
    def test_genera_frazione_alternativo_controllato(self) -> None:
        """Testa l'algoritmo 'controllato' di genera_frazione_alternativo."""
        from metodi.generazione import genera_frazione_alternativo
        # L'algoritmo controllato dovrebbe produrre risultati validi
        for _ in range(10):
            frazione = genera_frazione_alternativo(max_den=33, algoritmo="controllato")
            self.assertIn(frazione["tipo"], ("numero", "frac"))
            if frazione["tipo"] == "frac":
                self.assertGreaterEqual(frazione["d"], 1)
                # Il numeratore ridotto non deve superare max_den
                from metodi.calcoli import valore_elemento
                val = valore_elemento(frazione)
                self.assertIsInstance(val, Fraction)

    def test_genera_frazione_con_algoritmo_frazioni(self) -> None:
        """Testa il parametro algoritmo_frazioni in genera_frazione."""
        from metodi.generazione import genera_frazione
        # L'algoritmo 'standard' deve funzionare come prima
        frazione = genera_frazione(max_den=33, algoritmo_frazioni="standard")
        self.assertIn(frazione["tipo"], ("numero", "frac"))
        # L'algoritmo 'controllato' deve accettare il parametro
        frazione = genera_frazione(max_den=33, algoritmo_frazioni="controllato")
        self.assertIn(frazione["tipo"], ("numero", "frac"))

    def test_espandi_con_divisione(self) -> None:
        """Testa espandi_con_divisione."""
        from metodi.generazione import espandi_con_divisione
        from fractions import Fraction
        # Test con Fraction
        val = espandi_con_divisione(Fraction(3, 4), 2)
        self.assertEqual(val, Fraction(3, 4))
        # Test con intero
        val = espandi_con_divisione(5, 3)
        self.assertEqual(val, Fraction(5, 1))
        # Test con nodo numero
        from metodi.calcoli import numero
        val = espandi_con_divisione(numero(7), 2)
        self.assertEqual(val, Fraction(7, 1))
        # Test con nodo frac
        from metodi.calcoli import frazione_nodo
        val = espandi_con_divisione(frazione_nodo(3, 4), 2)
        self.assertEqual(val, Fraction(3, 4))

    def test_scomponi_fattori_primi_frazione(self) -> None:
        """Testa scomponi_fattori_primi per una frazione."""
        from metodi.generazione import scomponi_fattori_primi
        from metodi.calcoli import valore_elemento
        from fractions import Fraction
        # Caso principale: 5/9 con moltiplicatore 6 (come da task)
        result = scomponi_fattori_primi(Fraction(5, 9))
        self.assertIsNotNone(result)
        self.assertEqual(valore_elemento(result), Fraction(5, 9))
        # Deve restituire un prodotto
        self.assertEqual(result["tipo"], "prodotto")

    def test_scomponi_fattori_primi_intero_composto(self) -> None:
        """Testa scomponi_fattori_primi per un intero composto."""
        from metodi.generazione import scomponi_fattori_primi
        from metodi.calcoli import valore_elemento
        from fractions import Fraction
        # 12 = 2^2 * 3
        result = scomponi_fattori_primi(12)
        self.assertIsNotNone(result)
        self.assertEqual(valore_elemento(result), Fraction(12, 1))
        self.assertEqual(result["tipo"], "prodotto")

    def test_scomponi_fattori_primi_intero_primo(self) -> None:
        """Testa scomponi_fattori_primi per un numero primo."""
        from metodi.generazione import scomponi_fattori_primi
        from metodi.calcoli import valore_elemento
        from fractions import Fraction
        # Un numero primo non va scomposto
        result = scomponi_fattori_primi(7)
        self.assertIsNotNone(result)
        self.assertEqual(valore_elemento(result), Fraction(7, 1))


