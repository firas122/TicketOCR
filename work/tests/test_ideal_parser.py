import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pattrn

SAMPLE = """IDEAL SFAX
12/03/21 18:45
2 LAIT DEMI ECREME 1,250 2,500
1 PAIN COMPLET 0,900 0,900
TOTAL 3,400
"""


def test_ideal_header_fields():
    ticket = pattrn.pattrIdeal(SAMPLE)
    assert ticket.name == "Ideal"
    assert ticket.date == "12/03/21"
    assert ticket.time == "18:45"


def test_ideal_line_items():
    ticket = pattrn.pattrIdeal(SAMPLE)
    assert len(ticket.tup) == 2
    first, second = ticket.tup
    assert first["pname"] == "LAIT DEMI ECREME"
    assert first["pquantity"] == 2
    assert first["pupri"] == 1.25
    assert first["ptotal"] == 2.5
    assert second["pquantity"] == 1


def test_ideal_total_read_from_ticket():
    assert pattrn.pattrIdeal(SAMPLE).total == 3.4


def test_ideal_total_falls_back_to_line_sum():
    ticket = pattrn.pattrIdeal(SAMPLE.replace("TOTAL 3,400\n", ""))
    assert ticket.total == 3.4
