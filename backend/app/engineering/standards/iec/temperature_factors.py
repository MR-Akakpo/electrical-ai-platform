# =========================================================
# PROVISIONAL_ENGINEERING_DEFAULTS
# NOT A CERTIFIED IEC TABLE
# TO BE VALIDATED AGAINST IEC / NF C / MANUFACTURER DATA
# =========================================================
def get_temperature_factor(temp_c, insulation):

    insulation = str(insulation).lower()

    if insulation in ["pvc", "lszh"]:

        if temp_c <= 30: return 1.00
        if temp_c <= 35: return 0.94
        if temp_c <= 40: return 0.87
        if temp_c <= 45: return 0.79
        if temp_c <= 50: return 0.71

        return 0.58

    if temp_c <= 30: return 1.00
    if temp_c <= 35: return 0.96
    if temp_c <= 40: return 0.91
    if temp_c <= 45: return 0.87
    if temp_c <= 50: return 0.82
    if temp_c <= 55: return 0.76

    return 0.71

