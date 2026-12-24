"""Koreys tili savollari (faqat DTM, pool='dtm'): bank_koreys1..8 dagi ROWS birlashtiriladi, takror savol bir marta olinadi."""
import bank_koreys1
import bank_koreys2
import bank_koreys3
import bank_koreys4
import bank_koreys5
import bank_koreys6
import bank_koreys7
import bank_koreys8

_BANKS = (bank_koreys1, bank_koreys2, bank_koreys3, bank_koreys4, bank_koreys5, bank_koreys6, bank_koreys7, bank_koreys8)
_FIRST: dict = {}
for _row in (r for b in _BANKS for r in b.ROWS):
    _FIRST.setdefault(_row[1], _row)
KOREYS_TILI = list(_FIRST.values())
