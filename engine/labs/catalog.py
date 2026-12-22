"""Known analyte names, both languages, and their aliases.

This catalogue holds NAMES and UNITS only. It deliberately contains no reference
ranges: every range shown to a patient must come from their own report, because
ranges differ by laboratory, assay, age, sex and pregnancy.

`alt_if_percent` / `alt_if_count` resolve the common ambiguity where a report
prints "Neutrophils" once for the percentage and once for the absolute count;
the parsed unit decides which entry the line belongs to.
"""
from __future__ import annotations

from typing import Dict, List

ANALYTES: List[Dict] = [
    {"key": "wbc", "en": "White blood cells", "ar": "كريات الدم البيضاء", "aliases": ["white blood cells", "white cell count", "wbc", "leucocytes", "leukocytes", "كريات الدم البيضاء", "الكريات البيضاء", "كريات بيضاء", "تعداد الكريات البيضاء"]},
    {"key": "rbc", "en": "Red blood cells", "ar": "كريات الدم الحمراء", "aliases": ["red blood cells", "red cell count", "rbc", "كريات الدم الحمراء", "الكريات الحمراء"]},
    {"key": "hemoglobin", "en": "Haemoglobin", "ar": "الهيموغلوبين (خضاب الدم)", "aliases": ["haemoglobin", "hemoglobin", "hgb", "hb", "الهيموغلوبين", "هيموغلوبين", "خضاب الدم", "الهيموجلوبين"]},
    {"key": "hematocrit", "en": "Haematocrit", "ar": "الهيماتوكريت", "aliases": ["haematocrit", "hematocrit", "hct", "pcv", "الهيماتوكريت", "هيماتوكريت"]},
    {"key": "platelets", "en": "Platelets", "ar": "الصفائح الدموية", "aliases": ["platelets", "platelet count", "plt", "الصفائح الدموية", "صفائح دموية", "الصفائح"]},
    {"key": "mcv", "en": "Mean cell volume (MCV)", "ar": "متوسط حجم الكرية (MCV)", "aliases": ["mean cell volume", "mean corpuscular volume", "mcv", "متوسط حجم الكرية"]},
    {"key": "mch", "en": "Mean cell haemoglobin (MCH)", "ar": "متوسط هيموغلوبين الكرية (MCH)", "aliases": ["mean cell haemoglobin", "mean corpuscular haemoglobin", "mch", "متوسط هيموغلوبين الكرية"]},
    {"key": "rdw", "en": "Red cell distribution width (RDW)", "ar": "توزيع حجم الكريات (RDW)", "aliases": ["red cell distribution width", "rdw"]},
    {"key": "neutrophils_pct", "en": "Neutrophils (percentage)", "ar": "العدلات (نسبة مئوية)", "aliases": ["neutrophils", "neutrophil", "neutrophils %", "neut %", "neut"], "alt_if_count": "neutrophils_abs"},
    {"key": "neutrophils_abs", "en": "Neutrophils (absolute count)", "ar": "العدلات (العدد المطلق)", "aliases": ["absolute neutrophils", "neutrophils absolute", "neutrophil count", "absolute neutrophil count", "anc", "neut abs"], "alt_if_percent": "neutrophils_pct"},
    {"key": "lymphocytes_pct", "en": "Lymphocytes (percentage)", "ar": "الخلايا اللمفاوية (نسبة مئوية)", "aliases": ["lymphocytes", "lymphocyte", "lymph %", "lymph"], "alt_if_count": "lymphocytes_abs"},
    {"key": "lymphocytes_abs", "en": "Lymphocytes (absolute count)", "ar": "الخلايا اللمفاوية (العدد المطلق)", "aliases": ["absolute lymphocytes", "lymphocytes absolute", "lymphocyte count", "lymph abs"], "alt_if_percent": "lymphocytes_pct"},
    {"key": "monocytes_pct", "en": "Monocytes (percentage)", "ar": "الوحيدات (نسبة مئوية)", "aliases": ["monocytes", "monocyte", "mono", "العدلات", "عدلات", "العدلات المطلقة", "العدلات المطلق", "العدد المطلق للعدلات", "الخلايا اللمفاوية", "اللمفاوية", "اللمفاويات"]},
    {"key": "eosinophils_pct", "en": "Eosinophils (percentage)", "ar": "الحمضات (نسبة مئوية)", "aliases": ["eosinophils", "eosinophil", "eos"]},
    {"key": "creatinine", "en": "Creatinine", "ar": "الكرياتينين", "aliases": ["creatinine", "creat", "s. creatinine", "serum creatinine", "الكرياتينين", "كرياتينين"]},
    {"key": "urea", "en": "Urea", "ar": "اليوريا", "aliases": ["urea", "blood urea", "bun", "urea nitrogen", "اليوريا", "يوريا"]},
    {"key": "egfr", "en": "Estimated glomerular filtration rate (eGFR)", "ar": "معدل الترشيح الكبيبي التقديري (eGFR)", "aliases": ["egfr", "gfr", "estimated gfr", "معدل الترشيح الكبيبي"]},
    {"key": "sodium", "en": "Sodium", "ar": "الصوديوم", "aliases": ["sodium", "na+", "na", "الصوديوم", "صوديوم"]},
    {"key": "potassium", "en": "Potassium", "ar": "البوتاسيوم", "aliases": ["potassium", "k+", "k", "البوتاسيوم", "بوتاسيوم"]},
    {"key": "chloride", "en": "Chloride", "ar": "الكلوريد", "aliases": ["chloride", "cl-", "cl", "الكلوريد"]},
    {"key": "bicarbonate", "en": "Bicarbonate", "ar": "البيكربونات", "aliases": ["bicarbonate", "hco3", "co2", "total co2", "البيكربونات"]},
    {"key": "calcium", "en": "Calcium", "ar": "الكالسيوم", "aliases": ["calcium", "ca", "corrected calcium", "الكالسيوم", "كالسيوم"]},
    {"key": "magnesium", "en": "Magnesium", "ar": "المغنيسيوم", "aliases": ["magnesium", "mg", "المغنيسيوم"]},
    {"key": "phosphate", "en": "Phosphate", "ar": "الفوسفات", "aliases": ["phosphate", "phosphorus", "po4", "الفوسفات"]},
    {"key": "glucose", "en": "Glucose", "ar": "الجلوكوز (السكر)", "aliases": ["glucose", "fasting glucose", "random glucose", "blood sugar", "الجلوكوز", "سكر الدم", "السكر"]},
    {"key": "alt", "en": "ALT (liver enzyme)", "ar": "إنزيم ALT (الكبد)", "aliases": ["alt", "sgpt", "alanine aminotransferase", "alanine transaminase", "انزيم alt", "الانزيم الكبدي alt"]},
    {"key": "ast", "en": "AST (liver enzyme)", "ar": "إنزيم AST (الكبد)", "aliases": ["ast", "sgot", "aspartate aminotransferase", "aspartate transaminase", "انزيم ast", "الانزيم الكبدي ast"]},
    {"key": "alp", "en": "Alkaline phosphatase", "ar": "الفوسفاتاز القلوية", "aliases": ["alkaline phosphatase", "alp", "alk phos", "الفوسفاتاز القلوية"]},
    {"key": "bilirubin_total", "en": "Total bilirubin", "ar": "البيليروبين الكلي", "aliases": ["total bilirubin", "bilirubin total", "bilirubin", "t. bilirubin", "البيليروبين الكلي", "البيليروبين"]},
    {"key": "albumin", "en": "Albumin", "ar": "الألبومين", "aliases": ["albumin", "serum albumin", "الألبومين", "الالبومين"]},
    {"key": "total_protein", "en": "Total protein", "ar": "البروتين الكلي", "aliases": ["total protein", "protein total", "البروتين الكلي"]},
    {"key": "crp", "en": "C-reactive protein (CRP)", "ar": "بروتين سي التفاعلي (CRP)", "aliases": ["c-reactive protein", "crp", "بروتين سي التفاعلي", "سي التفاعلي"]},
    {"key": "ldh", "en": "LDH", "ar": "إنزيم LDH", "aliases": ["ldh", "lactate dehydrogenase", "انزيم ldh"]},
    {"key": "ferritin", "en": "Ferritin", "ar": "الفيريتين", "aliases": ["ferritin", "الفيريتين"]},
    {"key": "uric_acid", "en": "Uric acid", "ar": "حمض اليوريك", "aliases": ["uric acid", "urate", "حمض اليوريك"]},
    {"key": "inr", "en": "INR", "ar": "نسبة INR للتخثر", "aliases": ["inr", "international normalised ratio"]},
]

BY_KEY: Dict[str, Dict] = {a["key"]: a for a in ANALYTES}

# Aliases sorted longest first so "neutrophils absolute" wins over "neutrophils".
ALIASES = sorted(
    ((alias.lower(), a) for a in ANALYTES for alias in a["aliases"]),
    key=lambda pair: len(pair[0]),
    reverse=True,
)

PERCENT_UNITS = {"%"}
COUNT_UNITS = {"10^3/µl", "10^3/ul", "10^9/l", "x10^9/l", "/µl", "/ul", "cells/µl", "10^3/µL".lower(), "10^6/µl"}
