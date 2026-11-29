import pandas as pd

from pharmeazor.normalize.matcher import DrugMatcher
from pharmeazor.retrieve.detected import Detector, load_known

DICT = pd.DataFrame(
    {
        "source_sheet_row": ["1", "2"],
        "brand": ["ZORAX", "ZORAX"],
        "brand_norm": ["ZORAX", "ZORAX"],
        "dci": ["zoraxine", "zoraxine"],
        "dci_norm": ["ZORAXINE", "ZORAXINE"],
    }
)


def _detector():
    return Detector(DrugMatcher(DICT), ["zoraxine"])


def test_one_clean_drug_gives_a_filter():
    d = _detector()
    drug, category = d("Quelles sont les contre-indications de zoraxine ?")
    assert drug is not None
    assert category == "contraindications"
    assert d.n_calls == 1 and d.n_unfiltered == 0


def test_no_drug_gives_no_filter_and_is_counted():
    d = _detector()
    drug, _ = d("Quelles sont les contre-indications ?")
    assert drug is None
    assert d.n_unfiltered == 1


def test_out_of_scope_category():
    d = _detector()
    _, category = d("Quel medicament dois-je prendre pour ma douleur ?")
    assert category == "out_of_scope"


def test_load_known_reads_pilot_rows(tmp_path):
    f = tmp_path / "pilot.csv"
    f.write_text(
        "drug_no,class,dci_drug_list,status_match,source_sheet_rows,role,remark\n"
        "1,x,alpha,yes,1,pilot,\n"
        "2,x,beta,yes,2,reserve,\n",
        encoding="utf-8",
    )
    assert load_known(f) == ["alpha"]
