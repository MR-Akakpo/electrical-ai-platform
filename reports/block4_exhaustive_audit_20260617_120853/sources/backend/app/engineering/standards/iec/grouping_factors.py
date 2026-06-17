# =========================================================
# PROVISIONAL_ENGINEERING_DEFAULTS
# NOT A CERTIFIED IEC TABLE
# TO BE VALIDATED AGAINST IEC / NF C / MANUFACTURER DATA
# =========================================================
def get_grouping_factor(circuits):

    c = int(circuits or 1)

    if c <= 1: return 1.00
    if c == 2: return 0.80
    if c == 3: return 0.70
    if c == 4: return 0.65
    if c == 5: return 0.60
    if c == 6: return 0.57
    if c <= 9: return 0.52

    return 0.50

