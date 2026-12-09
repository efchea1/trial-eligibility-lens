from leftout.classify import classify_trial
from leftout.criteria import split_items


def study(criteria: str, max_age: str | None = None) -> dict:
    elig = {"eligibilityCriteria": criteria}
    if max_age:
        elig["maximumAge"] = max_age
    return {"protocolSection": {"identificationModule": {"nctId": "NCT00000000"},
                                "eligibilityModule": elig}}


def f(criteria: str, cat: str, **kw) -> dict:
    return classify_trial(study(criteria, **kw))["findings"][cat]


def test_split_sections():
    items = split_items("Inclusion Criteria:\n\n* Age 18+\n\nExclusion Criteria:\n\n* Known HIV\n1. Pregnant")
    assert [i.section for i in items] == ["inclusion", "exclusion", "exclusion"]
    assert items[1].text == "Known HIV"


def test_hiv_exclusion():
    assert f("Exclusion Criteria:\n* Known history of testing positive for HIV", "hiv")["present"]


def test_hiv_allowed_is_not_exclusion():
    r = f("Inclusion Criteria:\n* Patients with HIV on stable antiretroviral therapy are eligible", "hiv")
    assert not r["present"]


def test_hiv_conditional():
    r = f("Exclusion Criteria:\n* Known HIV infection unless CD4 count > 350 and undetectable viral load", "hiv")
    assert r["present"] and r["conditional_only"]


def test_hiv_negative_test_in_inclusion_counts():
    assert f("Inclusion Criteria:\n* Negative HIV test at screening", "hiv")["present"]


def test_prior_cancer():
    r = f("Exclusion Criteria:\n* Has a known additional malignancy that is progressing", "prior_cancer")
    assert r["present"]


def test_prior_cancer_therapy_is_not_prior_cancer():
    r = f("Exclusion Criteria:\n* Prior cancer therapy within 28 days", "prior_cancer")
    assert not r["present"]


def test_kidney_defined_clearance():
    r = f("Inclusion Criteria:\n* Creatinine clearance >= 60 mL/min (Cockcroft-Gault)", "kidney")
    assert r["present"] and r["vague"] is False
    assert r["detail"]["min_clearance_ml_min"] == 60


def test_kidney_vague():
    r = f("Inclusion Criteria:\n* Adequate renal function", "kidney")
    assert r["present"] and r["vague"] is True


def test_generic_organ_function_is_not_kidney_or_liver():
    # Labelling rule: "adequate organ function" that names no organ counts for neither.
    for cat in ("kidney", "liver"):
        assert not f("Inclusion Criteria:\n* Adequate organ function", cat)["present"]


def test_kidney_serum_creatinine():
    r = f("Inclusion Criteria:\n* Serum creatinine <= 1.5 x ULN", "kidney")
    assert r["vague"] is False and r["detail"].get("uses_serum_creatinine")


def test_liver_defined():
    r = f("Inclusion Criteria:\n* AST and ALT <= 2.5 x ULN", "liver")
    assert r["present"] and r["vague"] is False


def test_ecog_0_1_restrictive():
    r = f("Inclusion Criteria:\n* ECOG performance status of 0 or 1", "performance")
    assert r["present"] and r["detail"]["max_ecog_allowed"] == 1


def test_ecog_0_2_not_restrictive():
    r = f("Inclusion Criteria:\n* ECOG performance status 0, 1, or 2", "performance")
    assert not r["present"] and r["detail"]["max_ecog_allowed"] == 2


def test_ecog_exclusion_ge2():
    r = f("Exclusion Criteria:\n* ECOG performance status >= 2", "performance")
    assert r["present"] and r["detail"]["max_ecog_allowed"] == 1


def test_age_upper_structured():
    r = f("Inclusion Criteria:\n* Adults", "age_upper", max_age="75 Years")
    assert r["present"] and r["detail"]["max_age_years"] == 75


def test_no_upper_age():
    assert not f("Inclusion Criteria:\n* Age 18 years or older", "age_upper")["present"]


def test_brain_mets_untreated_only():
    r = f("Exclusion Criteria:\n* Untreated or symptomatic brain metastases; treated stable brain metastases are allowed",
          "brain_mets")
    assert r["present"] and r["detail"]["excludes_any_brain_mets"] is False


def test_brain_mets_any():
    r = f("Exclusion Criteria:\n* Known brain metastases", "brain_mets")
    assert r["present"] and r["detail"]["excludes_any_brain_mets"] is True


def test_language():
    assert f("Inclusion Criteria:\n* Able to read and understand English", "language")["present"]


def test_pregnancy():
    assert f("Exclusion Criteria:\n* Pregnant or breastfeeding women", "pregnancy")["present"]


def test_prior_cancer_variants():
    for t in ["Known other previous/current malignancy requiring treatment within 2 years",
              "Active secondary malignancy",
              "Patients with previous history of other malignant tumors"]:
        assert f("Exclusion Criteria:\n* " + t, "prior_cancer")["present"], t


def test_prior_anticancer_therapy_not_prior_cancer():
    for t in ["Prior treatment with any systemic anti-cancer therapy for NSCLC",
              "Concurrent anti-cancer therapy within washout periods",
              "Previous cancer treatment within 4 weeks"]:
        assert not f("Exclusion Criteria:\n* " + t, "prior_cancer")["present"], t


def test_brain_mets_allowance_in_exclusion_section():
    r = f("Exclusion Criteria:\n* Subjects with brain metastases are eligible if they are asymptomatic and treated", "brain_mets")
    assert not r["present"]


def test_prior_cancer_more_variants():
    for t in ["Malignant diseases other than NSCLC diagnosed within 5 years",
              "Other co-existing malignancies within the last 5 years",
              "Has a malignancy (except disease under study) that has progressed",
              "History of any other hematologic or primary solid tumor malignancy unless in remission",
              "Active concurrent or history within the past 3 years of invasive malignancy"]:
        assert f("Exclusion Criteria:\n* " + t, "prior_cancer")["present"], t


def test_other_agents_for_cancer_not_prior_cancer():
    t = "Other investigational agents for the treatment of cancer within 4 weeks"
    assert not f("Exclusion Criteria:\n* " + t, "prior_cancer")["present"]


def test_egfr_gene_is_not_kidney():
    r = f("Inclusion Criteria:\n* Tumor with EGFR mutation or ALK fusion\n* Not known to have EGFR-sensitizing mutation", "kidney")
    assert not r["present"]


def test_egfr_kidney_still_detected():
    r = f("Inclusion Criteria:\n* eGFR >= 45 mL/min/1.73 m2", "kidney")
    assert r["present"] and r["vague"] is False and r["detail"]["min_clearance_ml_min"] == 45


def test_creatinine_uln_without_x_is_defined():
    assert f("Inclusion Criteria:\n* Creatinine ≤1.5 ULN", "kidney")["vague"] is False
