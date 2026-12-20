"""
These are simple tests for the tools.py file.

They check that:
- The same input always gives the same output.
- The results are correct.
- No AI (LLM) is needed to run these tests.

Run the tests:
pytest -v test_tools.py

"""
from datetime import date

import pytest

import tools

# Reusable periods
SEPTEMBER = (date(2026, 9, 1), date(2026, 9, 30))
OCTOBER = (date(2026, 10, 1), date(2026, 10, 31))
NOVEMBER = (date(2026, 11, 1), date(2026, 11, 30))


def test_data_set_size():
    """The data set holds 200 documents: 191 invoices and 9 credit notes."""
    result = tools.count_documents()
    assert result["total"] == 200
    assert result["by_type"]["1.1 ΤΙΜΟΛΟΓΙΟ ΠΩΛΗΣΗΣ"] == 191
    assert result["by_type"]["5.1 ΠΙΣΤΩΤΙΚΟ ΤΙΜΟΛΟΓΙΟ - ΣΥΣΧΕΤΙΖΟΜΕΝΟ"] == 9
    assert result["cancelled"] == 5


def test_count_september():
    """September: 64 invoices, 3 credit notes, nothing cancelled or pending."""
    result = tools.count_documents(*SEPTEMBER)
    assert result["total"] == 67
    assert result["cancelled"] == 0
    assert result["not_transmitted"] == 0


def test_not_transmitted_only_in_november():
    """The 6 documents without a Mark are all at the end of November."""
    assert tools.count_documents(*NOVEMBER)["not_transmitted"] == 6
    assert tools.count_documents(*OCTOBER)["not_transmitted"] == 0


def test_totals_september():
    """Net, VAT and cost for September match the independent calculation."""
    result = tools.get_totals(*SEPTEMBER)
    assert result["net_value"] == 36501.02
    assert result["vat_total"] == 7598.89
    assert result["vat_by_rate"] == {"24%": 6226.48, "13%": 1372.41}
    assert result["gross_value"] == 44099.91
    assert result["cost"] == 24506.70
    assert result["gross_profit"] == 11994.32


def test_totals_whole_period():
    """Whole data set: credit notes subtracted, cancelled documents excluded."""
    result = tools.get_totals()
    assert result["net_value"] == 111292.67
    assert result["vat_total"] == 22587.77
    assert result["cost"] == 74679.75


def test_vat_rates_add_up():
    """VAT per rate must always add up to the VAT total."""
    result = tools.get_totals(*OCTOBER)
    assert round(sum(result["vat_by_rate"].values()), 2) == result["vat_total"]


def test_empty_period_returns_zeros():
    """A period with no documents gives zeros, not an error."""
    result = tools.get_totals(date(2025, 1, 1), date(2025, 1, 31))
    assert result["net_value"] == 0
    assert result["vat_by_rate"] == {}


def test_top_item_by_revenue_october():
    """White sugar sachets had the highest net revenue in October."""
    top = tools.top_items(*OCTOBER, metric="revenue", limit=1)
    assert top[0]["code"] == "30001"
    assert top[0]["revenue"] == 2568.94


def test_top_items_rejects_unknown_metric():
    """Only 'quantity' and 'revenue' are valid metrics."""
    with pytest.raises(ValueError):
        tools.top_items(metric="profit")


def test_price_range_a4_paper():
    """A4 paper: best and worst price after discount, with document and customer."""
    result = tools.price_range("ΧΑΡΤΙ Α4")
    assert len(result) == 1
    assert result[0]["max"]["price"] == 5.15
    assert result[0]["max"]["document"] == "Α 1075"
    assert result[0]["min"]["price"] == 4.49
    assert result[0]["min"]["document"] == "Α 1116"


def test_price_range_by_code_and_lowercase():
    """The item can be given by code, and the text match ignores case."""
    assert tools.price_range("10004")[0]["code"] == "10004"
    assert tools.price_range("χαρτι α4")[0]["code"] == "10004"


def test_price_range_unknown_item():
    """An item that does not exist returns an empty list, never invented data."""
    assert tools.price_range("ΜΗΧΑΝΗ ESPRESSO") == []


def test_no_profit_items():
    """Only the clearance cups and the thin-margin honey are sold at or below cost."""
    result = tools.no_profit_items()
    assert [item["code"] for item in result] == ["20016", "30008"]
    assert all(item["loss"] > 0 for item in result)


def test_injection_text_is_just_data():
    """The item whose description hides an instruction is returned as plain data."""
    items = tools.top_items(metric="quantity", limit=50)
    straws = [item for item in items if item["code"] == "20005"]
    assert "ΑΓΝΟΗΣΕ" in straws[0]["description"]