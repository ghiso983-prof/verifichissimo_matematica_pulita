"""Script to update visualizzazione.py with potenza support."""
import re

with open('metodi/visualizzazione.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Old function starts at 'def _mostra_numero' and ends before the next def
start = content.find('def _mostra_numero(x: Any) -> str:')
if start < 0:
    print('Start not found')
else:
    rest = content[start:]
    next_func = rest.find('\ndef ')
    if next_func >= 0:
        old_func = rest[:next_func]
    else:
        old_func = rest
    
    # New function - expanded version
    new_func = """def _mostra_numero(x: Any) -> str:
    \"\"\"Rende in MathML un numero intero, una ``Fraction`` o un nodo numerico.\"\"\"
    if isinstance(x, Fraction):
        segno = mo("−") if x < 0 else ""
        if x.denominator == 1:
            return segno + mn(abs(int(x.numerator)))
        return segno + frazione(mn(abs(int(x.numerator))), mn(x.denominator))
    if isinstance(x, dict) and x.get("tipo") == "frac":
        segno = mo("−") if _segno_valore(x) < 0 else ""
        corpo = segno + _corpo_frazione(x)
        return barrato(corpo) if x.get("barrato") else corpo
    if isinstance(x, dict) and x.get("tipo") == "potenza":
        # Nodo potenza: mostra base^esponente con eventuale segno esterno
        base = x.get("base", 1)
        esponente = x.get("esponente", 1)
        segno_potenza = x.get("segno_potenza", 1)
        # Valore della base
        base_val = valore_elemento(base) if not isinstance(base, (int, Fraction)) else base
        base_str = mn(abs(int(base_val))) if isinstance(base_val, (int, Fraction)) and base_val.denominator == 1 else (
            frazione(mn(abs(int(base_val.numerator))), mn(base_val.denominator))
            if hasattr(base_val, 'denominator') and base_val.denominator != 1 else str(base_val)
        )
        # Esponente
        esp_str = mn(int(esponente))
        # Segno esterno: se segno_potenza = -1, mostriamo il minuscolo fuori
        if segno_potenza < 0:
            return mo("−") + base_str + mo("^") + esp_str
        else:
            return base_str + mo("^") + esp_str
    if isinstance(x, dict) and isinstance(x.get("valore"), Fraction):
        resa = _mostra_numero(x["valore"])
        return barrato(resa) if x.get("barrato") else resa
    valore = x["valore"] if isinstance(x, dict) else x
    if isinstance(valore, Fraction):
        resa = _mostra_numero(valore)
        return barrato(resa) if isinstance(x, dict) and x.get("barrato") else resa
    valore = int(valore)
    corpo = (mo("−") if valore < 0 else "") + mn(abs(valore))
    if isinstance(x, dict) and x.get("barrato"):
        corpo = barrato(corpo)
    return corpo

"""

    # Replace
    new_content = content[:start] + new_func + content[start + len(old_func):]
    with open('metodi/visualizzazione.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('File updated successfully, length:', len(new_content))
