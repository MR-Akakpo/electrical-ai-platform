from __future__ import annotations

PROTECTION_CURVE_CATALOG = {
    "iec60898_ac": {
        "standard": "IEC/EN 60898-1",
        "current_type": "AC",
        "reference_temperature_c": 30,
        "instantaneous_reference_max_s": 0.01,
        "thermal_overload_protection": True,
        "i2_multiple": 1.45,
        "images": {
            "default": "/engineering/tripping-curves/iec60898-ac-bcd.png",
        },
        "families": [
            {"max_rating_a": 63, "name": "Schneider Acti9 iC60 - famille de référence"},
            {"max_rating_a": 125, "name": "Schneider Acti9 C120 - famille de référence"},
        ],
        "curves": {
            "B": {"min": 3.0, "max": 5.0, "application": "Faibles courants d'appel et charges résistives."},
            "C": {"min": 5.0, "max": 10.0, "application": "Distribution générale et charges mixtes."},
            "D": {"min": 10.0, "max": 14.0, "application": "Charges à fort courant d'appel."},
        },
    },
    "iec60947_ac": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "reference_temperature_c": 50,
        "instantaneous_reference_max_s": 0.01,
        "thermal_overload_protection": True,
        "i2_multiple": 1.30,
        "images": {
            "default": "/engineering/tripping-curves/iec60947-ac-bcd.png",
            "Z": "/engineering/tripping-curves/iec60947-ac-zk.png",
            "K": "/engineering/tripping-curves/iec60947-ac-zk.png",
        },
        "families": [
            {"max_rating_a": 63, "name": "Schneider Acti9 iC60 - famille de référence"},
            {"max_rating_a": 125, "name": "Schneider Acti9 NG125/C120 - famille de référence"},
        ],
        "curves": {
            "B": {"min": 3.2, "max": 4.8, "application": "Protection industrielle à faible courant d'appel."},
            "C": {"min": 6.4, "max": 9.6, "application": "Distribution industrielle générale."},
            "D": {"min": 9.6, "max": 14.4, "application": "Transformateurs et forts appels."},
            "Z": {"min": 2.4, "max": 3.6, "application": "Électronique et circuits sensibles."},
            "K": {"min": 9.6, "max": 14.4, "application": "Départs moteurs industriels."},
        },
    },
    "iec60947_ma": {
        "standard": "IEC/EN 60947-2",
        "current_type": "AC",
        "reference_temperature_c": None,
        "instantaneous_reference_max_s": 0.01,
        "thermal_overload_protection": False,
        "i2_multiple": None,
        "images": {
            "default": "/engineering/tripping-curves/iec60947-ac-ma.png",
        },
        "families": [
            {"max_rating_a": 63, "name": "Schneider Acti9 iC60L-MA - famille de référence"},
            {"max_rating_a": 125, "name": "Schneider Acti9 NG125L-MA - famille de référence"},
        ],
        "curves": {
            "MA": {"min": 9.6, "max": 14.4, "application": "Départ moteur avec relais thermique séparé."},
        },
    },
    "iec60947_dc": {
        "standard": "IEC/EN 60947-2",
        "current_type": "DC",
        "reference_temperature_c": 50,
        "instantaneous_reference_max_s": 0.01,
        "thermal_overload_protection": True,
        "i2_multiple": 1.30,
        "images": {
            "default": "/engineering/tripping-curves/iec60947-dc-bcd.png",
            "Z": "/engineering/tripping-curves/iec60947-dc-zk.png",
            "K": "/engineering/tripping-curves/iec60947-dc-zk.png",
        },
        "families": [
            {"max_rating_a": 63, "name": "Schneider Acti9 iC60 DC - famille de référence"},
            {"max_rating_a": 125, "name": "Schneider Acti9 NG125 DC - famille de référence"},
        ],
        "curves": {
            "B": {"min": 4.56, "max": 6.84, "application": "Circuits DC à faible courant d'appel."},
            "C": {"min": 9.04, "max": 13.56, "application": "Distribution DC générale."},
            "D": {"min": 13.6, "max": 20.4, "application": "Charges DC à fort courant d'appel."},
            "Z": {"min": 3.36, "max": 5.04, "application": "Électronique DC sensible."},
            "K": {"min": 13.6, "max": 20.4, "application": "Charges industrielles DC à fort appel."},
        },
    },
}
